# Release Notes — ActuGlyph v3.3.0 (Harbor v0.25.0 Coding Task Factory)

- **Release Date (UTC):** `2026-12-06`
- **Compulsory Upstream Baseline:** `pallets/click` `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, BSD-3-Clause)
- **Harbor Target:** `harbor==0.25.0`

## Highlights
- Added `src/actuglyph/task_factory/` implementing AST-based Click repository analysis, candidate discovery, spec/test/oracle generation, Harbor `v0.25.0` packaging, strict schema/security validation, isolated local worktree execution (`nop`/`oracle`/`negative`/reproducibility), Harbor Docker execution integration, persistent JSON registry, and ZIP export.
- Generated and verified 5 distinct new-feature coding tasks in `harbor_tasks/` (`click-choice-aliases`, `click-group-aliases`, `click-option-mutual-exclusion`, `click-formatter-table`, `click-testing-result-helpers`).
- Added `/v1/factory/*` FastAPI endpoints, `actuglyph factory ...` CLI subcommands, and `/factory` web console (`web/factory.html`) while preserving all existing ActuGlyph `v3.2.0` Physical Intelligence Lab modules and frozen `v1.0.0` archives.
