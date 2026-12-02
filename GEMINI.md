# ActuGlyph — Permanent Autonomous Engineering Instructions

**Mission:** Complete competition-ready **ActuGlyph 1.0** (`v1.0.0` / `v1.0.0-rc.1`).  
**Repository:** `/Users/abhijeetmiskin/AppData/Hack2s/actuglyph`

## Permanent Execution Loop
1. Read `.mission/GOAL.md`, `.mission/state.json`, `.mission/tasks.json`, and `.mission/checkpoint.md`.
2. Reconcile actual repository state (`git status`, `git rev-parse HEAD`).
3. Select the highest-priority unfinished executable task (P0 -> P1 -> P2).
4. Inspect only relevant source files and tests before editing.
5. Implement the simplest mathematically correct change with appropriate complexity.
6. Run targeted verification tests and repair confirmed defects (max 3 retries per root cause).
7. Record verified evidence in `.mission/progress.jsonl`, `.mission/state.json`, `IMPLEMENTATION_LEDGER.md`, and `ACCEPTANCE_MATRIX.md`.
8. Advance automatically to the next executable task without waiting for user prompts.
9. Stop ONLY when a defined stop condition in `.mission/GOAL.md` is met (`COMPLETE`, `ENGINEERING_COMPLETE_EXTERNAL_BLOCKERS`, `TIME_BUDGET_EXHAUSTED`, `RESOURCE_LIMIT`, `NO_PROGRESS`, `OWNER_STOPPED`, or `AUTHORIZATION_REQUIRED`).

## Non-Negotiable Rules
- Never expose credentials, commit secrets, or bypass security policies.
- Never publish offline mock scores (`is_mock=True`) as real frontier model results.
- Never keep `.mission/` files inside public benchmark dataset exports.
- Never import `actuglyph.geometry` or `shapely` inside `src/actuglyph/verifier/`.
- Preserve existing released artifacts (`actuglyph-v0.3.0.zip`).
