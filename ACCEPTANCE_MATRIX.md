# ActuGlyph v1.0.0-rc.3 Final Acceptance Matrix (Directive 05 Section 29)

## Engineering Acceptance (`A01`–`A18`)

| ID | Requirement | Status | Evidence |
|---|---|---|---|
| A01 | Source and release integrity | **PASS** | Clean `main` Git history; `v0.3.0`, `v1.0.0-rc.1`, `v1.0.0-rc.2`, and `v1.0.0-rc.3` archives verified by SHA-256. |
| A02 | Independent physical correctness | **PASS** | Dual-engine primary (Shapely) vs independent verifier (`fractions.Fraction` / SAT / analytic radial projection), AST-isolated (`0` Shapely imports in `verifier/`). |
| A03 | Certificate correctness | **PASS** | `verify_certificate` checks SHA-256 seals, tolerances, clear interval coverage, collision witnesses, plan replay, and `unreachable_plan` verification (defect fixed in `rc.3`). |
| A04 | Reproducible generation | **PASS** | `runs/smoke` (48), `runs/pilot` (24), `runs/fixed-320` (320), `runs/structural-generalization` (92) verified; bit-for-bit reproduction confirmed. |
| A05 | Genuine structural diversity | **PASS** | New `runs/structural-generalization` (92 tasks, 23 families): **24** genuine core physical structures, **8** dependency graphs, **16** action spaces, **0** auxiliary-part inflation, **8** composed tasks, 72 `fixed_test` + 20 `held_out_confirmation`. Locked `runs/fixed-320` preserved untouched and honestly audited. |
| A06 | Visual validity | **PASS** | Deterministic metadata-stripped PNG rendering + VisionGuard margin/visibility gating verified on all cohorts. |
| A07 | Public/private artifact separation | **PASS** | Zero forbidden private keys in `public/tasks.jsonl`; blind human review serves public data only; strict `determinate_suite` vs `uncertainty_suite` partition. |
| A08 | Executable planning | **PASS** | Kahn topological ordering + parent-pointer BFS/Dijkstra + strict JSON `ActionReplay` verified across 8 distinct dependency graph topologies. |
| A09 | BoundaryAtlas | **PASS** | O(log M) monotonic binary search (5 queries on M=81) + non-monotonic 3-interval blocker certification verified. |
| A10 | InterventionIQ | **PASS** | Proven-optimal minimum-cost intervention (`C`, cost `3.0`, `PROVEN_OPTIMAL`) independently verified. |
| A11 | ViewQuest | **PASS** | Bit-identical initial observation (`initial_image_identical=True`) + optimal resolving cutaway view (`cost=2.0`). |
| A12 | ToleranceTwin | **PASS** | Exact rational `Fraction` interval math certifying `ALWAYS_FEASIBLE`, `ALWAYS_BLOCKED`, and `TOLERANCE_DEPENDENT` with independent extreme-case witnesses. |
| A13 | Observation-to-Action | **PASS** | Epistemic trace evaluator verified (`GOAL_REACHED`, `INSUFFICIENT_EVIDENCE`, `UNNECESSARY_OBSERVATION`, `INVALID_ACTION`). |
| A14 | Compositional reasoning | **PASS** | `composed_wrench_and_extract` verified in both `runs/advanced-suite` and `runs/structural-generalization` with automated **Mechanism Necessity Ablations** (`VERIFIED_COMPOSITIONAL_NECESSARY`). |
| A15 | Actual application acceptance | **PARTIAL** | All FastAPI routes, 10-stage integrated demo (`scripts/demo_workflow.py`), and `web/index.html` JS syntax (`node --check`) verified; live browser DOM walkthrough restricted by sandbox (Playwright not installed, system browser outside sandbox). |
| A16 | Clean installation | **PASS** | Clean isolated source-snapshot test passed (`verification/clean-isolated-install-v1.0.0-rc.2.json`) and host Docker Desktop build passed (`docker build -t actuglyph:1.0.0-rc.2 .`, exit 0, manifest `sha256:07b91a0cb...`). |
| A17 | Security | **PASS** | Path traversal rejected (400/404), duplicate review HTTP 409, malformed response handling, evaluation tier isolation, zero leaked secrets. |
| A18 | Release packaging | **PASS** | Clean `git archive` packages for `v0.3.0`, `v1.0.0-rc.1`, `v1.0.0-rc.2`, and `v1.0.0-rc.3` excluding caches, credentials, and mission logs. |

## Scientific & External Acceptance (`S01`–`S05`)

| ID | Requirement | Status | Evidence & Notes |
|---|---|---|---|
| S01 | Genuine model evaluation | **BLOCKED** | 0 hosted vision provider credentials configured; local AI runtimes unavailable inside sandbox. 3-tier fingerprint explicitly reports `MODEL_CAPABILITY_MEASUREMENT: 0/10 (AWAITING_REAL_MODEL_EVALUATION)`. |
| S02 | Actual human validation | **BLOCKED** | 48 blind items exported (`runs/human-audit/blind_review.jsonl`), reviewer guide + hardened API ready; 0 real human submissions recorded yet (never fabricated). |
| S03 | Official organizer compatibility | **PARTIAL** | Verified via participant emails (Hack2skill `1a230795f47f915e`, `1a22b528194f746c`, `1a225e291d76052e`): Visual Task Factory track, solo or 1–4 team eligible, Build Phase ends Dec 6, 2026 11:59 PM IST, Grand Finale Dec 20 New Delhi. Exact portal submission form fields sit behind Hack2skill login. |
| S04 | Genuine failure investigation | **BLOCKED** | CounterForge, FaultTrace, and SkillForge verified end-to-end on offline tests; awaiting a real model evaluation (`S01`) to investigate genuine model failures. |
| S05 | Evidence-backed final demonstration | **PASS** | `scripts/demo_workflow.py` (`verification/integrated-demo-v1.0.0-rc.3.json`) executed all 10 stages against real backend routes with zero fake responses. |
