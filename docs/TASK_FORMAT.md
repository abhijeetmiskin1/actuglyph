# Coding Task Format Specification

## 1. Upstream Baseline Provenance
All generated tasks target the official **`pallets/click`** repository:
- **Upstream URL:** `https://github.com/pallets/click`
- **Tag / Version:** `8.5.1`
- **Base Commit (40-char SHA):** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **License:** BSD-3-Clause (`Copyright 2014 Pallets`)
- **Provenance File:** `baselines/click_provenance.json`

## 2. Generated Task Catalog (5 Distinct Click Feature Tasks)
| Task ID | Target Module & Symbol | Category | Difficulty | New Feature Summary |
| --- | --- | --- | --- | --- |
| `click-choice-aliases` | `src/click/types.py` :: `Choice` | `parameter-types` | `medium` | First-class `aliases` mapping on `click.Choice` with case-sensitivity, validation, `to_info_dict`, and `shell_complete`. |
| `click-group-aliases` | `src/click/core.py` :: `Group` | `command-routing` | `medium` | Subcommand aliases via `Group.add_command(..., aliases=...)` and `@group.command(aliases=...)` with help display and collision checks. |
| `click-option-mutual-exclusion` | `src/click/core.py` :: `Option` / `Command` | `option-validation` | `hard` | Declarative `mutually_exclusive_with` on `click.Option`, enforced via `ParameterSource` only for explicitly supplied options. |
| `click-formatter-table` | `src/click/formatting.py` :: `HelpFormatter` | `formatting` | `medium` | Multi-column `HelpFormatter.write_table(...)` with ANSI-aware `term_len` widths, alignment, indentation, and separator rules. |
| `click-testing-result-helpers` | `src/click/testing.py` :: `Result` | `testing-utilities` | `easy` | Structured `Result.json()`, `Result.lines`, and fluent `Result.assert_exit_code()` diagnostics on `click.testing.Result`. |

## 3. Verifier Contract (`tests/test.sh`)
- Runs `pytest` on `tests/test_outputs.py` (`fail_to_pass`) and the mapped upstream Click regression suite (`pass_to_pass`).
- Writes `1` (both suites pass) or `0` (either suite fails) to `/logs/verifier/reward.txt` and structured JSON metrics to `/logs/verifier/reward.json`.
- Supports environment overrides (`CLICK_REPO_DIR`, `TESTS_DIR`, `VERIFIER_LOG_DIR`, `CLICK_PYTHON_BIN`) for deterministic isolated local worktree verification while defaulting to Harbor container paths (`/workspace/click`, `/tests`, `/logs/verifier`).
