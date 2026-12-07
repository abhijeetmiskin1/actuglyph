"""End-to-end tests for the ActuGlyph Harbor v0.25.0 Coding Task Factory."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.task_factory import CodingTaskFactory, ExecutionBackend, ExecutionMode


def test_repository_analysis_and_candidate_discovery():
    factory = CodingTaskFactory()
    analysis = factory.analyze_repository()
    assert analysis.provenance.repository == "pallets/click"
    assert len(analysis.provenance.base_commit) == 40
    assert analysis.source_module_count >= 15

    cands = factory.list_candidates()
    assert len(cands) == 5
    assert len({c.task_id for c in cands}) == 5
    for c in cands:
        assert c.existing_symbol_verified is True
        assert c.feature_absent_in_baseline is True


def test_generate_and_validate_all_five_harbor_tasks(tmp_path: Path):
    factory = CodingTaskFactory(
        tasks_root=tmp_path / "harbor_tasks",
        registry_path=tmp_path / "registry.json",
    )
    records = factory.generate_tasks(validate_after=True)
    assert len(records) == 5
    for rec in records:
        assert rec.validation is not None
        assert rec.validation.passed is True, rec.validation.model_dump()
        tdir = Path(rec.task_dir)
        assert (tdir / "task.toml").is_file()
        assert (tdir / "instruction.md").is_file()
        assert (tdir / "environment" / "Dockerfile").is_file()
        assert (tdir / "tests" / "test.sh").is_file()
        assert (tdir / "solution" / "solve.sh").is_file()


def test_execute_nop_oracle_and_negative_on_sample_task(tmp_path: Path):
    factory = CodingTaskFactory(
        tasks_root=tmp_path / "harbor_tasks",
        registry_path=tmp_path / "registry.json",
    )
    factory.generate_tasks(task_ids=["click-testing-result-helpers"], validate_after=True)

    nop = factory.execute_task(
        "click-testing-result-helpers",
        mode=ExecutionMode.NOP,
        backend=ExecutionBackend.LOCAL_WORKTREE,
    )
    assert nop.matched_expectation is True
    assert nop.reward == 0.0
    assert nop.fail_to_pass_passed is False
    assert nop.pass_to_pass_passed is True

    oracle = factory.execute_task(
        "click-testing-result-helpers",
        mode=ExecutionMode.ORACLE,
        backend=ExecutionBackend.LOCAL_WORKTREE,
    )
    assert oracle.matched_expectation is True
    assert oracle.reward == 1.0
    assert oracle.fail_to_pass_passed is True
    assert oracle.pass_to_pass_passed is True

    neg = factory.execute_task(
        "click-testing-result-helpers",
        mode=ExecutionMode.NEGATIVE,
        backend=ExecutionBackend.LOCAL_WORKTREE,
    )
    assert neg.matched_expectation is True
    assert neg.reward == 0.0


def test_factory_api_endpoints_and_ui():
    client = TestClient(app)

    r_ui = client.get("/factory")
    assert r_ui.status_code == 200
    assert "ActuGlyph Coding Task Factory" in r_ui.text

    r_status = client.get("/v1/factory/status")
    assert r_status.status_code == 200
    assert r_status.json()["provenance"]["repository"] == "pallets/click"

    r_cands = client.get("/v1/factory/candidates")
    assert r_cands.status_code == 200
    assert r_cands.json()["count"] == 5

    # Reject path traversal task IDs
    r_bad = client.get("/v1/factory/tasks/..%2Fetc")
    assert r_bad.status_code in (400, 404)


def test_sync_baseline_pin_validation_and_cli_version(tmp_path: Path):
    import json
    import subprocess
    import sys
    import pytest
    from actuglyph import __version__
    from actuglyph.task_factory.orchestrator import _resolve_default_repo_root
    from actuglyph.task_factory.repository_analyzer import ensure_click_baseline

    # 1. Missing provenance file must raise FileNotFoundError clearly
    with pytest.raises(FileNotFoundError):
        ensure_click_baseline(tmp_path)

    # 2. Malformed / non-40-char base_commit pin must raise ValueError (fail-closed)
    bad_repo = tmp_path / "bad_pin_repo"
    (bad_repo / "baselines").mkdir(parents=True)
    (bad_repo / "baselines" / "click_provenance.json").write_text(
        json.dumps({"base_commit": "main"}), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="Invalid pinned base_commit"):
        ensure_click_baseline(bad_repo)

    # 3. _resolve_default_repo_root finds repo root cleanly
    resolved = _resolve_default_repo_root()
    assert (resolved / "baselines" / "click_provenance.json").is_file()

    # 4. CLI --version must match actuglyph.__version__
    proc = subprocess.run(
        [sys.executable, "-m", "actuglyph", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert f"actuglyph {__version__}" in proc.stdout.strip()
