# ActuGlyph v1.0.0 — Demonstration Scripts

## 1. 60-Second Elevator Pitch
> "Frontier AI models can name a battery or a wrench in a technical diagram, yet still fail to tell you whether the battery can physically slide out without hitting a wall. ActuGlyph is a certified Visual Task Factory that turns mechanical geometry into independently verified visual reasoning tasks. Every scene is checked by two isolated geometric engines—one continuous Shapely solver and one zero-dependency exact rational and SAT verifier—producing a cryptographic ProofCertificate. Instead of reporting one noisy accuracy score, ActuGlyph tests whether a model flips its answer when a physical constraint changes, holds steady when only colors change, and executes valid disassembly plans. On a live pilot of Gemini 3.5 Flash-Lite, overall accuracy was 33.3% with only 8.3% physical-mutation pair accuracy—and our CounterForge engine automatically reduced a 3/3 repeatable failure by 20% in components and vertices while FaultTrace isolated constraint-framing sensitivity. See. Reason. Act. Prove."

---

## 2. 2-Minute Submission Video Script
- **0:00–0:20 (Hook):** Show Research Studio (`http://127.0.0.1:8000`) with a fresh generated `battery_bay` scene. State the gap: object recognition does not equal physical action feasibility.
- **0:20–0:50 (Generate, Verify & Mutate):** Click **Generate & Independently Verify** (show green `CertiMotion: AGREED`, `VisionGuard: PASS`, `Certificate: VALID`). Click **Reveal Evaluator Proof** to show the motion witness overlay and SHA-256 certificate hash. Click **Flip Physical Constraint** to show the opening narrow and the certified reference flip; click **Mutate Appearance Only** to show `geometry_hash_preserved: true` and `answer_flipped: false`.
- **0:50–1:25 (Frontier Capabilities):** Click **BoundaryAtlas** (`80.0 mm` threshold in 5 queries), **InterventionIQ** (`PROVEN_OPTIMAL` candidate `C`, cost `3.0`), and **ViewQuest** (`initial_image_identical: true`, cutaway resolves ambiguity). Mention `runs/structural-generalization` (92 verified tasks, 24 core structures, 8 dependency graphs, 0 auxiliary inflation).
- **1:25–1:50 (Real Model Findings):** Show `runs/pilot/REPORT_gemini_3_5_flash_lite.md` (33.33% overall, 8.33% PMS, 0% complete-family) and `runs/pilot/diagnostics/ag-5056434b5cc8/cf_orig.png` vs `cf_step_2.png` (20% reduction from 5→4 components, 20→16 vertices) + FaultTrace exploratory probe outcomes.
- **1:50–2:00 (Close):** Run `.venv/bin/actuglyph verify --dataset runs/structural-generalization` (`92/92 passed`) and close on **ActuGlyph: See. Reason. Act. Prove.**

---

## 3. 4-Minute Live Technical Demonstration
1. **Fresh world (`0:00–0:35`):** Start `.venv/bin/actuglyph serve --host 127.0.0.1 --port 8000`. Ask a judge for any seed number (e.g., `4242`), select `battery_bay`, and generate an unseen scene.
2. **Verified feasibility (`0:35–1:05`):** Show public image + question (zero ground truth). Click **Reveal Evaluator Proof** to display primary vs independent decisions, motion witness overlay, and `certificate_hash`.
3. **Model response (`1:05–1:35`):** Show the recorded real `gemini-3.5-flash-lite` response log in `runs/pilot/evaluation_gemini.jsonl` (or run a fresh request only if a newly rotated key is active).
4. **Physical intervention (`1:35–2:05`):** Click **Flip Physical Constraint** → show `answer_flipped: true`, then **Mutate Appearance Only** → show `geometry_hash_preserved: true` and `answer_flipped: false`.
5. **Boundary & repair (`2:05–2:40`):** Run **BoundaryAtlas** (5-query `O(log M)` boundary + non-monotonic 3-interval certificate) and **InterventionIQ** (`PROVEN_OPTIMAL` cost `3.0`).
6. **Live failure + CounterForge (`2:40–3:20`):** Open `verification/live-failure-investigation-v1.0.0.json` and show `cf_orig.png` → `cf_step_2.png`: `3/3` repeatable failure on `ag-5056434b5cc8`, `20%` component and vertex reduction by removing `right_wall`, while removing `left_wall` eliminated the observed failure across three reported trials under the tested configuration.
7. **FaultTrace exploratory probes (`3:20–3:40`):** Walk through the 4 exploratory interventions (`matched_control` & `measurement_evidence` incorrect vs `object_identification` & `constraint_clarification` correct), clearly noting these are exploratory single-response observations.
8. **Exportable ProofPack (`3:40–4:00`):** Run `.venv/bin/python scripts/demo_workflow.py` or `.venv/bin/actuglyph verify --dataset runs/structural-generalization` to show deterministic SHA-256 manifests and 100% certificate verification.

---

## 4. Offline Demonstration Fallback (Zero Network Required)
If Wi-Fi or API quotas are unavailable during judging, run everything locally in 10 seconds with zero network calls:
```bash
cd /Users/abhijeetmiskin/AppData/Hack2s/actuglyph
.venv/bin/python scripts/demo_workflow.py
.venv/bin/actuglyph verify --dataset runs/structural-generalization
.venv/bin/actuglyph serve --host 127.0.0.1 --port 8000
```
Use the pre-recorded, verified live Gemini 3.5 Flash-Lite artifacts in `runs/pilot/REPORT_gemini_3_5_flash_lite.md` and `verification/live-failure-investigation-v1.0.0.json` to present actual model evidence without live API dependency.
