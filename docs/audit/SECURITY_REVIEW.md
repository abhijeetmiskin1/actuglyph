# Security Review

- **Review Date (UTC):** `2026-12-06`
- **Scope:** ActuGlyph repository, `submission_pack/`, `src/actuglyph/task_factory/`, `src/actuglyph/api/factory_routes.py`, generated Harbor packages (`harbor_tasks/`).

## 1. Secret & Private Data Hygiene
- Checked `.gitignore`: `.env`, `.env.*`, `.gemini/`, `.mission/`, `runs/*`, `*.zip`, `*.log`, and `baselines/click/` are excluded from version control.
- Checked `submission_pack/samples/`: only `public/` is present; `evaluator_private/tasks_with_certificates_sample.jsonl` does **not** exist in the repo.
- Zero hardcoded API keys, tokens, or credentials exist in `src/actuglyph/task_factory/` or `harbor_tasks/`.

## 2. Path Traversal & Shell Injection Mitigations
- All `task_id` values in `src/actuglyph/task_factory/` and `/v1/factory/*` are validated against `^[a-z0-9][a-z0-9_-]{1,63}$` and resolved via `Path.resolve()` with strict `.is_relative_to()` containment checks.
- All subprocess invocations (`git`, `pytest`, `harbor`, `docker`) use list-form `subprocess.run(..., shell=False)` with explicit timeouts and bounded output capture.
- Generated `tests/test.sh` and `solution/solve.sh` scripts use `set -euo pipefail`, quote variables, and perform no network calls during test execution.

## 3. Container & Benchmark Isolation
- Generated `environment/Dockerfile` pins `python:3.11-slim`, checks out exact `pallets/click` commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, and installs Click in editable mode with `pytest`.
- Generated `task.toml` sets `environment_mode = "shared"`, bounded timeouts (`300.0s`), bounded memory (`2048 MB`), and `network_mode = "no-network"` at runtime (after image build) to prevent agents from cheating or accessing external networks.
- `instruction.md` contains zero references to `solution/solve.sh` or hidden test internals.
- Public task views omit `solution/solve.sh` unless explicitly requested via evaluator detail inspection.

## 4. Upstream Compliance
- `pallets/click` is used locally under its BSD-3-Clause license (`Copyright 2014 Pallets`).
- Zero AI-generated pull requests, issues, or commits are pushed to `pallets/click`.
