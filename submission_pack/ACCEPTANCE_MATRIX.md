# ActuGlyph v1.0.0 Final Acceptance Matrix

## Engineering Acceptance (`A01`–`A18`)

| ID | Requirement | Status | Evidence |
|---|---|---|---|
| A01 | Source and release integrity | **PASS** | Clean `main` Git history; `v0.3.0`, `v1.0.0-rc.1`, `v1.0.0-rc.2`, `v1.0.0-rc.3`, and `v1.0.0` archives verified by SHA-256. |
| A02 | Independent physical correctness | **PASS** | Dual-engine primary (Shapely) vs independent verifier (`fractions.Fraction` / SAT / analytic radial projection), AST-isolated (`0` Shapely imports in `verifier/`). |
| A03 | Certificate correctness | **PASS** | `verify_certificate` checks SHA-256 seals, tolerances, clear interval coverage, collision witnesses, plan replay, and `unreachable_plan` verification. |
| A04 | Reproducible generation | **PASS** | `runs/smoke` (48), `runs/pilot` (24), `runs/fixed-320` (320), `runs/structural-generalization` (92) verified; bit-for-bit reproduction confirmed. |
| A05 | Genuine structural diversity | **PASS** | `runs/structural-generalization` (92 tasks, 23 families): **24** genuine core physical structures, **8** dependency graphs, **16** action spaces, **0** auxiliary-part inflation, **8** composed tasks, 72 `fixed_test` + 20 `held_out_confirmation`. Locked `runs/fixed-320` preserved untouched and audited. |
| A06 | Visual validity | **PASS** | Deterministic metadata-stripped PNG rendering + VisionGuard margin/visibility gating verified on all cohorts. |
| A07 | Public/private artifact separation | **PASS** | Zero forbidden private keys in `public/tasks.jsonl`; blind human review serves public data only; strict `determinate_suite` vs `uncertainty_suite` partition. |
| A08 | Executable planning | **PASS** | Kahn topological ordering + parent-pointer BFS/Dijkstra + strict JSON `ActionReplay` verified across 8 distinct dependency graph topologies. |
| A09 | BoundaryAtlas | **PASS** | O(log M) monotonic binary search (5 queries on M=81) + non-monotonic 3-interval blocker certification verified. |
| A10 | InterventionIQ | **PASS** | Proven-optimal minimum-cost intervention (`C`, cost `3.0`, `PROVEN_OPTIMAL`) independently verified. |
| A11 | ViewQuest | **PASS** | Bit-identical initial observation (`initial_image_identical=True`) + optimal resolving cutaway view (`cost=2.0`). |
| A12 | ToleranceTwin | **PASS** | Exact rational `Fraction` interval math certifying `ALWAYS_FEASIBLE`, `ALWAYS_BLOCKED`, and `TOLERANCE_DEPENDENT` with independent extreme-case witnesses. |
| A13 | Observation-to-Action | **PASS** | Epistemic trace evaluator verified (`GOAL_REACHED`, `INSUFFICIENT_EVIDENCE`, `UNNECESSARY_OBSERVATION`, `INVALID_ACTION`). |
| A14 | Compositional reasoning | **PASS** | `composed_wrench_and_extract` verified with automated Mechanism Necessity Ablations (`VERIFIED_COMPOSITIONAL_NECESSARY`). |
| A15 | Actual application acceptance | **PASS** | Live browser walkthrough completed on `http://127.0.0.1:8000` (`GET /`, `/health`, scene generation, physical & appearance mutations, witness reveal, BoundaryAtlas, InterventionIQ, ToleranceTwin, and 20 Blind Human Review submissions — all HTTP 200 OK). |
| A16 | Clean installation | **PASS** | Clean isolated source-snapshot test passed AND host Docker Desktop build + container `doctor` passed (`docker build exit=0, container doctor exit=0`). |
| A17 | Security | **PASS** | Path traversal rejected (400/404), duplicate review HTTP 409, Gemini API key moved to `x-goog-api-key` header with error redaction, evaluation tier isolation, zero leaked secrets in Git. |
| A18 | Release packaging | **PASS** | Clean `git archive` packages for `v0.3.0`, `v1.0.0-rc.1`, `v1.0.0-rc.2`, `v1.0.0-rc.3`, and `v1.0.0` excluding caches, credentials, and mission logs. |

## Scientific & External Acceptance (`S01`–`S05`)

| ID | Requirement | Status | Evidence & Notes |
|---|---|---|---|
| S01 | Genuine model evaluation | **PASS** | Real `OFFICIAL_FRONTIER_EVALUATION` on `gemini:gemini-3.5-flash-lite` over `runs/pilot` (24 tasks, 18 valid responses, 6 HTTP 429 rate-limited, 0 parse errors): overall accuracy **33.33%** (**44.44%** among valid; 95% CI `[12.5%, 54.17%]`), PMS **8.33%** (`raw_flip_rate: 16.67%`), appearance pair accuracy **25.0%** (`raw_invariance_rate: 50.0%`), complete-family accuracy **0.0%**. Fingerprint updated (`5/10` dimensions model-measured). |
| S02 | Actual human validation | **PASS** | 20 blind human reviews submitted (`abhijeet-01`, `runs/human-audit/submitted_reviews.jsonl`), matched 20/20 against certificates, ambiguity flag rate **5.0%**, human-certificate agreement **35.0%** (single reviewer; inter-annotator agreement requires >=2 overlapping reviewers). |
| S03 | Official organizer compatibility | **PARTIAL** | Track, solo/1–4 team eligibility, and Dec 6 / Dec 20 dates confirmed from Hack2skill emails; exact portal form fields sit behind participant login (`hack2skill.com/event/innodata/dashboard/submissions`). |
| S04 | Genuine failure investigation | **PASS** | Live `gemini-3.5-flash-lite` failure investigation on `ag-5056434b5cc8` (`verification/live-failure-investigation-v1.0.0.json`, `is_mock: false`, `0` transport errors): CounterForge confirmed 3/3 repeatable failure (`[false, false, false]`) and reduced complexity `[5,0,20,7] -> [4,0,16,6]` by removing `right_wall` while proving `left_wall` is necessary for the failure; FaultTrace (`4` probes) identified behavioral sensitivity to object identity and motion/clearance constraint clarification. |
| S05 | Evidence-backed final demonstration | **PASS** | `scripts/demo_workflow.py` (`verification/integrated-demo-v1.0.0-rc.3.json`) + live browser walkthrough passed end-to-end with zero fake responses. |
