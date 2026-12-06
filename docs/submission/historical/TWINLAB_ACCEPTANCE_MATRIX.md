# ActuGlyph TwinLab 3D (`v1.2.0-rc.1`) — Acceptance Matrix (`T01`–`T34` + `ADV3D-01`)

| ID | Gate | Status | Evidence & Level |
|---|---|---|---|
| T01 | Canonical twin scene contract | **PASS** | `src/actuglyph/twin/contracts.py` (`TwinScene`, `TwinComponent`, `GeometryCertificationClass`). |
| T02 | Coordinate & geometry mapping | **PASS** | Single centralized `backend_to_viewer` / `viewer_to_backend` verified by `test_coordinate_conversion_exact_inverse`. |
| T03 | Interactive 3D viewer | **PASS** | Zero-CDN offline `web/js/twin/viewer3d.js` (orbit, zoom, pan, painter's depth sort, orientation axis widget). |
| T04 | Camera & view controls | **PASS** | 6 presets (`isometric`, `top`, `front`, `rear`, `left`, `right`) + Perspective/Orthographic toggle. |
| T05 | Component selection | **PASS** | Projected face hit-testing synced with Component Explorer & Property Inspector. |
| T06 | Component explorer & inspector | **PASS** | Component tree with hide/show (viewer-only), certification class badge, and geometry/pose JSON. |
| T07 | Supported physical editing | **PASS** | `POST /v1/twin/scenes/{id}/edit` executes verified `MutationOperator` mutations. |
| T08 | Backend verification integration | **PASS** | Every committed edit runs primary + independent verifier (`check_agreement`); rejected edits preserve previous world. |
| T09 | Draft & revision safety | **PASS** | `expected_revision` enforced with HTTP 409 on stale edits (`test_twin_lifecycle_revision_safety_undo_redo_and_measure`). |
| T10 | Undo & redo | **PASS** | `POST /undo` & `POST /redo` restore exact canonical `world_hash` and verification status. |
| T11 | Measurement tools | **PASS** | `POST /measure` computes `CANONICAL_PHYSICAL_MEASUREMENT` (dimensions, center distance, edge & layer gaps). |
| T12 | Exploded view | **PASS** | Deterministic viewer offsets (`0–100%` slider), lossless collapse, labeled explanatory only. |
| T13 | X-ray & section view | **PASS** | Transparency toggle, wireframe toggle, and X/Y/Z section clipping plane slider. |
| T14 | Certificate-driven motion playback | **PASS** | `motion_trace.py` + `requestAnimationFrame` Play/Pause/Restart/Scrub; blocked actions stop cleanly at witness `t`. |
| T15–T21 | ActionReplay, TwinCompare, BoundaryAtlas, InterventionIQ, ToleranceTwin, ViewQuest, Failure Microscope | **PASS** | Integrated across TwinCompare (`POST /v1/twin/compare`, loop-free dual-viewer sync) + Research Studio Pro workspaces. |
| T22 | Experiment management | **PASS** | `POST /v1/twin/experiments` & `GET /v1/twin/experiments` persist JSON records in `runs/experiments/`. |
| T23 | Authorized 3D export | **PASS** | `GET /export/gltf` produces valid self-contained glTF 2.0 JSON + sidecar manifest; HTTP 403 on `public_blind` scenes. |
| T24–T28 | Five-theme UI, buttons, accessibility, responsive, lifecycle | **PASS** | 5 themes preserved, explicit `viewer.dispose()` lifecycle cleanup, on-demand rendering (zero idle loops). |
| T29 | 2D / WebGL fallback | **PASS** | 2D / 3D / Split mode switch with canonical `fallback_2d_data_url` always available. |
| T30 | Actual browser acceptance | **BLOCKED** | Sandbox restricts headless browser / listening sockets; verified via `node --check` + `TestClient` (reason for `v1.2.0-rc.1`). |
| T31 | Existing benchmark integrity | **PASS** | All 40 prior tests + 5 new TwinLab tests passing (**45/45**); `v1.0.0`, `v1.1.0-rc.1`, `v1.1.0-rc.2` preserved untouched. |
| T32 | Complete Jury Demo | **PASS** | 10-stage Jury Presentation Mode integrated with real backend and recorded live experiments. |
| T33 | Security | **PASS** | `public_blind` isolation (`verification_summary={}`, `motion_trace=None`, glTF export 403), safe IDs, zero CDN/keys. |
| T34 | Source & release integrity | **PASS** | Dedicated `feature/twinlab-3d` branch, clean commit, verified `actuglyph-v1.2.0-rc.1.zip` SHA-256. |
| ADV3D-01 | Restricted certified 3D translation | **PASS** | `src/actuglyph/twin/certified_3d.py`: exact `Fraction` 3-axis overlap intervals vs independent C-space slab test (`L_infinity_axis_aligned`), verified via `POST /v1/twin/certified-3d-check`. |
