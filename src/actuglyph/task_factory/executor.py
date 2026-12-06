"""Task execution harness: isolated local Click worktree verifier + Harbor Docker runner."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, Optional, Tuple

from .models import (
    ExecutionBackend,
    ExecutionMode,
    ExecutionResult,
    RepositoryProvenance,
    ReproducibilityReport,
)
from .spec_generator import get_broken_patch_for_task


def detect_container_runtime() -> Dict[str, object]:
    """Detect real Docker daemon and Harbor CLI availability without fabricating anything."""
    docker_bin = shutil.which("docker") or (
        "/opt/homebrew/bin/docker" if Path("/opt/homebrew/bin/docker").exists() else None
    )
    docker_daemon_ok = False
    docker_error = None
    if docker_bin:
        try:
            proc = subprocess.run(
                [docker_bin, "info", "--format", "{{.ServerVersion}}"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                docker_daemon_ok = True
            else:
                docker_error = (proc.stderr or proc.stdout).strip()[:300]
        except Exception as exc:
            docker_error = str(exc)
    else:
        docker_error = "docker binary not found in PATH"

    harbor_bin = shutil.which("harbor")
    if not harbor_bin:
        venv_harbor = Path(sys.executable).parent / "harbor"
        if venv_harbor.exists():
            harbor_bin = str(venv_harbor)
    harbor_version = None
    if harbor_bin:
        try:
            proc = subprocess.run(
                [harbor_bin, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0:
                harbor_version = proc.stdout.strip()
        except Exception:
            pass

    return {
        "docker_bin": docker_bin,
        "docker_daemon_running": docker_daemon_ok,
        "docker_error": docker_error,
        "harbor_bin": harbor_bin,
        "harbor_version": harbor_version,
        "harbor_docker_ready": bool(docker_daemon_ok and harbor_bin),
    }


def _copy_clean_click_baseline(click_checkout: Path, dest_dir: Path) -> None:
    """Create an isolated copy of the unmodified Click baseline src/ and tests/."""
    shutil.copytree(click_checkout / "src", dest_dir / "src")
    shutil.copytree(click_checkout / "tests", dest_dir / "tests")
    for meta in ("pyproject.toml", "LICENSE.txt"):
        src_file = click_checkout / meta
        if src_file.exists():
            shutil.copy2(src_file, dest_dir / meta)


def _read_reward(log_dir: Path) -> Tuple[Optional[float], Optional[bool], Optional[bool]]:
    reward: Optional[float] = None
    f2p_ok: Optional[bool] = None
    p2p_ok: Optional[bool] = None

    rj = log_dir / "reward.json"
    if rj.exists():
        try:
            data = json.loads(rj.read_text(encoding="utf-8"))
            reward = float(data.get("reward", 0.0))
            f2p_ok = float(data.get("fail_to_pass", 0.0)) >= 1.0
            p2p_ok = float(data.get("pass_to_pass", 0.0)) >= 1.0
        except Exception:
            pass

    rt = log_dir / "reward.txt"
    if reward is None and rt.exists():
        try:
            reward = float(rt.read_text(encoding="utf-8").strip())
        except Exception:
            pass
    return reward, f2p_ok, p2p_ok


def execute_task_local_worktree(
    task_dir: Path,
    click_checkout: Path,
    provenance: RepositoryProvenance,
    mode: ExecutionMode,
) -> ExecutionResult:
    """Execute tests/test.sh (and optionally solution/solve.sh or a broken patch) in an isolated Click copy."""
    task_dir = task_dir.resolve()
    task_id = task_dir.name
    expected_reward = 1.0 if mode == ExecutionMode.ORACLE else 0.0
    t0 = time.monotonic()

    if not (click_checkout / "src" / "click").exists():
        return ExecutionResult(
            task_id=task_id,
            mode=mode,
            backend=ExecutionBackend.LOCAL_WORKTREE,
            status="blocked",
            reward=None,
            expected_reward=expected_reward,
            matched_expectation=False,
            blocker_reason=f"Click baseline checkout missing at {click_checkout}",
        )

    with tempfile.TemporaryDirectory(prefix=f"ag_exec_{task_id}_") as td:
        td_path = Path(td)
        isolated_repo = td_path / "click"
        log_dir = td_path / "verifier_logs"
        isolated_repo.mkdir(parents=True, exist_ok=True)
        log_dir.mkdir(parents=True, exist_ok=True)
        _copy_clean_click_baseline(click_checkout, isolated_repo)

        env = os.environ.copy()
        env["CLICK_REPO_DIR"] = str(isolated_repo)
        env["TESTS_DIR"] = str(task_dir / "tests")
        env["VERIFIER_LOG_DIR"] = str(log_dir)
        env["CLICK_PYTHON_BIN"] = sys.executable

        stdout_chunks = []
        stderr_chunks = []

        if mode == ExecutionMode.ORACLE:
            solve_cmd = ["bash", str(task_dir / "solution" / "solve.sh")]
            s_proc = subprocess.run(
                solve_cmd,
                cwd=str(isolated_repo),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            stdout_chunks.append(s_proc.stdout)
            stderr_chunks.append(s_proc.stderr)
            if s_proc.returncode != 0:
                return ExecutionResult(
                    task_id=task_id,
                    mode=mode,
                    backend=ExecutionBackend.LOCAL_WORKTREE,
                    status="failed",
                    reward=0.0,
                    expected_reward=expected_reward,
                    matched_expectation=False,
                    duration_sec=round(time.monotonic() - t0, 3),
                    command=" ".join(solve_cmd),
                    stdout_tail=s_proc.stdout[-800:],
                    stderr_tail=s_proc.stderr[-800:],
                )
        elif mode == ExecutionMode.NEGATIVE:
            broken_code = get_broken_patch_for_task(task_id, provenance)
            b_proc = subprocess.run(
                [sys.executable, "-c", broken_code],
                cwd=str(isolated_repo),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            stdout_chunks.append(b_proc.stdout)
            stderr_chunks.append(b_proc.stderr)

        test_cmd = ["bash", str(task_dir / "tests" / "test.sh")]
        t_proc = subprocess.run(
            test_cmd,
            cwd=str(isolated_repo),
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        stdout_chunks.append(t_proc.stdout)
        stderr_chunks.append(t_proc.stderr)

        reward, f2p_ok, p2p_ok = _read_reward(log_dir)
        matched = reward is not None and abs(reward - expected_reward) < 1e-6
        if mode == ExecutionMode.NOP:
            # For nop baseline: fail_to_pass MUST fail and pass_to_pass MUST pass!
            matched = matched and (f2p_ok is False) and (p2p_ok is True)

        return ExecutionResult(
            task_id=task_id,
            mode=mode,
            backend=ExecutionBackend.LOCAL_WORKTREE,
            status="passed" if matched else "failed",
            reward=reward,
            expected_reward=expected_reward,
            matched_expectation=matched,
            duration_sec=round(time.monotonic() - t0, 3),
            fail_to_pass_passed=f2p_ok,
            pass_to_pass_passed=p2p_ok,
            command=f"CLICK_REPO_DIR=<isolated_click> bash {task_dir.name}/tests/test.sh",
            stdout_tail="\n".join(stdout_chunks).strip()[-1000:],
            stderr_tail="\n".join(stderr_chunks).strip()[-600:],
        )


def execute_task_harbor_docker(
    task_dir: Path,
    mode: ExecutionMode,
    jobs_dir: Path,
) -> ExecutionResult:
    """Run real `harbor run -p <task_dir> -a <nop|oracle>` if Docker daemon + Harbor CLI exist."""
    task_dir = task_dir.resolve()
    task_id = task_dir.name
    expected_reward = 1.0 if mode == ExecutionMode.ORACLE else 0.0
    runtime = detect_container_runtime()

    if mode == ExecutionMode.NEGATIVE:
        return ExecutionResult(
            task_id=task_id,
            mode=mode,
            backend=ExecutionBackend.HARBOR_DOCKER,
            status="blocked",
            expected_reward=0.0,
            matched_expectation=False,
            blocker_reason="Harbor built-in agents support 'nop' and 'oracle'; run negative mutation testing via local_worktree.",
        )

    if not runtime["harbor_docker_ready"]:
        reasons = []
        if not runtime["docker_daemon_running"]:
            reasons.append(f"Docker daemon unavailable ({runtime['docker_error']})")
        if not runtime["harbor_bin"]:
            reasons.append("harbor==0.25.0 CLI not installed in current virtualenv")
        agent = mode.value
        return ExecutionResult(
            task_id=task_id,
            mode=mode,
            backend=ExecutionBackend.HARBOR_DOCKER,
            status="blocked",
            reward=None,
            expected_reward=expected_reward,
            matched_expectation=False,
            command=f"harbor run -p {task_dir} -a {agent} -k 1 -n 1 --jobs-dir {jobs_dir} -y",
            blocker_reason="; ".join(reasons),
        )

    t0 = time.monotonic()
    jobs_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(runtime["harbor_bin"]),
        "run",
        "-p",
        str(task_dir),
        "-a",
        mode.value,
        "-k",
        "1",
        "-n",
        "1",
        "--jobs-dir",
        str(jobs_dir),
        "-y",
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    reward: Optional[float] = None
    for rf in sorted(jobs_dir.rglob("reward.txt"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            reward = float(rf.read_text(encoding="utf-8").strip())
            break
        except Exception:
            pass
    matched = reward is not None and abs(reward - expected_reward) < 1e-6
    return ExecutionResult(
        task_id=task_id,
        mode=mode,
        backend=ExecutionBackend.HARBOR_DOCKER,
        status="passed" if matched else "failed",
        reward=reward,
        expected_reward=expected_reward,
        matched_expectation=matched,
        duration_sec=round(time.monotonic() - t0, 3),
        command=" ".join(cmd),
        stdout_tail=proc.stdout[-1000:],
        stderr_tail=proc.stderr[-600:],
    )


def run_reproducibility_check(
    task_dir: Path,
    click_checkout: Path,
    provenance: RepositoryProvenance,
    runs: int = 2,
) -> ReproducibilityReport:
    """Execute oracle verification multiple times in fresh isolated worktrees to confirm determinism."""
    details = []
    rewards = []
    for _ in range(max(runs, 2)):
        res = execute_task_local_worktree(
            task_dir=task_dir,
            click_checkout=click_checkout,
            provenance=provenance,
            mode=ExecutionMode.ORACLE,
        )
        details.append(res)
        rewards.append(res.reward)
    consistent = all(r == 1.0 for r in rewards) and len(rewards) >= 2
    return ReproducibilityReport(
        task_id=task_dir.name,
        runs=len(details),
        backend=ExecutionBackend.LOCAL_WORKTREE,
        rewards=rewards,
        consistent=consistent,
        details=details,
    )
