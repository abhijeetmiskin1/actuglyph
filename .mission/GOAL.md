# ActuGlyph 1.0 Completion Goal

Deliver a competition-ready, independently audited **ActuGlyph 1.0** (`v1.0.0` if all external gates pass, or `v1.0.0-rc.1` if external blockers remain) satisfying gates `F01–F20` in `ACCEPTANCE_MATRIX.md`.

## Mandatory Engineering Gates (`F01–F15`)
Source integrity, physical correctness, certificate integrity, seeded generation, meaningful structural variation (>=30 structural signatures across expanded corpus), visual validity & invalid rejection, dataset integrity & reproducibility, planning correctness, BoundaryAtlas hardening, InterventionIQ hardening, ViewQuest + Observation-to-Action, ToleranceTwin, Mechanism Composition, Research Studio + Blind Human Review UI, clean isolated installation, security verification, and checksummed release packaging.

## External-Dependency Gates (`F16–F20`)
Real authorized multimodal model evaluation (`GEMINI_API_KEY` / `OPENAI_API_KEY`), actual blind human reviewer completion, private organizer portal schema check, real failure diagnostics, and live model demo.

## Stop Conditions
`COMPLETE` | `ENGINEERING_COMPLETE_EXTERNAL_BLOCKERS` | `TIME_BUDGET_EXHAUSTED` | `RESOURCE_LIMIT` | `NO_PROGRESS` | `OWNER_STOPPED` (via `.mission/STOP`) | `AUTHORIZATION_REQUIRED`.
