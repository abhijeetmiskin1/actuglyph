# ActuGlyph Engineering Ledger (v0.3.0)

| Field | Value |
|---|---|
| Authoritative Repository | `/Users/abhijeetmiskin/AppData/Hack2s/actuglyph` |
| Host Environment | macOS 26.3 (Apple Silicon ARM64, Python 3.11.18 `.venv`) |
| Prior Local Baseline | `d8edc55` (Campaign 0 contracts) |
| Release Target | `v0.3.0` |

## Issue / Resolution Log

### 1. Repository & Sandbox Provenance Reconciliation
- **Evidence:** Local macOS repo was at `d8edc55` (Campaign 0 only); earlier v0.2.0 code had been written in an isolated Linux sandbox (`1295c32`).
- **Root cause:** Subagent execution switched runtime to cloud sandbox without host mount.
- **Chosen solution:** Built authoritative v0.3.0 directly in `/Users/abhijeetmiskin/AppData/Hack2s/actuglyph` on macOS, verified all tests and benchmarks directly on host `.venv`, and packaged `actuglyph-v0.3.0.zip` alongside the repo.
- **Verification:** `pytest tests -v`, `scripts/benchmark.py`, and all CLI commands exited 0 on macOS.

### 2. Geometry & Certificate Audit
- **Evidence:** Audited translation clearance semantics, rotation initial overlap, full 360° sweeps, angular wraparound, `UNKNOWN` boundary deferral, and plan certificate replay.
- **Root cause:** Initial rotation subdivision could abort with `UNKNOWN` before inspecting remaining intervals containing certified collisions; `valid_plan` certificates did not independently replay `plan_action_ids`; `verifier` needed explicit initial-pose overlap checks for rotation.
- **Chosen solution:** Added deferred `UNKNOWN` handling in `geometry/rotation.py`, exact rational squared-Euclidean clearance in `verifier/translation_verifier.py`, initial-pose overlap check in `verifier/rotation_verifier.py`, independent plan replay + option-answer binding in `verifier/certificate.py`, and `DisagreementArtifact` capture in `verifier/checker.py`.
- **Changed files:** `src/actuglyph/geometry/{shapes,translation,rotation}.py`, `src/actuglyph/verifier/{translation_verifier,rotation_verifier,certificate,checker}.py`.
- **Verification:** `tests/geometry/test_geometry_audit.py` and `tests/adversarial/test_verifier_certificates.py` pass on macOS.

### 3. Algorithmic Efficiency Improvements
- **Evidence:** Measured baseline & optimized latencies in `verification/performance-baseline.json`.
- **Chosen solution:** `@lru_cache` on immutable Shapely conversions, conservative `O(1)` AABB/radial broad-phase pruning, parent-pointer BFS/Dijkstra with `PlanSearchStats` + Kahn's topological sort, streaming JSONL + transactional indexed SQLite batch inserts, and `O(log M)` monotonic binary search in BoundaryAtlas.
- **Verification:** 48-task dataset generates in 1.032 s (2.91 MB peak Python memory) and verifies in 0.081 s (592.7 tasks/sec).

### 4. New v0.3.0 Capabilities
- **BoundaryAtlas (`src/actuglyph/mutations/boundary_atlas.py`):** Certified `O(log M)` monotonic binary search (5 queries on `M=81` grid), `O(M)` nonmonotonic blocker enumeration (`FEASIBLE -> BLOCKED -> FEASIBLE`), locked 6-margin visual sweep (`runs/boundary-atlas`), and single-pass `O(M)` model boundary analyzer.
- **InterventionIQ (`src/actuglyph/mutations/intervention_iq.py`):** Finite-domain minimum-cost physical intervention solver with `PROVEN_OPTIMAL`, `PROVEN_TIED_OPTIMAL`, and `BEST_KNOWN_UNPROVEN` (when a cheaper candidate is `UNKNOWN`) certificates (`runs/intervention-iq`).
- **ViewQuest (`src/actuglyph/worlds/viewquest.py`):** Certified bit-identical initial PNG (`initial_image_identical: true`) for feasible vs. blocked occluded worlds and minimum-cost resolving view enumeration (`runs/viewquest`).

### 5. Gemini Model Deprecation & Provider Readiness
- **Evidence:** Official Gemini API docs (`ai.google.dev/gemini-api/docs/models`, checked 2026-12-02) deprecate `gemini-2.5-flash` effective Dec 1, 2026 in favor of `gemini-3.5-flash-lite` / `gemini-3.8-flash`.
- **Chosen solution:** Updated `GeminiVisionAdapter` default to `gemini-3.5-flash-lite`, added `discover_models()`, and added `trial_id`-aware content-addressed caching in `evaluation/arena.py`.
- **Remaining limitation:** No `GEMINI_API_KEY` or `OPENAI_API_KEY` present in host shell environment (`V3-G7` / `V3-G8` remain `BLOCKED`).
