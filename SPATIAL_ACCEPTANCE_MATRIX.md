# ActuGlyph v1.5.0-rc.1 — Final Completion Contract Acceptance Matrix (`U01–U28` & `US01–US03`)

Linked prior matrices: `TWINLAB_ACCEPTANCE_MATRIX.md` (`v1.2.0-rc.1`), `v1.3.0-rc.1` (`SP01–SP30`), `v1.4.0-rc.1` (`SI01–SI31`).
Release candidate status: **`v1.5.0-rc.1`** (`ENGINEERING_COMPLETE_EXTERNAL_BLOCKERS` — held at RC pending host live browser verification `U25/U26` and external scientific evaluations `US01–US03`).

## Three-Level Application Acceptance Summary

- **Level 1 — Backend & Frontend Logic:** **PASS** (57/57 pytest tests passing, FastAPI TestClient API & isolation checks, exact-rational geometry/planning/robustness/pixel-equivalence fixtures, JS syntax checks)
- **Level 2 — Browser Fixture (`BROWSER_FIXTURE_VERIFIED`):** **BLOCKED** (Playwright not installed in `.venv`; `/Applications/Google Chrome.app` sandbox-restricted)
- **Level 3 — Live Browser E2E (`LIVE_BROWSER_E2E_VERIFIED`):** **BLOCKED** (Local TCP listening sockets and system browser execution restricted inside sandbox)

## Product Acceptance Gates (`U01–U28`)

| Gate | Requirement | Status | Verification Level & Evidence |
| :--- | :--- | :--- | :--- |
| **U01** | Source preservation | **PASS** | Branched from `9c7227d`; frozen `v1.0.0` (`81d7987`) and all prior archives/tags untouched |
| **U02** | Canonical geometry correctness | **PASS** | Exact inverse mapping + dual exact-rational solvers (`test_twinlab_3d.py`, `test_spatial_workstation.py`) |
| **U03** | Rendering correctness | **PARTIAL (Level 1)** | Sutherland-Hodgman near-plane clipping + back-face culling + HiDPI in `viewer3d.js`; live visual check blocked (`U26`) |
| **U04** | Component selection | **PARTIAL (Level 1)** | Back-faces, ghost geometry & uncertainty envelopes excluded from `hitRegions`; `isolateSelected` added |
| **U05** | Physical editing | **PASS (Level 1)** | Stale-revision HTTP 409, NaN/Inf rejection, primary + independent verification before commit |
| **U06** | Professional workstation layout | **PARTIAL (Level 1)** | Unified 8-tab workstation + Next-Action Guidance banner + Focus Mode toggle in `twinlab.js` |
| **U07** | Scenario workflow | **PASS (Level 1)** | Scenario Composer persistence (`/v1/twin/scenarios`) + deterministic `recommend_next_action` (`/v1/twin/guidance`) |
| **U08** | Path verification | **PASS** | Whole-body containment + dual-engine continuous checks + independent bounded Dijkstra optimality oracle |
| **U09** | Route comparison | **PASS** | 4 objectives + binary-search max clearance + non-dominated set (no invented combined safety score) |
| **U10** | Robustness visualization | **PASS (Level 1)** | Exact `Fraction` union enclosures + admissible counterexample finder + translucent envelopes |
| **U11** | Observation permissions | **PASS** | Server-side blind Active Perception Arena (`/v1/twin/arena/sessions/*`) strips private truth until locked |
| **U12** | Active perception workflow | **PASS (Level 1)** | Request view within budget, filter compatible worlds by exact pixel hash, lock decision, unlock evidence |
| **U13** | Motion integration | **PASS** | `follow_verified_path` in `motion_composer.py` re-verifies segments and invalidates stale world-hash certificates |
| **U14** | Experiment persistence | **PASS** | Save, list, rename, confirm-gated delete, scenario persistence, separated experiment bundle |
| **U15** | Evidence inspection | **PASS (Level 1)** | Evidence Inspector tab + `/v1/twin/evidence/recorded-failure` + separated public/evaluator export |
| **U16** | Recorded experiment replay | **PASS (Level 1)** | Serves genuine archived `verification/live-failure-investigation-v1.0.0.json` badged `RECORDED_REAL_INFERENCE` |
| **U17** | Five-theme consistency | **PARTIAL (Level 1)** | Studio White, Signature Gold, Titanium Silver, Classic Research, Spectrum RGB preserved; live visual check `U26` |
| **U18** | Working controls | **PARTIAL (Level 1)** | All controls wired to live endpoints/handlers; live DOM click verification blocked (`U26`) |
| **U19** | Accessibility | **PARTIAL (Level 1)** | `aria-label` controls, semantic text+badges, keyboard focus; live screen-reader/contrast check `U26` |
| **U20** | Responsive layout | **BLOCKED** | Requires host browser viewport inspection (`U26`) |
| **U21** | Performance and lifecycle | **PASS (Backend)** | Measured in `verification/performance-v1.5.0-rc.1.json`; `dispose()` / `ResizeObserver` / `visibilitychange` in `viewer3d.js` |
| **U22** | Scientific evidence integrity | **PASS** | Multiview cohort zero-leakage & pixel-equivalence audit PASS; historical pilot & CounterForge records untouched |
| **U23** | Public/private protection | **PASS** | Server-side Arena isolation + `public_blind` HTTP 403 on glTF/GLB/bundle/compose/measure; local evaluator boundary documented |
| **U24** | Export integrity | **PASS** | Meter-scaled glTF 2.0 + GLB 2.0 structural validators + separated public/evaluator experiment bundle |
| **U25** | Browser fixture acceptance | **BLOCKED** | Playwright unavailable in `.venv` and system Chrome restricted in sandbox |
| **U26** | Live browser acceptance | **BLOCKED** | Local TCP listening sockets & browser execution restricted inside sandbox |
| **U27** | Jury demonstration | **PASS (Offline)** | Deterministic 8-stage offline demonstration supported via Jury Mode + Unified Workstation |
| **U28** | Release integrity | **PASS** | `actuglyph-v1.5.0-rc.1.zip` cleanly archived from `feature/physical-intelligence-studio-ultimate`, SHA-256 verified, 0 secret hits |

## External Scientific Requirements (`US01–US03`)

| Gate | Requirement | Status | Notes |
| :--- | :--- | :--- | :--- |
| **US01** | Actual multiview evaluation | **BLOCKED** | No authorized live VLM API key configured (`GEMINI_API_KEY` etc. `not_configured`); Protocol A/B/C harness ready |
| **US02** | Actual active-observation evaluation | **BLOCKED** | Requires fresh authorized VLM credential; blind Arena & metric denominators verified |
| **US03** | Fresh human visual validation | **BLOCKED** | Fresh balanced 20-item cohort `runs/human-audit/blind_review_fresh_v3.jsonl` prepared; requires actual human reviewers |
