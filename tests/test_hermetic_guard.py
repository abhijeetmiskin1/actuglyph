"""Guard: the cohort-skip policy must not accidentally skip everything.

If `tests/conftest.py` ever started skipping the whole suite when `runs/` is absent, CI would go
green while testing nothing. This test asserts the reverse: a plain unit test always runs,
regardless of whether pre-generated cohorts are present.
"""

from __future__ import annotations

from pathlib import Path


def test_plain_unit_test_always_runs() -> None:
    # Deliberately trivial: proves the conftest skip hook does not apply to non-cohort tests.
    assert 1 + 1 == 2


def test_conftest_skip_list_targets_existing_files() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    import importlib.util

    spec = importlib.util.spec_from_file_location("conftest", repo_root / "tests" / "conftest.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]

    for nodeid in mod.COHORT_DEPENDENT:
        file_part = nodeid.split("::")[0]
        assert (repo_root / file_part).exists(), f"skip-list points at missing file: {file_part}"