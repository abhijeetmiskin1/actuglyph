# ActuGlyph v1.0.0 — Jury Q&A Preparation

### 1. Why is this different from existing physical reasoning benchmarks?
Most benchmarks provide static images with human- or LLM-labeled answers and report one accuracy score. ActuGlyph procedurally generates deterministic mechanical worlds, certifies every reference answer with two mathematically independent engines, tests paired physical flips and geometry-preserving appearance twins (`CausalMatrix`), verifies multi-step plans via JSON replay (`ActionReplay`), and automatically reduces and probes live model failures (`CounterForge` and `FaultTrace`).

### 2. How do you know the reference answer is correct?
Every determinate task requires strict agreement between two isolated engines: a Shapely swept-volume solver (`geometry/`) and an AST-isolated verifier (`verifier/`) using exact `fractions.Fraction` clearance, continuous SAT, and analytic clamped radial projection. Both outputs are sealed into a SHA-256 `ProofCertificate` that is independently re-checked during dataset verification.

### 3. What if both solvers contain the same defect?
Shared modeling assumptions (e.g., 2D rigid-body clearance definitions) are explicitly documented in `motion_assumptions` inside every `ProofCertificate`. To minimize correlated implementation bugs, the two engines share zero geometry code (`verifier/` has an AST test forbidding `shapely` and `geometry/` imports), use distinct algorithms (polygonal sweeps vs exact rational / SAT / analytic projection), and are tested against Hypothesis property tests, analytical edge cases, and blind human review.

### 4. How do you ensure a question requires visual understanding?
Options are randomized per seed, public task IDs are neutral hashes, PNG metadata is stripped, and `VisionGuard` checks that decisive components are visible and above minimum pixel-margin thresholds. Matched physical twins share identical question wording and palettes while flipping only geometry. The evaluation harness also supports `text_only` and `swapped_image` control modes.

### 5. Why not use an LLM to generate reference answers?
Evaluating multimodal models using LLM-generated ground truth introduces circular bias and silent geometric errors, especially near tight clearance boundaries. Using deterministic mathematical verification guarantees exact, reproducible reference answers independent of any neural model.

### 6. How do you prevent dataset leakage?
Public model-facing files (`public/tasks.jsonl`, `public/images/`) are strictly isolated from private evaluator files (`private/tasks.jsonl`, `witnesses/`, `proof_overlays/`), verified by automated forbidden-key checks. Held-out layouts are partitioned into `held_out_confirmation`, uncertainty tasks sit in `uncertainty_suite`, and Model Arena adapters receive only public prompts and public PNGs.

### 7. How do you measure meaningful structural variation?
`actuglyph diversity-audit` separates genuine core physical structures (stripping non-interfering auxiliary parts) from full structural signatures, dependency graphs, action spaces, parameter geometries, and appearance-only variants. Our audit honestly exposed that `fixed-320` had 5 core structures (with 25 signatures from auxiliary parts), which motivated building `runs/structural-generalization` with **24** genuine core structures, **8** dependency graphs, and **0** auxiliary-part inflation.

### 8. What does the CounterForge failure reduction prove?
On the archived pilot model task `ag-5056434b5cc8`, CounterForge confirmed a 3/3 repeatable failure and reduced complexity by **20%** in components (`5→4`) and vertices (`20→16`) by removing `right_wall` while preserving the reference answer and certificate. Removing `left_wall` eliminated the observed failure across three reported trials under the tested configuration. This demonstrates a verified smaller failing instance under a bounded search budget—not global minimality or universal causal necessity.

### 9. What does FaultTrace actually establish?
FaultTrace provides controlled exploratory behavioral probes. On `ag-5056434b5cc8`, matched control and added measurement evidence both produced incorrect answers, while object identification and constraint clarification produced correct answers. Because each intervention was tested once on one task, we report these strictly as exploratory behavioral observations—not claims about hidden model internals or universal generalization.

### 10. Can ActuGlyph simulate unrestricted real-world physics?
No. ActuGlyph intentionally models deterministic 2D/2.5D rigid-body translation, planar rotation, z-layers, manufacturing tolerance intervals, and discrete fastener dependencies. This scope is what enables exact rational verification and zero-ambiguity proof certificates; full 3D deformable or frictional dynamics are outside v1.0.0 scope.

### 11. What happens when the model answers correctly?
Correct answers are logged with full provenance (model ID, prompt/image hashes, latency, token counts) and paired across `CausalMatrix` families to check whether the model *also* flips correctly on the physical twin and remains invariant on the appearance twin. On our live pilot, the archived pilot model achieved 33.33% overall accuracy but **0.0%** complete-family accuracy.

### 12. How does the system scale?
Generation uses streaming JSONL writes and transactional SQLite batch inserts (`35.43 tasks/s` generate, `429.07 tasks/s` verify, `7.62 MB` Python `tracemalloc` peak, `88.45 MB` OS RSS on macOS arm64). BoundaryAtlas uses `O(log M)` binary search rather than linear sweeps, and Model Arena caches responses by `(provider, model, prompt_hash, image_hash, control_mode, trial_id)` for crash-safe resumption.

### 13. Why would an AI company use this?
AI labs and robotics teams need verifiable, non-saturated evaluations that separate visual recognition from physical action understanding, diagnose *why* a model fails on specific spatial constraints, and generate certified synthetic training data (`SkillForge`) targeting observed failure modes.

### 14. What are the project's limitations?
(1) 2D/2.5D rigid-body scope; (2) live evaluation currently covers 1 frontier model (the archived pilot model) on the 24-task pilot (with 6 HTTP 429 drops) plus 1 live diagnostic case; (3) blind human review currently has 20 items from 1 reviewer (`35%` agreement, `null` inter-annotator agreement), showing tight visual clearances can be hard even for humans; (4) exact Hack2skill portal form fields sit behind participant login.
