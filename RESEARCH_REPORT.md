# ActuGlyph v1.0.0 — Technical Research Report

**Tagline:** *See. Reason. Act. Prove.*  
**Track:** Innodata Frontier AI Hackathon 2026 — Visual Task Factory  
**Release:** `v1.0.0` (commit `81d7987`, archive SHA-256 `622e0c726e2874a979029a34ac15ff6e229d0fa9355c5a6fc50df54deb58d45b`)

---

## 1. Problem Statement
Frontier multimodal models can often identify mechanical parts in diagrams, yet fail when asked whether a rigid physical action is actually permitted under geometric clearance, rotational sweep, or disassembly-order constraints. Static multiple-choice VQA datasets rarely verify whether a model's answer reflects physical geometry rather than superficial visual or textual shortcuts.

## 2. Why Visual Recognition Is Insufficient for Physical Action Reasoning
Recognizing a battery, housing wall, or wrench does not establish whether the battery's swept extraction corridor clears both walls by at least 2 mm, whether a 70° wrench arc collides with a post mid-sweep despite clear endpoints, or whether an inner fastener is inaccessible until an outer shield is removed. Physical action reasoning requires binding visual layout to continuous motion geometry and action preconditions.

## 3. Existing Benchmark Limitations
- **Unverified or LLM-generated labels:** Ground truth can drift from true geometry on tight-margin cases.
- **Confounded variation:** Changing visual appearance often alters geometry, preventing clean separation of physical sensitivity from visual invariance.
- **Static accuracy reporting:** A single accuracy number does not distinguish true geometric understanding from label priors or shortcut guessing.
- **Lack of diagnostic follow-up:** When a model fails, static benchmarks cannot isolate which obstacle or constraint framing drove the error.

## 4. ActuGlyph's Contribution
ActuGlyph is a deterministic, independently verified Visual Task Factory and physical intelligence evaluation laboratory answering five questions:
1. Can a model determine whether a physical action is feasible?
2. Does its answer flip when the decisive physical constraint changes (**Physical Mutation Sensitivity**)?
3. Does its answer hold when only irrelevant appearance changes (**Appearance Invariance**)?
4. Can its proposed multi-step plan actually execute (**ActionReplay**)?
5. Can observed failures be automatically reduced and probed (**CounterForge** & **FaultTrace**)?

## 5. Mathematical Reference Verification
Every determinate task is verified by two strictly isolated engines:
- **Primary Solver (`geometry/`):** Continuous 2D swept volumes using Shapely (`@lru_cache`, broad-phase AABB/radial pruning, adaptive angular subdivision with explicit `UNKNOWN` deferral).
- **Independent Verifier (`verifier/`):** AST-enforced zero imports from `geometry/` or `shapely`. Uses standard-library exact rational `fractions.Fraction` AABB clearance, continuous Separating Axis Theorem (SAT) for convex polygons, and analytic clamped radial projection for rotational capsule-vs-circle sweeps.
- **ProofCertificate:** Seals `scene_hash`, `question_hash`, `reference_answer`, tolerances, clear-interval partitions or collision witnesses, and independent plan replay (including `unreachable_plan` verification for blocked dependency tasks). Tasks with any solver disagreement or `UNKNOWN` decision are rejected.

## 6. Physical Mutation Testing (CausalMatrix)
Each task family forms a 2×2 factorial matrix (`A1`, `A2`, `B1`, `B2`):
- **Physical flip (`A1 ↔ A2`, `B1 ↔ B2`):** A targeted physical operator (`resize_opening`, `shift_blocker`, `change_tool_dimensions`) flips feasibility while preserving question semantics.
- **Appearance invariance (`A1 ↔ B1`, `A2 ↔ B2`):** Palette and hatch mutations alter pixels while preserving `geometry_hash()` bit-for-bit and holding the reference answer constant.

## 7. BoundaryAtlas
Maps physical decision boundaries over 1D parameter sweeps via `O(log M)` monotonic binary search (5 verified reference queries on an `M = 81` opening-width grid, isolating `[79.5, 80.5]` mm around the `80.0` mm analytic threshold) and certifies non-monotonic 3-interval blocker domains (`FEASIBLE [40, 90]`, `BLOCKED [100, 220]`, `FEASIBLE [230, 280]`).

## 8. Executable ActionReplay
Multi-step disassembly worlds use immutable `AssemblyState`, Kahn's topological ordering, and parent-pointer BFS/Dijkstra search. Candidate plans are checked strictly as JSON action sequences (`ActionReplay`, zero code execution) against preconditions and per-step geometric clearance.

## 9. Minimum Intervention (InterventionIQ)
Given a blocked assembly and a finite set of declared physical modifications with costs, InterventionIQ enumerates candidates in ascending cost order with dual-engine verification and emits a finite-domain `InterventionOptimalityCertificate` (e.g., candidate `C` at cost `3.0`, `PROVEN_OPTIMAL` after proving lower-cost candidates remain `BLOCKED`).

## 10. Uncertainty-Aware Observation (ToleranceTwin & ViewQuest)
Strictly separated into an `uncertainty_suite` partition:
- **ToleranceTwin:** Uses exact `Fraction` interval bounds over independent opening/target manufacturing tolerances to certify `ALWAYS_FEASIBLE`, `ALWAYS_BLOCKED`, or `TOLERANCE_DEPENDENT`, independently verifying both extreme physical realizations.
- **ViewQuest & Observation-to-Action:** Pairs two worlds whose initial camera images are bit-for-bit identical (`initial_image_identical = True`), then scores active observation requests and terminal physical actions (`GOAL_REACHED`, `INSUFFICIENT_EVIDENCE`, `UNNECESSARY_OBSERVATION`, `INVALID_ACTION`).

## 11. Structural Benchmark Diversity
ActuGlyph audits structural diversity honestly by separating core functional topology from non-interfering auxiliary components:

| Cohort | Tasks | Verified Certs | Core Physical Structures | Full Signatures | Aux-Part Inflation | Dependency Graphs | Composed Tasks |
|---|---:|---:|---:|---:|---:|---:|---:|
| `runs/smoke` | 48 | 48 | 4 | 12 | 8 | 2 | 0 |
| `runs/pilot` | 24 | 24 | 4 | 6 | 2 | 2 | 0 |
| `runs/fixed-320` (locked) | 320 | 320 | 5 | 30 | 25 | 2 | 0 |
| `runs/structural-generalization` | 92 | 92 | **24** | 24 | **0** | **8** | **8** |

In `runs/structural-generalization` (`72` `fixed_test` + `20` `held_out_confirmation`, `manifest_sha256: 10afdda364ee...`), composed multi-mechanism tasks (`composed_wrench_and_extract`) pass automated **Mechanism Necessity Ablation** checks (`Original: BLOCKED`, `Ablation A [remove rotational blocker]: FEASIBLE`, `Ablation B [remove fastener release dependency]: BLOCKED` → `VERIFIED_COMPOSITIONAL_NECESSARY`).

## 12. Actual Model Evaluation & Human Audit
### Real Frontier Evaluation (`OFFICIAL_FRONTIER_EVALUATION`)
- **Model:** `gemini-3.5-flash-lite` (`runs/pilot`, 24 tasks / 6 families, `contains_mock: false`, `0` parse errors, `18` valid responses, `6` HTTP 429 rate-limited transport errors).
- **Overall accuracy:** `33.33%` (`8/24`; `44.44%` among `18` valid responses; 95% family-clustered bootstrap CI `[12.5%, 54.17%]`).
- **Physical Mutation Pair Accuracy (PMS):** `8.33%` (`1/12` pairs; `raw_flip_rate = 16.67%`).
- **Appearance Pair Accuracy:** `25.0%` (`3/12` pairs; `raw_invariance_rate = 50.0%`).
- **Complete-Family Accuracy:** `0.0%` (`0/6` families).
- **Per-mechanism accuracy:** `dependency_planning: 75.0% (3/4)`, `rotational_clearance: 25.0% (2/8)`, `translational_feasibility: 25.0% (3/12)`.
- **Three-Tier Fingerprint Distinction:** `BENCHMARK_COVERAGE: 10/10`, `REFERENCE_VERIFICATION: 10/10`, `MODEL_CAPABILITY_MEASUREMENT: 5/10` measured on `gemini-3.5-flash-lite` (benchmark coverage is never reported as model intelligence).

### Blind Human Review (`runs/human-audit/submitted_reviews.jsonl`)
- **Submissions:** `20` blind items reviewed by `1` human reviewer (`abhijeet-01`, `0` automated test submissions counted), `20/20` matched against certificates.
- **Ambiguity flag rate:** `5.0%` (`1/20`).
- **Human-certificate agreement:** `35.0%` (`7/20`). Inter-annotator agreement is `null` because only one reviewer has participated so far; the low single-reviewer agreement highlights that visually estimating tight millimeter clearances without explicit numeric callouts is also challenging for humans under quick inspection.

## 13. CounterForge Failure Reduction (Live Experiment)
- **Target:** `gemini-3.5-flash-lite` on failed pilot task `ag-5056434b5cc8` (`9` live requests, `0` transport errors, `is_mock: false`).
- **Repeatability:** Confirmed `3/3` failures (`[false, false, false]`).
- **Reduction:** Removing `right_wall` preserved the failure (`[true, false, false]`), yielding reduced scene `ag-world-bb-2026001-r2` with complexity `[5, 0, 20, 7] → [4, 0, 16, 6]` (**20.0% component reduction**, **20.0% vertex reduction**). This is a budget-bounded greedy reduction, not a proof of global minimality.
- **Left-wall trial:** Removing the left wall eliminated the observed failure across three reported trials under the tested configuration (`[true, true, true]`).

## 14. FaultTrace Exploratory Diagnostics (Live Experiment)
On `ag-5056434b5cc8` (`4` live requests, `0` transport errors, `1` response per intervention):
- `matched_control` (`control`): `B` (incorrect)
- `measurement_evidence` (`added_evidence`): `B` (incorrect)
- `object_identification` (`clarification`): `A` (correct)
- `constraint_clarification` (`clarification`): `A` (correct)

These are **exploratory behavioral observations** from a single response per intervention; they do not expose hidden internal reasoning or establish universal generalization without larger held-out confirmation runs.

## 15. Practical Applications
- Pre-deployment physical-reasoning evaluation for robotics and industrial maintenance copilots.
- Automated regression testing of multimodal models on CAD-like clearance and assembly constraints.
- Certified synthetic curriculum generation (`SkillForge`) for targeted post-training.

## 16. Limitations
- **2D / 2.5D rigid-body scope:** ActuGlyph models planar rigid translation, planar rotation, z-layers, and discrete fastener dependencies—not full 3D deformable or frictional dynamics.
- **Small live sample size:** Live Gemini evaluation covers the 24-task pilot (with 6 HTTP 429 rate-limit drops) and one live CounterForge/FaultTrace case; larger multi-model sweeps on `fixed-320` and `structural-generalization` remain future work.
- **Single human reviewer:** Blind human review currently has 20 items from 1 reviewer (`inter_annotator_exact_agreement: null`).
- **Private portal schema:** Exact Hack2skill upload form fields require participant login.

## 17. Reproduction Instructions
```bash
cd /Users/abhijeetmiskin/AppData/Hack2s/actuglyph
.venv/bin/pytest tests -q
.venv/bin/actuglyph verify --dataset runs/smoke
.venv/bin/actuglyph verify --dataset runs/fixed-320
.venv/bin/actuglyph verify --dataset runs/structural-generalization
.venv/bin/python scripts/demo_workflow.py
```
Measured baseline (`verification/performance-v1.0.0-rc.2.json`, macOS arm64, Python 3.11.18): `35.43 tasks/s` generation, `429.07 tasks/s` verification, `7.62 MB` Python `tracemalloc` peak, `88.45 MB` OS process RSS.

## 18. Related Work
- **OmniCAD** ([arxiv.org/abs/2608.22637](https://arxiv.org/abs/2608.22637)): 3D CAD assembly reasoning across 25k assemblies and multiple viewpoints.
- **DominoBench** ([arxiv.org/html/2611.20385v2](https://arxiv.org/html/2611.20385v2)): minimal pairs and hint ladders for physical causal reasoning.
- **ASAP** ([asap.csail.mit.edu](https://asap.csail.mit.edu/)): physics-based assembly sequence planning (MIT CSAIL, ICRA 2024).
