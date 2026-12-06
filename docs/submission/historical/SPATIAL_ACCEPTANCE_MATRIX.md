# ActuGlyph v1.5.0-rc.14 — Consolidated Master Acceptance Matrix (`E01–E15`, `P01–P20`, `S01–S10`, `C01–C08`, `D01–D10`, `N01–N15`)

Consolidated authoritative index (`74` rows covering all `78` unique gate IDs, with `P02–P06` grouped into 1 row): **70 PASS, 4 PARTIAL (`C06`, `N07`, `N09`, `N14`), 4 BLOCKED (`S05`, `S06`, `D08`, `S09` deferred), 0 FAILED**.
Mission status: **`ENGINEERING_COMPLETE_EXTERNAL_BLOCKERS`** (`S09` explicitly `DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING`; host Chromium `P09`/`P10`/`P12`/`P17–P19` **PASSED 15/15 with 0 console errors** on `v1.5.0-rc.12` and `v1.5.0-rc.13` at `2026-12-03T13:07:32Z` with `host_browser` scope exit `0`; `rc.14` adds **PACER 2.1**: zero-overlap `compositional-physics-v3-clean` with `>= 12` canonical label-invariant action/dependency structures, 5-strategy WorldForge benchmark with 95% CIs, strict PACER 2.1 schema verifier, 7-channel BlindShield audit, sim-to-real discrepancy protocol, and competition evidence package).

## Engineering Gates (`E01–E15`)

| Gate | Requirement | Status | Evidence |
| :--- | :--- | :--- | :--- |
| **E01** | Source integrity | **PASS** | Clean branch `feature/physical-intelligence-studio-ultimate`; zero untracked secrets |
| **E02** | Historical release preservation | **PASS** | Frozen `v1.0.0` (`81d7987`), jury pack, and all `v1.1`–`v1.5-rc.1` archives preserved with verified SHA-256 |
| **E03** | Physical geometry correctness | **PASS** | Dual exact-rational 3D cuboid translation + earliest-event & contact-policy tests (`57/57` pytest) |
| **E04** | Independent reference verification | **PASS** | Independent `verifier/` (zero `shapely`/`geometry` imports) + C-space slab verifier agreement |
| **E05** | Path feasibility | **PASS** | PathForge 2.0 whole-body containment + dual-engine continuous segment verification |
| **E06** | Optimality scope | **PASS** | Independent bounded Dijkstra oracle (`verify_path_optimality_independent`) separates feasibility vs optimality |
| **E07** | Robust verification | **PASS** | Exact `Fraction` conservative union enclosures + admissible counterexample finder + independent re-derivation |
| **E08** | Observation correctness | **PASS** | ViewForge deterministic PIL renderer + bit-for-bit pixel equivalence + `O(W*A)` min-informative selector |
| **E09** | Motion composition | **PASS** | Cumulative-state sequential validator + `follow_verified_path` + stale world-hash certificate invalidation |
| **E10** | Data persistence | **PASS** | Session undo/redo, experiment CRUD + confirm-gated delete, scenario persistence |
| **E11** | Export integrity | **PASS** | Meter-scaled glTF 2.0 + binary GLB 2.0 + structural buffer/bounds validators + separated experiment bundle |
| **E12** | Clean installation | **PASS** | Verified isolated `import actuglyph` & `.venv/bin/actuglyph doctor` from `/tmp` outside repo CWD |
| **E13** | Resource limits | **PASS** | Hard caps on obstacles, grid samples, expansions, deadlines, sequence length, and edge cache |
| **E14** | Security | **PASS** | Server-side blind Arena truth isolation, `public_blind` HTTP 403, NaN/Inf/path-traversal rejection, 0 secret hits |
| **E15** | Offline operation | **PASS** | Full world generation, verification, 3D twin, PathForge, Robust Twin, ViewForge, glTF/GLB & Jury Mode run offline |

## Product Gates (`P01–P20`)

| Gate | Requirement | Status | Verification Level & Evidence |
| :--- | :--- | :--- | :--- |
| **P01** | Professional application layout | **PASS** | Host Chromium verified (`0ff8c47`, 14/14 screenshots, 0 console errors) across desktop `1440x900` and mobile `390x844` |
| **P02–P06** | Five themes (White/Gold/Silver/Classic/RGB) | **PASS** | All 5 themes visually verified in host Chromium (`01` White, `02` Gold, `03` Silver, `04` Classic, `05` RGB, 0 console errors) |
| **P07** | Typography and icon consistency | **PASS** | Visually verified in host Chromium across all 14 views (`verification/screenshots/01..14`) |
| **P08** | Working controls | **PASS** | All nav views, theme selector, Jury Mode, and BoundaryAtlas SVG points verified live in host Chromium (`0ff8c47`) |
| **P09** | Interactive 3D | **PASS** | Host Chromium verified (`v1.5.0-rc.12`, `2026-12-03T12:49:07Z`, `p09_orbit_drag_ok: true`, `15-twinlab-interactive-3d.png`, 0 console errors) |
| **P10** | Camera and picking | **PASS** | Host Chromium verified (`v1.5.0-rc.12`, `p10_camera_and_pick_ok: true`: Top/Iso camera presets, component tree pick, Fit Sel, 0 console errors) |
| **P11** | Physical editing | **PASS (Level 1)** | Stale-revision HTTP 409, NaN/Inf rejection, primary + independent verification before commit |
| **P12** | Motion playback | **PASS** | Host Chromium verified (`v1.5.0-rc.12`, `p12_motion_playback_ok: true`: Play/Pause/Restart + step controls, 0 console errors) |
| **P13** | Integrated research workflow | **PASS (Level 1)** | Unified experiment identity across Constraints, PathForge, Robust, ViewForge, Clearance, Motion, Evidence, Exps |
| **P14** | Experiment management | **PASS (Level 1)** | Save, list, rename, confirm-gated delete, scenario persistence, separated bundle export |
| **P15** | Error recovery | **PASS (Level 1)** | Stale revision 409, invalid mutation 400/422 preserving prior world, timeout `SEARCH_LIMIT_REACHED` |
| **P16** | Accessibility | **PASS (Level 1+2)** | `aria-label`, semantic badges + text, `:focus-visible`, `@media (prefers-reduced-motion: reduce)` verified in CSS and host Chromium |
| **P17** | Responsive layout | **PASS** | Desktop `1440x900` and mobile `390x844` single-row nav strip visually inspected (`01-overview-white.png`, `14-mobile.png`, 0 console errors) |
| **P18** | Actual browser verification | **PASS** | Real macOS host Chromium Playwright run (`verification/browser-ui-verification.json`, `status: PASS`, `captured_count: 14`, `console_errors: []`) on `0ff8c47` |
| **P19** | Visual inspection | **PASS** | Real host screenshots visually inspected (`01`, `05`, `07`, `13`, `14`) confirming BoundaryAtlas 6/6 SVG points and mobile single-row nav |
| **P20** | Performance | **PASS (Backend)** | Measured in `verification/performance-v1.5.0-rc.1.json` (51.44 MB RSS, 0.99 MB Python peak); browser GPU FPS not measured |

## Science Gates (`S01–S10`)

| Gate | Requirement | Status | Evidence |
| :--- | :--- | :--- | :--- |
| **S01** | Historical benchmark preservation | **PASS** | `runs/smoke`, `runs/fixed-320`, `runs/structural-generalization`, `runs/pilot` preserved & verified |
| **S02** | Visual task validity | **PASS** | 24-task `runs/multiview-spatial-v1/` (40 PNGs, 8/8 ambiguous pairs pixel-identical & answer-divergent) kept separate from 28-task planner fixtures |
| **S03** | Independent certificates | **PASS** | All physical, path, and robust certificates independently audited by second verifier |
| **S04** | Actual authorized multimodal evaluation | **PASS (Historical)** | Preserved `v1.0.0` real `gemini:gemini-3.5-flash-lite` pilot (`N=24`, 18 valid, 6 HTTP 429, 33.33% overall / 44.44% valid) |
| **S05** | Actual multiview evaluation | **BLOCKED** | Requires fresh rotated VLM API key or local vision model (exposed key excluded; Protocol A/B/C harness ready) |
| **S06** | Actual active-observation evaluation | **BLOCKED** | Requires fresh authorized VLM credential (blind Arena & separate-denominator metrics ready) |
| **S07** | Honest metric reporting | **PASS** | Separate denominators verified in `compute_protocol_metrics` & `compute_evaluation_metrics` |
| **S08** | Genuine failure investigation | **PASS** | Archived real CounterForge (`[5,0,20,7]->[4,0,16,6]`) & FaultTrace (`verification/live-failure-investigation-v1.0.0.json`) served as `RECORDED_REAL_INFERENCE` |
| **S09** | Fresh human visual validation | **BLOCKED (DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING)** | Owner explicitly deferred human validation for later; fresh balanced 20-item blind cohort `runs/human-audit/blind_review_fresh_v3.jsonl` ready (zero fabricated reviews) |
| **S10** | Reproducible evidence | **PASS** | Content-addressed hashes, provenance sidecars, `scripts/resume_acceptance.py` verified |

## Competition Gates (`C01–C08`)

| Gate | Requirement | Status | Evidence |
| :--- | :--- | :--- | :--- |
| **C01** | Reliable jury demonstration | **PASS (Offline)** | Deterministic 8-stage offline demonstration via Jury Mode + Unified Workstation |
| **C02** | Offline fallback | **PASS** | Zero CDN dependencies; deterministic CPU rendering & verification |
| **C03** | Research report | **PASS** | `RESEARCH_REPORT.md` preserved on `main` (`009ac1e`) & jury pack |
| **C04** | Presentation preparation | **PASS** | `PRESENTATION_OUTLINE.md`, `DEMO_SCRIPT.md`, `JURY_QA.md` preserved |
| **C05** | Submission artifacts | **PASS** | `actuglyph-v1.0.0.zip` & `actuglyph-v1.0.0-jury-pack.zip` verified untouched |
| **C06** | Official requirement verification | **PARTIAL** | Organizer emails confirm Dec 6 2026 deadline & 1–4 member (solo valid) eligibility; login-gated portal form requires owner login |
| **C07** | Exact package provenance | **PASS** | All release archives SHA-256 verified with 0 secret hits |
| **C08** | Frozen fallback preservation | **PASS** | Frozen `v1.0.0` (`81d7987`) verified intact |

## Discovery Intelligence Gates (`D01–D10`)

| Gate | Requirement | Status | Evidence |
| :--- | :--- | :--- | :--- |
| **D01** | Campaign persistence | **PASS** | `runs/campaigns/camp-*.json` via `create_research_campaign` & `POST /v1/twin/campaigns` |
| **D02** | Frozen evaluation configuration | **PASS** | Immutable `frozen_config` + SHA-256 `frozen_config_hash` |
| **D03** | Request-budget enforcement | **PASS** | Bounded `request_budget <= 500`, `generation_limit <= 24`, explicit `remaining_budget` |
| **D04** | Verified failure identification | **PASS** | `extract_failure_fingerprints` separates HTTP 429 transport failures from valid reasoning errors on `runs/pilot/evaluation_gemini.jsonl` |
| **D05** | Repeatability evidence | **PASS** | Links genuine archived CounterForge repeatability (`verification/live-failure-investigation-v1.0.0.json`) |
| **D06** | Targeted verified task synthesis | **PASS** | `synthesize_targeted_tasks` verifies every task via dual exact engines / PathForge certificate audit + duplicate rejection |
| **D07** | Fixed/discovery/confirmation separation | **PASS** | Disjoint seed ranges + `verify_partition_isolation` asserts zero family overlap; `FIXED` locked (`HTTP 400`) |
| **D08** | Actual authorized campaign results | **BLOCKED** | Requires fresh rotated VLM credential (exposed key excluded; never substituted with mock outputs) |
| **D09** | Honest comparison metrics | **PASS** | `compute_discovery_comparison_metrics` reports separate rates & documents adaptive discovery bias |
| **D10** | Reproducible evidence export | **PASS** | `GET /v1/twin/campaigns/{id}/export` exports campaign, partition-isolation proof & fingerprints |

## Directive 16–22 Hardening & Scientific Discovery Gates (`N01–N15`)

| Gate | Requirement | Status | Evidence (`v1.5.0-rc.10`) |
| :--- | :--- | :--- | :--- |
| **N01** | Campaign atomicity & immutable configuration | **PASS** | `fcntl.flock` + atomic `os.replace`, `validate_campaign_integrity`, `reserve_campaign_budget` (16-thread + 10-OS-process race tests + 3-window real `os._exit(9)` crash recovery) |
| **N02** | Structural partition isolation (`SceneDNA 2.0`) | **PASS** | Order-invariant & ID-rename-invariant `SceneDNA 2.0`; 49-task `actuglyph-compositional-physics-v1` (38 composed multi-mechanism tasks, 28 core structures, 0 cross-partition contamination) |
| **N03** | Visual answerability & leakage validation | **PASS** | `BlindShield` enforced in `run_evaluation` & `/v1/twin/blindshield/audit`, `public_blind` HTTP 403 isolation, blind Arena truth isolation, zero-leakage multiview cohort audit |
| **N04** | Independently verified motion certificates | **PASS** | PathForge 3D C-space certificates + independent Dijkstra optimality oracle + `follow_verified_path` stale-cert invalidation |
| **N05** | Physical decision-boundary discovery | **PASS** | `discover_decision_boundary` coarse grid scan (`grid_samples=9`) across non-UNKNOWN points + bisection + dual-sided verified synthesis; finite-grid scope disclosed |
| **N06** | Reproducible counterexample reduction | **PASS (Archived)** | Genuine CounterForge reduction (`verification/live-failure-investigation-v1.0.0.json`) + Failure Genome categories (`extract_failure_fingerprints`) |
| **N07** | Controlled ambiguity & active perception | **PARTIAL** | ViewForge pixel-verified 24-task multiview cohort + blind Active Perception Arena verified (Level 1); live VLM evaluation blocked on fresh API credential |
| **N08** | Robust uncertainty classification | **PASS** | Exact `Fraction` conservative enclosures (`ROBUST_PATH_VERIFIED`, `COUNTEREXAMPLE_REALIZATION_FOUND`, `ROBUST_CERTIFICATION_INCONCLUSIVE`) |
| **N09** | Matched-budget adaptive discovery, Autopilot & Hypothesis Lab | **PARTIAL** | `AdaptiveFrontierBandit` (UCB1 + SceneDNA novelty), `run_discovery_autopilot`, `compute_structural_difficulty`, and frozen Hypothesis Lab verified offline + deterministic fixture benchmark (`77/77` pytest); live VLM evaluation blocked on fresh credential |
| **N10** | Declarative experiment compilation | **PASS** | Strict allowlist `compile_experiment_spec` & `POST /v1/twin/experiments/compile` rejecting unknown fields, nested containers, code/exec keys, NaN/Inf, path traversal, and oversized budgets |
| **N11** | Resumable research campaign execution | **PASS** | `transition_campaign_status` (`pause`/`resume`/`cancel`), `POST /v1/twin/campaigns/{id}/lifecycle`, cancelled campaigns reject reservations |
| **N12** | Evidence-backed Intelligence Atlas | **PASS** | `build_intelligence_atlas` & `GET /v1/twin/atlas` with asymptotic Wilson score 95% CIs (`wilson_score_asymptotic_95`) on archived pilot and explicit `NOT_EVALUATED` for unrun cohorts |
| **N13** | Real 3D interaction, mobile UX & renderer consistency | **PASS (14-View Browser)** | Real host Chromium `PASS` (`14/14` screenshots, `0` console errors on `0ff8c47`, including fixed `07-boundary-atlas.png` and `14-mobile.png` single-row nav strip) |
| **N14** | Current candidate reproducibility | **PARTIAL** | Non-editable wheel (`actuglyph-1.5.0rc5-py3-none-any.whl`) verified in clean `/tmp` venv; clean archive verified (0 secrets, 0 `.mission/`); Docker CLI unavailable in sandbox |
| **N15** | Standalone research capsule 2.0 verification | **PASS** | `export_research_capsule` & `verify_research_capsule` separating `format_valid`, `hashes_match`, `reproducible_generation`, `physical_proof_valid` (catches tampered decisions even with recomputed SHA-256) |
