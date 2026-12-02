# ActuGlyph v1.4.0-rc.1 — Spatial Intelligence & Active Perception Acceptance Matrix (`SI01–SI31` + `SP01–SP30`)

Linked baseline matrix: `TWINLAB_ACCEPTANCE_MATRIX.md` (`v1.2.0-rc.1`) & `v1.3.0-rc.1` (`SP01–SP30`).
Release candidate status: **`v1.4.0-rc.1`** (held at RC pending host live browser inspection `SI28` and external scientific evaluations `SI-S01–S03`).

## Directive 11 Scoped Gates (`SI01–SI31`)

| Gate | Requirement | Status | Verification Evidence |
| :--- | :--- | :--- | :--- |
| **SI01** | Source and baseline integrity | **PASS** | Branched cleanly from `c1f8aaa`; `v1.0.0` (`81d7987`) and all prior archives untouched |
| **SI02** | Rendering correctness | **PASS (Static/Logic)** | Sutherland-Hodgman convex polygon near-plane clipping (`clipPolyNearPlane`) + outward CCW back-face culling |
| **SI03** | Camera and selection correctness | **PASS (Static/Logic)** | Back-faces, ghost geometry & uncertainty envelopes excluded from `hitRegions`; `fitSelected` & bookmarks |
| **SI04** | Renderer lifecycle | **PASS (Static/Logic)** | On-demand render, `visibilitychange` auto-pause, `ResizeObserver` disconnect, full `dispose()` |
| **SI05** | Professional workstation layout | **PASS (Static)** | Unified 7-tab workstation in `twinlab.js` (Constraints, PathForge, Robust, ViewForge, Clearance, Motion, Exps) |
| **SI06** | Five-theme design quality | **PASS (Static)** | Studio White, Signature Gold, Titanium Silver, Classic Research, Spectrum RGB preserved |
| **SI07** | Actual button behavior | **PASS (API/Static)** | Every toolbar & tab button bound to live backend endpoints / viewer handlers |
| **SI08** | Physical editing correctness | **PASS** | Stale-revision HTTP 409, NaN/Inf rejection, primary + independent verification |
| **SI09** | Whole-body workspace containment | **PASS** | `body_in_workspace_bounds` checks all corners `[ref + ext_min, ref + ext_max]`; tested on asymmetric extents |
| **SI10** | Path feasibility verification | **PASS** | Dual exact-rational segment checks + `verify_path_certificate` rejecting hash/waypoint/cost tampering |
| **SI11** | Honest optimality classification | **PASS** | `verify_path_optimality_independent` (bounded Dijkstra oracle) separates `VERIF_FEASIBILITY_ONLY` vs `VERIF_OPTIMALITY_INDEPENDENT` |
| **SI12** | Route comparison | **PASS** | `compare_certified_routes` + binary-search `find_max_guaranteed_clearance` + non-dominated set (no invented combined score) |
| **SI13** | Robust uncertainty contract | **PASS** | Immutable `UncertaintyContract` validating independent bounded intervals; rejects correlated models as `UNKNOWN` |
| **SI14** | Robust enclosure verification | **PASS** | Exact `Fraction` union enclosure; `verify_robust_path_certificate` re-derives enclosure from scratch |
| **SI15** | Robust path verification | **PASS** | Concrete admissible counterexample finder + `ROBUST_PATH_VERIFIED` planning + tampered contract rejection |
| **SI16** | Controlled multiview observations | **PASS** | Deterministic offline PIL renderer (`top`, `front`, `side`, `isometric`, `cutaway`) with SHA-256 pixel hashing |
| **SI17** | Minimum informative observation | **PASS** | Finite `O(W * A)` partition selector (`select_min_informative_observation`) verified on bit-for-bit equivalent pairs |
| **SI18** | Observation-to-action integration | **PASS** | `evaluate_active_perception_step` classifies all explicit behavioral outcomes + `/v1/twin/viewforge/demo` |
| **SI19** | Motion Composer integration | **PASS** | Cumulative-state sequential action validator + physical event stream + UI tab |
| **SI20** | Experiment persistence | **PASS** | Save, list, rename (`PATCH`), confirm-gated delete (`DELETE ?confirm=true`), separated experiment bundle export |
| **SI21** | Scientific visualization | **PASS (Static/Logic)** | Distinct overlays for verified paths, alt paths, Clearance Field slices, Ghost Overlay, and translucent Uncertainty Envelopes |
| **SI22** | Visual benchmark validity | **PASS** | 24-task ViewForge Multiview Benchmark (`runs/multiview-spatial-v1/`, 40 PNGs, 16 bit-for-bit pixel-identical ambiguous tasks) separate from 28-task planner fixture cohort |
| **SI23** | Public/private isolation | **PASS** | Direct API tests confirm HTTP 403 for `public_blind` on glTF, GLB, experiment-bundle, compose, measure; trusted local evaluator boundary explicitly documented |
| **SI24** | Export validation | **PASS** | Meter-scaled glTF 2.0 + binary GLB 2.0 + independent structural buffer/bounds validators + separated experiment bundle |
| **SI25** | Performance | **PASS** | Measured in `verification/performance-v1.4.0-rc.1.json` across PathForge, Robust Twin, ViewForge, glTF/GLB, and peak RSS |
| **SI26** | Accessibility | **PASS (Static)** | `aria-label` controls, semantic badges + text, keyboard focus preservation |
| **SI27** | Responsive layout | **BLOCKED** | Requires host browser viewport inspection (`SI28`) |
| **SI28** | Actual browser verification | **BLOCKED** | Playwright not installed in `.venv`, `/Applications/Google Chrome.app` sandbox-restricted, local sockets restricted |
| **SI29** | Existing scientific evidence preserved | **PASS** | Frozen `v1.0.0` (`81d7987`), pilot Gemini results, CounterForge/FaultTrace, and human audit records untouched |
| **SI30** | Integrated Jury Demo | **PASS (Offline)** | Deterministic 8-stage offline demonstration supported via Jury Mode + Unified Workstation |
| **SI31** | Final release integrity | **PASS** | `actuglyph-v1.4.0-rc.1.zip` archived from `feature/active-perception-studio`, SHA-256 verified, 0 secret hits |

## Conditional External Scientific Gates (`SI-S01–S03`)

| Gate | Requirement | Status | Notes |
| :--- | :--- | :--- | :--- |
| **SI-S01** | Actual multiview model evaluation | **BLOCKED** | No authorized live VLM API key configured (exposed key strictly excluded); benchmark & runner ready |
| **SI-S02** | Actual active-observation model evaluation | **BLOCKED** | Requires authorized live VLM credential; active-perception evaluator & protocol ready |
| **SI-S03** | Fresh human visual validation | **BLOCKED** | Requires actual human participants on the corrected blind review UI (never synthesized) |
