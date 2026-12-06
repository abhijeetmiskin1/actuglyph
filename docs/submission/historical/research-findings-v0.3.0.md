# ActuGlyph v0.3.0 Research Findings & Evaluation Status

## E1 — Automated Reference Correctness & Verification Evidence (HOST_VERIFIED)
- **Smoke dataset (`runs/smoke`, seed 42):** 48 accepted tasks across 12 four-member 2×2 factorial families (`translational_feasibility`: 24, `rotational_clearance`: 12, `dependency_planning`: 12), 7 unique structural signatures, 0 rejected, 48/48 `ProofCertificate` checks passing, exact bit-for-bit reproduction verified.
- **BoundaryAtlas (`runs/boundary-atlas`, seed 42):** Certified `opening_width_mm` boundary on `battery_bay` (`M=81` grid, 0.5 mm step) localized in **5 reference queries** via `O(log M)` binary search (`nearest_verified_blocked=95.5 mm`, `nearest_verified_feasible=96.5 mm`, numerical exclusion band `0.05 mm`). Nonmonotonic `blocker_x_mm` sweep correctly recovered 3 intervals: `FEASIBLE -> BLOCKED -> FEASIBLE`.
- **InterventionIQ (`runs/intervention-iq`, seed 42):** Certified `PROVEN_OPTIMAL` minimum-cost intervention (`C`, cost 3.0) with lower-cost candidates `A` (cost 1.0) and `B` (cost 2.0) independently proven `BLOCKED`.
- **ViewQuest (`runs/viewquest`, seed 701):** Verified bit-identical initial PNG (`sha256: 6becc4a8...`) across feasible vs. blocked occluded worlds and certified `shroud_removed_cutaway` (cost 2.0) as the minimum-cost resolving view.

## E2–E9 — Real Multimodal Model Experiments (BLOCKED ON CREDENTIALS)
- **Status:** No real multimodal model responses have been collected yet because `GEMINI_API_KEY` and `OPENAI_API_KEY` are not configured in the host environment.
- **Policy:** Offline mock adapter tests (`is_mock=True`) are strictly isolated to unit/integration tests and are NOT reported here as empirical model results.
- **Immediate execution command once credentials are set:**
  ```bash
  export GEMINI_API_KEY="<authorized_key>"
  .venv/bin/python -m actuglyph evaluate --dataset runs/smoke --adapter gemini:gemini-3.5-flash-lite --budget-requests 48
  .venv/bin/python -m actuglyph report --run runs/smoke --out runs/smoke/report.md
  ```
