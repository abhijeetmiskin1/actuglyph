# Release Notes — ActuGlyph v3.2.0 + Harbor v0.25.0 Coding Task Factory

- **Release Branch:** `submission/final-hardening` (package version `3.2.0` in `pyproject.toml`)
- **Compulsory Upstream Baseline:** `pallets/click` `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, BSD-3-Clause)
- **Harbor Target:** `harbor==0.25.0` (Python `>=3.12` CLI via `uv tool install --python 3.12 "harbor==0.25.0"`)

## Highlights
- Added `src/actuglyph/task_factory/` implementing AST-based Click repository analysis, candidate discovery, spec/test/oracle generation, Harbor `v0.25.0` packaging, strict schema/security validation, isolated local worktree execution (`nop`/`oracle`/`negative`/reproducibility), Harbor Docker execution integration, persistent JSON registry, and ZIP export.
- Added `python -m actuglyph factory sync-baseline` and wired it into `.github/workflows/ci.yml` so clean clones and CI runners deterministically provision `pallets/click` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` without skipping functional tests.
- Generated and verified 5 distinct new-feature coding tasks in `harbor_tasks/` (`click-choice-aliases`, `click-group-aliases`, `click-option-mutual-exclusion`, `click-formatter-table`, `click-testing-result-helpers`), passing `10/10` live `harbor==0.25.0` Docker trials (`5/5` `nop=0.0`, `5/5` `oracle=1.0`, `0` exceptions).
- Added `/v1/factory/*` FastAPI endpoints, `actuglyph factory ...` CLI subcommands, and `/factory` web console (`web/factory.html`, included in wheel data-files) while preserving all existing ActuGlyph `v3.2.0` Physical Intelligence Lab modules and frozen `v1.0.0` archives.
