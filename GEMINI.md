# ActuGlyph — Permanent Autonomous Engineering Instructions (Master Directive 13)

**Project:** ActuGlyph — Certified Physical Intelligence Studio (*See. Reason. Act. Prove.*)  
**Repository:** `/Users/abhijeetmiskin/AppData/Hack2s/actuglyph`  
**Active Branch:** `feature/physical-intelligence-studio-ultimate`  
**Frozen Official Competition Release:** `v1.0.0` @ `81d7987` (`actuglyph-v1.0.0.zip`, `actuglyph-v1.0.0-jury-pack.zip`)

## Permanent Autonomous Completion Loop
1. Read `.mission/state.json`, `.mission/checkpoint.md`, and `SPATIAL_ACCEPTANCE_MATRIX.md`.
2. Reconcile actual repository state (`git status`, `git rev-parse HEAD`) from evidence rather than prior conversational summaries.
3. Select the highest-priority unfinished executable requirement (P0 -> P1 -> P2) without requesting routine continuation prompts.
4. Inspect only relevant source files and tests before editing; establish correctness invariants first.
5. Implement the simplest mathematically correct change using standard algorithms and minimal dependencies.
6. Run targeted verification tests and repair confirmed defects automatically (maximum 3 attempts per root cause).
7. Update `SPATIAL_ACCEPTANCE_MATRIX.md` and `.mission/state.json` with exact observed evidence.
8. Do not invent new scope after the completion contract is frozen; do not create new minor versions (`v1.6+`) without meaningful verified changes.
9. Terminate ONLY under a defined condition: `COMPLETE`, `ENGINEERING_COMPLETE_EXTERNAL_BLOCKERS`, `TIME_BUDGET_EXHAUSTED`, `RESOURCE_LIMIT`, `OWNER_STOPPED`, `AUTHORIZATION_REQUIRED`, or `NO_PROGRESS`.

## Non-Negotiable Scientific & Security Rules
- Preserve frozen `v1.0.0` tag (`81d7987`), all prior release archives (`v0.3.0` through `v1.5.0-rc.1`), locked benchmark datasets, and historical model/human-review records untouched.
- Never reuse the previously exposed Gemini API key, expose credentials, commit secrets, auto-spend money, or bypass security/sandbox boundaries.
- Never publish offline mock scores (`is_mock=True`), synthetic human reviews, or artificial screenshots as real scientific or visual acceptance evidence.
- Never import `actuglyph.geometry` or `shapely` inside `src/actuglyph/verifier/`.
- Keep `.mission/` files excluded from public benchmark dataset exports and release archives.
- Maintain strict separation between Level 1 (backend/logic), Level 2 (browser fixture), and Level 3 (live browser E2E) acceptance.
