# Harbor v0.25.0 Integration Guide

ActuGlyph integrates the **Harbor `v0.25.0`** task format (`harbor==0.25.0`, canonical repo `https://github.com/harbor-framework/harbor`) for coding-task packaging, schema validation, and execution.

## 1. Pinned Version & Configuration
- **Pinned package:** `harbor==0.25.0` (requires **Python `>=3.12`**; declared in `pyproject.toml` under `[project.optional-dependencies].factory`).
- **Install on host:**
  ```bash
  uv tool install --python 3.12 "harbor==0.25.0"
  ```
- **Provision pinned `pallets/click` baseline on clean clones / CI:**
  ```bash
  python -m actuglyph factory sync-baseline
  ```

## 2. Task Directory Layout (`harbor_tasks/<task-id>/`)
Each generated task follows the official Harbor `v0.25.0` directory contract:
```text
<task-id>/
├── task.toml                 # Harbor metadata, timeouts, shared verifier mode, resource limits
├── instruction.md            # Agent-facing feature specification (zero solution leakage)
├── .harborignore             # Excludes caches from sandbox upload
├── provenance.json           # Machine-readable pallets/click 8.5.1 provenance
├── environment/
│   └── Dockerfile            # python:3.11-slim + pallets/click @ cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
├── solution/
│   └── solve.sh              # Executable (+x) oracle reference patcher
└── tests/
    ├── test.sh               # Executable (+x) verifier writing /logs/verifier/reward.txt & reward.json
    ├── test_outputs.py       # Fail-to-Pass feature test suite
    ├── fail_to_pass.json     # Enumerated new feature test IDs
    └── pass_to_pass.json     # Enumerated Click 8.5.1 regression test files
```

## 3. Critical `v0.25.0` Compatibility Detail
In Harbor `0.25.0`, `harbor task init` defaults to separate verifier environments. ActuGlyph explicitly sets:
```toml
[verifier]
timeout_sec = 300.0
environment_mode = "shared"
```
so `tests/test.sh` executes against the exact patched Click checkout produced by the agent or `solution/solve.sh`.

## 4. Official Harbor Validation Commands (Host with Running Docker Daemon)
Start Docker Desktop (or OrbStack), install `harbor==0.25.0`, then run:
```bash
# Baseline check (expected reward: 0.0 — feature tests fail, regression tests pass)
harbor run -p harbor_tasks/click-choice-aliases -a nop -k 1 -n 1 --jobs-dir runs/harbor_jobs/nop -y

# Oracle check (expected reward: 1.0 — feature tests + regression tests pass)
harbor run -p harbor_tasks/click-choice-aliases -a oracle -k 1 -n 1 --jobs-dir runs/harbor_jobs/oracle -y
```
Run across all 5 tasks in `harbor_tasks/` by passing `-p harbor_tasks` or iterating over each task directory.
