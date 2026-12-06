# Release Validation — v3.2.0

Machine-readable record of what was actually executed for this release candidate. Every entry is a
real command and its real result. Nothing here is copied from historical acceptance reports.

## Environment

| Field | Value |
|---|---|
| Date | 2026-12-06 |
| OS | macOS (Apple Silicon, darwin) |
| Python | 3.11.18 |
| Install | editable (`pip install -e .`) in `.venv` |
| Commit | `94d57b9` base + this hardening branch on top |

## Results

| Check | Command | Result | Status |
|---|---|---|---|
| Test suite | `python -m pytest` | `156 passed, 1 warning` (owner machine, cohorts present) | PASS |
| Import / CLI | `python -m actuglyph --help` | prints `ActuGlyph 3.2.0 ...` + subcommands | PASS |
| Runtime health | `python -m actuglyph doctor` | JSON, `offline_factory_ready: true`, all deps present | PASS |
| Generate (48-task smoke) | `python -m actuglyph generate --seed 42 --families 12 --out runs/ci-smoke` | 48 tasks, 0 rejected, 11 unique structures | PASS |
| Verify smoke | `python -m actuglyph verify --dataset runs/ci-smoke` | `checked_tasks=48, checked_certificates=48, errors=[], passed=true` | PASS |
| Reproduce fixed-320 | `python -m actuglyph reproduce --manifest runs/fixed-320/manifest.json --out <tmp>` | `Exact bit-for-bit reproduction verified across 320 tasks` | PASS |
| Reproduce pilot | `python -m actuglyph reproduce --manifest runs/pilot/manifest.json --out <tmp>` | `Exact bit-for-bit reproduction verified across 24 tasks` | PASS |
| Wheel build | `pip wheel --no-deps -w <tmp> .` | `actuglyph-3.2.0-py3-none-any.whl` built | PASS |
| Wheel includes UI | inspect wheel | 9 `share/actuglyph/web` files present | PASS |
| Clean wheel install | `pip install <wheel>` in fresh venv (Python 3.11) | version `3.2.0`, `WEB_DIR=…/share/actuglyph/web exists=True` | PASS |
| Served UI (wheel install) | `GET /` and `GET /static/js/app.js` | `200` / `200`, index contains ActuGlyph UI | PASS |
| Served UI (editable) | `GET /`, `/docs`, `/health` | `200` / `200` / `200` (`version 3.2.0`) | PASS |
| Public-sample leakage guard | `python -m pytest tests/adversarial/test_public_sample_leakage.py` | `3 passed` | PASS |
| Secret scan (gitleaks) | `gitleaks detect --redact -s .` | `62 commits scanned … no leaks found` | PASS |
| Secret scan (git grep) | regex scan of tracked files + `git log -G` | 0 matches | PASS |
| Clean-clone install + test | fresh `git archive` in tmp dir, `pip install -e .`, `pytest` | `134 passed, 22 skipped, 0 failed` | PASS |

## Test counts explained

- **Owner machine (pre-generated cohorts present in `runs/`):** `156 passed` — all cohort-dependent tests execute.
- **Fresh clone / CI (cohorts absent):** `134 passed, 22 skipped` — the 22 tests that need pre-generated cohort data are skipped explicitly (never reported as passed). `tests/conftest.py` skips only an enumerated cohort-dependent set when no known cohort directory exists.

This is deliberate: cohorts are gitignored and regenerated from seeds, so a clone cannot contain them. CI stays green because everything runnable runs; the skips are visible and honest.

## Not verified in this environment (disclosed, not claimed as pass)

| Check | Reason |
|---|---|
| Docker build | Docker daemon not running on this host; `Dockerfile` updated to use `requirements.lock` but the image was not built here. |
| GitHub Actions CI run | Workflow added at `.github/workflows/ci.yml`; must be confirmed green on GitHub after push. |
| Live model evaluation | Requires the user's own provider credentials; not run. No model numbers are claimed for the current build. |
| Legacy compositional-physics cohorts verify | Four historical cohorts use an obsolete manifest schema the current verifier cannot load (documented in `REPRODUCIBILITY.md`). |

## Warnings

- `StarletteDeprecationWarning`: `httpx` used with `starlette.testclient`. Cosmetic; does not affect results.
- A stale editable-install `dist-info` in the local `.venv` shows an old version label; the source of
  truth is `pyproject.toml` / `actuglyph.__version__` = `3.2.0`, confirmed by `doctor` and the wheel.