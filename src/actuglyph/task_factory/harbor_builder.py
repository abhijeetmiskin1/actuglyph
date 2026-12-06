"""Harbor v0.25.0-compliant task package builder."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Dict

from .models import TaskSpecification

TASK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")


def sanitize_task_id(task_id: str) -> str:
    if not TASK_ID_RE.match(task_id):
        raise ValueError(
            f"Invalid task_id {task_id!r}. Must match {TASK_ID_RE.pattern}."
        )
    return task_id


def _render_task_toml(spec: TaskSpecification) -> str:
    tags_literal = ", ".join(f'"{t}"' for t in spec.tags)
    return f'''version = "1.0"

[metadata]
author_name = "ActuGlyph Coding Task Factory"
author_email = "actuglyph@example.com"
difficulty = "{spec.difficulty}"
category = "{spec.category}"
tags = [{tags_literal}]
repository = "{spec.provenance.repository}"
upstream_url = "{spec.provenance.upstream_url}"
base_commit = "{spec.provenance.base_commit}"
click_version = "{spec.provenance.click_version}"
harbor_target_version = "{spec.provenance.harbor_target_version}"

[verifier]
timeout_sec = 300.0
environment_mode = "shared"

[agent]
timeout_sec = 300.0

[environment]
build_timeout_sec = 600.0
cpus = 1
memory_mb = 2048
storage_mb = 4096
network_mode = "no-network"
'''


def _render_dockerfile(spec: TaskSpecification) -> str:
    return f'''FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1 \\
    PIP_NO_CACHE_DIR=1

RUN apt-get update \\
    && apt-get install -y --no-install-recommends git ca-certificates \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

RUN git clone https://github.com/pallets/click.git /workspace/click \\
    && cd /workspace/click \\
    && git checkout {spec.provenance.base_commit}

WORKDIR /workspace/click

RUN pip install --upgrade pip pytest flit-core \\
    && pip install --no-build-isolation --no-deps -e /workspace/click

CMD ["bash"]
'''


def _render_test_sh(spec: TaskSpecification) -> str:
    reg_files = " ".join(spec.regression_test_files)
    return f'''#!/usr/bin/env bash
set -uo pipefail

# Harbor v0.25.0 verifier entrypoint.
# Supports both container runtime (/workspace/click, /tests, /logs/verifier)
# and local isolated worktree overrides via CLICK_REPO_DIR / TESTS_DIR / VERIFIER_LOG_DIR.

REPO_DIR="${{CLICK_REPO_DIR:-/workspace/click}}"
TESTS_DIR="${{TESTS_DIR:-/tests}}"
LOG_DIR="${{VERIFIER_LOG_DIR:-/logs/verifier}}"
PYTHON_BIN="${{CLICK_PYTHON_BIN:-python3}}"

mkdir -p "$LOG_DIR"

export PYTHONPATH="$REPO_DIR/src${{PYTHONPATH:+:$PYTHONPATH}}"

F2P_STATUS=1
P2P_STATUS=1

echo "=== Running Fail-to-Pass feature tests ({spec.task_id}) ==="
if "$PYTHON_BIN" -m pytest -q "$TESTS_DIR/test_outputs.py"; then
  F2P_STATUS=0
fi

echo "=== Running Pass-to-Pass Click regression tests ==="
if (cd "$REPO_DIR" && "$PYTHON_BIN" -m pytest -q {reg_files}); then
  P2P_STATUS=0
fi

if [ "$F2P_STATUS" -eq 0 ] && [ "$P2P_STATUS" -eq 0 ]; then
  echo 1 > "$LOG_DIR/reward.txt"
  cat > "$LOG_DIR/reward.json" <<EOF
{{"reward": 1.0, "fail_to_pass": 1.0, "pass_to_pass": 1.0}}
EOF
  exit 0
else
  echo 0 > "$LOG_DIR/reward.txt"
  cat > "$LOG_DIR/reward.json" <<EOF
{{"reward": 0.0, "fail_to_pass": $([ "$F2P_STATUS" -eq 0 ] && echo 1.0 || echo 0.0), "pass_to_pass": $([ "$P2P_STATUS" -eq 0 ] && echo 1.0 || echo 0.0)}}
EOF
  exit 0
fi
'''


def compute_directory_sha256(directory: Path) -> str:
    h = hashlib.sha256()
    for path in sorted(p for p in directory.rglob("*") if p.is_file()):
        rel = path.relative_to(directory).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(path.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()


def build_harbor_task_package(
    spec: TaskSpecification,
    output_root: Path,
) -> Dict[str, str]:
    """Write a complete Harbor v0.25.0 task directory and return metadata."""
    tid = sanitize_task_id(spec.task_id)
    out_root = output_root.resolve()
    task_dir = (out_root / tid).resolve()
    if not task_dir.is_relative_to(out_root):
        raise ValueError("Resolved task directory escaped output_root")

    env_dir = task_dir / "environment"
    tests_dir = task_dir / "tests"
    sol_dir = task_dir / "solution"
    for d in (task_dir, env_dir, tests_dir, sol_dir):
        d.mkdir(parents=True, exist_ok=True)

    (task_dir / "task.toml").write_text(_render_task_toml(spec), encoding="utf-8")
    (task_dir / "instruction.md").write_text(spec.instruction_md.strip() + "\n", encoding="utf-8")
    (task_dir / ".harborignore").write_text(
        "__pycache__/\n*.pyc\n.pytest_cache/\n.DS_Store\n",
        encoding="utf-8",
    )
    (task_dir / "provenance.json").write_text(
        json.dumps(spec.provenance.model_dump(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (env_dir / "Dockerfile").write_text(_render_dockerfile(spec), encoding="utf-8")

    test_sh = tests_dir / "test.sh"
    test_sh.write_text(_render_test_sh(spec), encoding="utf-8")
    os.chmod(test_sh, 0o755)

    (tests_dir / "test_outputs.py").write_text(
        spec.test_outputs_py.strip() + "\n", encoding="utf-8"
    )
    (tests_dir / "fail_to_pass.json").write_text(
        json.dumps(
            {
                "task_id": tid,
                "tests": spec.fail_to_pass,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (tests_dir / "pass_to_pass.json").write_text(
        json.dumps(
            {
                "task_id": tid,
                "regression_files": spec.regression_test_files,
                "tests": spec.pass_to_pass,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    solve_sh = sol_dir / "solve.sh"
    solve_sh.write_text(spec.solve_sh.strip() + "\n", encoding="utf-8")
    os.chmod(solve_sh, 0o755)

    return {
        "task_id": tid,
        "task_dir": str(task_dir),
        "package_sha256": compute_directory_sha256(task_dir),
    }
