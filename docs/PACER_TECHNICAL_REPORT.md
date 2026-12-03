# PACER 2.0 — Proof-Constrained Adaptive Counterexample and Evidence Reduction

## 1. Research Question & Proposed Contribution

How can we discover, classify, and minimize mechanical physical-reasoning failures in vision-language models (VLMs) **without** admitting visually ambiguous tasks, label leakage, cosmetic shortcuts, or unverified counterexample labels?

**Proposed contribution:** Proof-constrained adaptive discovery and reduction of mechanical VLM failures under coupled physical, observational, semantic, compositional, and behavioral invariants. PACER 2.0 builds explicitly on established foundations ([Delta Debugging](https://www.st.cs.uni-saarland.de/publications/files/zeller-tse-2002.pdf), [GReduce](https://arxiv.org/abs/2402.04623), [VerifAI](https://people.eecs.berkeley.edu/~sseshia/pubdir/verifai-cav19.pdf), [MetaRA](https://arxiv.org/abs/2605.19307), [Minimal Video Pairs](https://arxiv.org/abs/2506.09987), [FATE-VLA](https://arxiv.org/abs/2606.02307), [CHAIN](https://arxiv.org/abs/2602.21015), [CausalPhys](https://arxiv.org/abs/2606.05966)) rather than claiming world-first status or renaming standard algorithms. See [PACER_RELATED_WORK.md](./PACER_RELATED_WORK.md) for the full 15-reference comparison.

## 2. System Architecture & Formal Contracts

1. **Dual Exact Physical Verification:** Every 2D/3D task and mutation is independently solved by primary and independent geometric engines (`solve_action` + `verify_action`, or `solve_3d_cuboid_translation` + `verify_3d_cuboid_translation_cspace`, plus `MotionSpace 2.0` discrete `(x, y, z, yaw in {0, 90})` swept verification). Disagreement yields `UNRESOLVED` and blocks acceptance.
2. **Certified Observation Sufficiency (`evaluate_observation_sufficiency`):** Separates five explicit observation states (`CERTIFIED_WITHIN_DECLARED_WORLD_SET`, `SUPPORTED_BY_OBSERVATION_HEURISTICS`, `VISUALLY_AMBIGUOUS`, `INSUFFICIENT_EVIDENCE`, `COMPUTATIONALLY_UNRESOLVED`) so heuristic PNG visibility checks are never misrepresented as mathematical certificates or human answerability.
3. **Certified Intervention Families (`generate_certified_intervention_family`):** Pairs independently verified physical-flip interventions with geometry-preserving cosmetic interventions (`RECOLOR`) and computes strictly observable behavioral signatures (`OBSERVABLE_BEHAVIORAL_HYPOTHESES`) without inferring internal model cognition.
4. **Proof-Constrained Reduction (`run_proof_constrained_reduction`):** Extends `CounterForge` so every accepted reduction preserves question semantics, independent physical ground truth, visual answerability, causal mechanism interaction (`InteractionProof`), and failure repeatability, reporting minimality strictly as `LOCAL_MINIMALITY_RELATIVE_TO_EXPLORED_OPERATORS`.
5. **Enforced `BlindShield` Adapter Boundary:** `ModelAdapter.prepare_public_payload` projects task identifiers to opaque `pub-*` IDs and audits serialized outbound payloads across `OpenAIVisionAdapter`, `GeminiVisionAdapter`, and `LocalVisionAdapter` while permitting neutral physical prose (e.g., "blocked").
6. **Layered Physical Failure Certificate 2.0:** Exports and independently verifies 11 explicit evidence layers (`A`–`K`), distinguishing local SHA-256 artifact integrity (`J`) from independent physical proof (`A`/`B`), cross-artifact provenance (`E`), and external provider cryptographic origin (`K: false` when unauthenticated).

## 3. Evidence Classification (Strict Separation)

| Evidence Category | Current Verified Status (`v1.5.0-rc.13`) |
| --- | --- |
| **Implemented methodology & adversarial tests** | Complete: `pacer.py`, `mechanism_grammar.py`, `motionspace_v2.py`, `scientific_audit.py`, `host_acceptance.py`, all unit/integration/red-team tests passing. |
| **Offline algorithm validation** | Complete (`DETERMINISTIC_FIXTURE_ALGORITHM_VALIDATION`): matched-budget PACER ablation, same-mechanism-space multi-seed WorldForge replication, tamper/swap rejection. |
| **Host browser functional acceptance** | Verified on macOS host Chromium (`15/15` screenshots, `0` console errors, `P09`/`P10`/`P12` interactive 3D checks passed on `v1.5.0-rc.12`). |
| **Archived live model evidence** | Preserved untouched from `v1.0.0` (`gemini:gemini-3.5-flash-lite`, `N=24`, 18 valid, 6 HTTP 429, 33.33% overall / 44.44% valid) + CounterForge reduction `[5,0,20,7]->[4,0,16,6]`. |
| **Fresh live VLM PACER experiments** | **BLOCKED (External):** Requires freshly rotated API key or running host vision model (exposed historical key excluded; no mock substitution). |
| **Fresh human visual validation (`S09`)** | **DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING** (historical 20/20 `A` audit preserved as compromised; fresh balanced cohort `runs/human-audit/blind_review_fresh_v3.jsonl` ready). |

## 4. Reproduction Commands

```bash
# 1. Verify offline engineering acceptance scope (exits 0)
.venv/bin/python -m actuglyph accept --scope offline_engineering --strict

# 2. Verify full declared acceptance scope (exits 1 while live VLM / S09 remain external)
.venv/bin/python -m actuglyph accept --scope full_declared --strict --no-write

# 3. Run PACER 2.0 guided demo, ablation study, and standalone certificate verification
.venv/bin/python -m actuglyph pacer-demo --template battery_bay --seed 42 --budget 12

# 4. Run global scientific audits (lineage, cross-cohort contamination, canonical diversity, WorldForge replication)
.venv/bin/python -m actuglyph scientific-audit
```
