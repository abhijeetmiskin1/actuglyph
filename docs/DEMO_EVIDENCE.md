# End-to-End Demo & Verification Evidence

- **Recorded:** `2026-12-07` (`00:34–00:40 IST`)
- **Machine-Readable Evidence:**
  - `verification/harbor_v025_docker_evidence.json` (Live `harbor==0.25.0` + Docker container runs, cross-checked against all 10 raw `result.json` files)
  - `verification/factory_execution_evidence.json` (Isolated `local_worktree` + negative mutation + 2x reproducibility)
- **Baseline:** `pallets/click` tag `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), 968 core / 2,433 full upstream tests passed.

> **Important Clarification:** Harbor `nop` (`0.0`) and `oracle` (`1.0`) results verify **task specification, test suite, container environment, and reference solution correctness**. They do **not** represent ActuGlyph or LLM model benchmark performance.

## 1. Live Harbor `v0.25.0` Docker Container Verification (`10/10` Trials, `0` Exceptions)
Installed via `uv tool install --python 3.12 "harbor==0.25.0"` and executed against real Linux Docker containers (`python:3.11-slim`, `environment_mode = "shared"`, `network_mode = "no-network"`):

| Task ID | `harbor run -a nop` (`Fail_To_Pass / Pass_To_Pass / Reward`) | `harbor run -a oracle` (`Fail_To_Pass / Pass_To_Pass / Reward`) | Exceptions |
| --- | --- | --- | --- |
| `click-choice-aliases` | `0.000 / 1.000 / 0.000` (2m 19s) | `1.000 / 1.000 / 1.000` (20s) | `0` |
| `click-formatter-table` | `0.000 / 1.000 / 0.000` (18s) | `1.000 / 1.000 / 1.000` (18s) | `0` |
| `click-group-aliases` | `0.000 / 1.000 / 0.000` (20s) | `1.000 / 1.000 / 1.000` (22s) | `0` |
| `click-option-mutual-exclusion` | `0.000 / 1.000 / 0.000` (21s) | `1.000 / 1.000 / 1.000` (21s) | `0` |
| `click-testing-result-helpers` | `0.000 / 1.000 / 0.000` (18s) | `1.000 / 1.000 / 1.000` (19s) | `0` |

## 2. Schema, Negative Mutation & Reproducibility Verification (`local_worktree`)
| Task ID | Schema Valid (`8/8`) | Negative Broken Patch | Reproducibility (2x Oracle) |
| --- | --- | --- | --- |
| `click-choice-aliases` | PASS | PASS (`reward=0.0`) | PASS (`[1.0, 1.0]`) |
| `click-group-aliases` | PASS | PASS (`reward=0.0`) | PASS (`[1.0, 1.0]`) |
| `click-option-mutual-exclusion` | PASS | PASS (`reward=0.0`) | PASS (`[1.0, 1.0]`) |
| `click-formatter-table` | PASS | PASS (`reward=0.0`) | PASS (`[1.0, 1.0]`) |
| `click-testing-result-helpers` | PASS | PASS (`reward=0.0`) | PASS (`[1.0, 1.0]`) |
