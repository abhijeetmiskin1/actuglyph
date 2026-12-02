# ActuGlyph v1.3.0-rc.1 — Spatial Intelligence Acceptance Matrix (`SP01–SP30`)

Linked baseline matrix: `TWINLAB_ACCEPTANCE_MATRIX.md` (`v1.2.0-rc.1`).
Release candidate status: **`v1.3.0-rc.1`** (held at RC pending host live browser inspection `SP28`).

| Gate | Requirement | Status | Verification Evidence |
| :--- | :--- | :--- | :--- |
| **SP01** | Correct canonical geometry mapping | **PASS** | `backend_to_viewer(x,y,z)->(x,z,-y)` exact inverse verified in `test_twinlab_3d.py` |
| **SP02** | Rendering accuracy | **PASS (Static/Logic)** | Near-plane clipping (`NEAR_PLANE=12`), outward CCW winding + back-face culling, HiDPI scaling in `viewer3d.js` |
| **SP03** | Camera and picking correctness | **PASS (Static/Logic)** | Back-faces & ghost geometry excluded from `hitRegions`; `fitSelected`, 6 presets, camera bookmarks implemented |
| **SP04** | Renderer lifecycle | **PASS (Static/Logic)** | On-demand render, `visibilitychange` auto-pause, `ResizeObserver` disconnect, full `dispose()` |
| **SP05** | Physical editing | **PASS** | Stale-revision HTTP 409, NaN/Inf rejection, primary + independent verification before commit |
| **SP06** | Revision integrity | **PASS** | Parent revision, operation log, timestamp, undo/redo truncation tested in `test_twinlab_3d.py` |
| **SP07** | Certified 3D translation | **PASS** | Dual exact-rational engines (`solve_3d_cuboid_translation` vs `verify_3d_cuboid_translation_cspace`), `contact_policy`, multi-obstacle earliest event |
| **SP08** | Collision-event semantics | **PASS** | Explicit `INITIAL_STATE`, `CLEAR_PREFIX_VERIFIED`, `FIRST_CONTACT_CERTIFIED`, `COLLISION_WITNESS`, `COLLISION_INTERVAL`, `MOTION_COMPLETE`, `UNKNOWN` |
| **SP09** | PathForge search correctness | **PASS** | Lazy 6-connected bounded A* (admissible Manhattan) & Dijkstra, asymmetric C-space expansion, bounded cache |
| **SP10** | Independent path verification | **PASS** | Every segment verified by both exact engines; `verify_path_certificate` rejects corrupted hash/waypoints/cost |
| **SP11** | Path certificate integrity | **PASS** | Explicit `OPTIMAL_IN_DECLARED_FINITE_GRAPH`, `VERIFIED_FEASIBLE_PATH`, `NO_PATH_IN_DECLARED_GRAPH`, `SEARCH_LIMIT_REACHED` |
| **SP12** | Clearance Field | **PASS** | Exact C-space expanded obstacle outlines + bounded 2D grid sampling (`<= 40x40`) + 3D overlay |
| **SP13** | Motion Composer | **PASS** | Typed sequential action validator + physical event stream + UI tab in `twinlab.js` |
| **SP14** | Sequential action correctness | **PASS** | Cumulative state transitions verified; halts on first collision and marks downstream steps `UNEXECUTED` |
| **SP15** | TwinCompare | **PASS** | Synchronized dual viewers with sync toggle, Ghost Overlay, separated Physical/Appearance/Verification diffs |
| **SP16** | Experiment persistence | **PASS** | Save, list, rename (`PATCH`), confirm-gated delete (`DELETE ?confirm=true`) tested |
| **SP17** | Premium design system | **PASS (Static)** | Integrated 5-tab Spatial Workstation layout in `twinlab.js` reusing existing design tokens |
| **SP18** | Five-theme acceptance | **PASS (Static)** | Studio White, Signature Gold, Titanium Silver, Classic Research, Spectrum RGB preserved intact |
| **SP19** | Button and command functionality | **PASS (API/Static)** | All toolbar/tab buttons wired to real backend endpoints & viewer handlers |
| **SP20** | Accessibility | **PASS (Static)** | `aria-label` attributes, semantic status text+badges, keyboard focus preservation |
| **SP21** | Responsive layout | **BLOCKED (Browser)** | CSS responsive grids preserved; live mobile viewport visual inspection requires host browser (`SP28`) |
| **SP22** | Performance | **PASS** | Measured in `verification/performance-v1.3.0-rc.1.json` (PathForge, Clearance Field, glTF/GLB, peak memory) |
| **SP23** | glTF correctness | **PASS** | Fixed mm->m (`0.001`), 24-vertex outward normals, PBR materials, 4-byte alignment, `validate_gltf_export` PASS |
| **SP24** | Export provenance | **PASS** | Sidecar manifest records world hash, revision, units, scale factor, coordinate convention, buffer SHA-256 |
| **SP25** | Public/private isolation | **PASS** | Direct API tests confirm HTTP 403 for `public_blind` on glTF, GLB, edit, measure, compose, and experiment save |
| **SP26** | Existing benchmark integrity | **PASS** | Frozen `v1.0.0` (`81d7987`), archives, pilot runs, and human-audit records untouched |
| **SP27** | Spatial benchmark quality | **PASS** | 28-task cohort (`runs/spatial-benchmark/cohort_v1.jsonl`, 22 feasible + 6 no-path), 100% independently verified |
| **SP28** | Actual browser verification | **BLOCKED** | Playwright not installed in `.venv`, Chrome `/Applications/Google Chrome.app` sandbox-restricted, local sockets restricted |
| **SP29** | Jury demonstration | **PASS (Offline)** | Deterministic 10-stage offline demonstration supported via Jury Presentation Mode + TwinLab/PathForge |
| **SP30** | Final release integrity | **PASS** | `actuglyph-v1.3.0-rc.1.zip` cleanly archived from `feature/spatial-intelligence-workstation`, SHA-256 verified |

## Conditional Advanced Gates

| Gate | Requirement | Status | Verification Evidence |
| :--- | :--- | :--- | :--- |
| **SP-ADV01** | Multiview cohort | **DEFERRED** | Prioritized core renderer fixes, PathForge, Clearance Field, Motion Composer, GLB export, and 28-task spatial benchmark |
| **SP-ADV02** | GLB export | **PASS** | `export_twin_to_glb` + `validate_glb_bytes` + `/v1/twin/scenes/{id}/export/glb` verified |
| **SP-ADV03** | Verified path simplification | **PASS** | Bounded greedy shortcutting reduces cost, dual-verifies shortcuts, and reclassifies optimality to `VERIFIED_FEASIBLE_PATH` |
