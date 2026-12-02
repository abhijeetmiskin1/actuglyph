# ActuGlyph v0.3.0 — Certified Physical Intelligence Lab

**See. Reason. Act. Prove.**  
*Innodata Frontier AI Hackathon 2026 — Visual Task Factory*

ActuGlyph turns parameterized mechanical worlds into independently verified visual reasoning experiments, measures how multimodal AI decisions respond to physical decision boundaries (**BoundaryAtlas**) and minimum-cost physical modifications (**InterventionIQ**), and investigates observed model failures via verified counterexample reduction (**CounterForge**) and controlled behavioral probes (**FaultTrace**).

## Quickstart (macOS / Linux, Python 3.11+)

```bash
# 1. Inspect runtime & configured providers
.venv/bin/python -m actuglyph doctor

# 2. Generate a verified 12-family (48-task) smoke dataset across 3 mechanisms
.venv/bin/python -m actuglyph generate --seed 42 --families 12 --out runs/smoke

# 3. Independently verify checksums, zero public leakage, and all 48 ProofCertificates
.venv/bin/python -m actuglyph verify --dataset runs/smoke

# 4. Verify exact bit-for-bit reproduction from manifest
.venv/bin/python -m actuglyph reproduce --manifest runs/smoke/manifest.json --out runs/reproduction

# 5. Run BoundaryAtlas (O(log M) monotonic + O(M) nonmonotonic physical decision boundaries)
.venv/bin/python -m actuglyph boundary-atlas --seed 42 --out runs/boundary-atlas

# 6. Run InterventionIQ (independently verified finite-domain minimum-cost intervention)
.venv/bin/python -m actuglyph intervention-iq --seed 42 --out runs/intervention-iq

# 7. Run ViewQuest (certified pixel-identical active observation case)
.venv/bin/python -m actuglyph viewquest --seed 701 --out runs/viewquest

# 8. Export blind human-review sheet (zero ground-truth answers) & organizer JSONL
.venv/bin/python -m actuglyph export-human-audit --dataset runs/smoke --out runs/human-audit/blind_review.jsonl
.venv/bin/python -m actuglyph export-organizer --dataset runs/smoke --out runs/smoke/organizer_public.jsonl

# 9. Evaluate an authorized multimodal model (requires GEMINI_API_KEY or OPENAI_API_KEY)
.venv/bin/python -m actuglyph evaluate --dataset runs/smoke --adapter gemini:gemini-3.5-flash-lite --budget-requests 48

# 10. Launch ActuGlyph Research Studio (FastAPI + interactive UI)
.venv/bin/python -m actuglyph serve --host 127.0.0.1 --port 8000
```
