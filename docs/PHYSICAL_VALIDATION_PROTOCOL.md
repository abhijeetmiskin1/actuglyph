# ActuGlyph — Physical Validation & Sim-to-Real Discrepancy Protocol (Workstream F)

## 1. Current Hardware Validation Status

**`NOT_EXECUTED_NO_PHYSICAL_RIG_ATTACHED`**

ActuGlyph does **not** claim real-world physical hardware validation without real physical measurements. All current geometric proofs are verified in the `SIMULATOR` tier via dual exact-rational/Shapely solvers.

## 2. Four-Tier Evidence Separation

| Evidence Tier | Scope & Source | Current Status |
| --- | --- | --- |
| **SIMULATOR** | Dual exact 2D/3D geometric solvers + independent verifier (`solve_action`, `verify_action`, `MotionSpace 2.0`). | **VERIFIED** (113+ automated tests, 0 solver disagreements accepted) |
| **SENSOR** | Caliper / laser-rangefinder physical clearance and pose measurements on a 3D-printed or laser-cut fixture. | **NOT_EXECUTED** (protocol + `compute_sim_to_real_discrepancy` ready) |
| **VISION** | Calibrated overhead/side camera photographs of the physical fixture evaluated through `BlindShield`. | **NOT_EXECUTED** (requires physical rig + authorized VLM) |
| **HUMAN** | Independent blind human review on `runs/human-audit/blind_review_fresh_v3.jsonl`. | **DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING** (`S09`) |

## 3. Reproducible Benchtop Experiment Protocol

1. **Fabricate 6 minimal fixture pairs** from `runs/compositional-physics-v3-clean` (e.g., 3 `FEASIBLE` + 3 `BLOCKED` battery-bay / multi-interlock acrylic plates at 1:1 mm scale, tolerance ±0.2 mm).
2. **Measure physical clearance** with digital calipers (`±0.05 mm`) and execute physical insertion/extraction to record ground-truth `observed_hardware_decision`.
3. **Compute sim-to-real discrepancy** using `compute_sim_to_real_discrepancy(sim_clearance_mm, measured_clearance_mm, sim_decision, observed_hardware_decision, evidence_tier="SENSOR")`.
4. **Capture standardized photos** and evaluate authorized VLMs through `BlindShield` to compare synthetic-render vs. physical-photo accuracy without mixing evidence tiers.
