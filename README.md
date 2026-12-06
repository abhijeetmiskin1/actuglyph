# ActuGlyph v3.2.0 — Physical Intelligence & Zero-Trust VLA Safety Studio

**See. Reason. Act. Prove.**  
*Innodata AI Hackathon 2026 — Track 2: Visual Problem & Model Evaluation*

ActuGlyph is an automated visual-physical benchmark factory, model failure microscope, and 4-layer Zero-Trust Vision-Language-Action (VLA) safety studio. Instead of static hand-labeled images, it procedurally generates unseen 2D and interactive 3D mechanical scenes, certifies ground truth with two isolated mathematical solvers (`Shapely float64` ∥ `fractions.Fraction`/SAT) bound to SHA-256 `ProofCertificates`, diagnoses real VLM failures with **CounterForge**, and guards embodied robots in `< 1 ms`.

---

## 1. Problem & Solution

- **The Problem:** Frontier Vision-Language Models (VLMs) and VLA robot policies can recognize objects (*"battery"*, *"wrench"*), yet fail physical feasibility: they hallucinate millimeter clearances, miss friction-cone wedging and CoM tipping, collide under inference latency, fail under sim-to-real depth drift, and obey malicious in-scene prompt-injection signs in open air.
- **Our Solution:** ActuGlyph pairs an automated, shortcut-free visual-physical task factory (`789` certified tasks across `8` cohorts, `VNAS = 1.00`, `0` BlindShield leaks) with a 4-layer sub-millisecond hardware safety & counterfactual auto-recovery stack.

---

## 2. Main Features Implemented

- **Procedural 2D & 3D World Factory (`World Lab 2D` & `TwinLab 3D`):** 4 mechanical families (`battery_bay`, `motor_cradle`, `tool_station`, `service_assembly`), compositional mechanism grammar, quick margin presets, live proof overlay toggle, 1-click 2D-to-3D bridge, interactive 3D CAD orbit/pan/zoom, lateral clearance gap lasers, ISO 10218-2 CBF rings, and glTF/GLB + ROS 2/Isaac Sim URDF export.
- **Causal & Boundary Evaluation (`CausalMatrix`, `BoundaryAtlas`, `InterventionIQ`, `PACER Studio`):** 2×2 physical-vs-cosmetic factorial families, $O(\log M)$ phase-boundary discovery, minimum-cost physical intervention proofs, 9-layer PACER certificate verification, and 4-condition shortcut audits.
- **Failure Diagnosis (`Failure Microscope` & `Beat the AI`):** CounterForge counterexample minimization on genuine archived `gemini-3.5-flash-lite` failures (`-20%` components & vertices while preserving `3/3` failure).
- **4-Layer Dual-Engine VLA Safety & Auto-Recovery (`Future Tech Lab (VLA)`):**
  1. **ZeroTrustIntentShield:** Defends CoRL-2026 physical prompt-injection signs & stealth hijacks (`30% → 100%`, `+70.0` pts) while preserving `5/5` benign labels and logging to a tamper-evident EU AI Act Art. 12 SHA-256 ledger.
  2. **ConformalShield (`v3.1`):** Distribution-free split conformal sim-to-real quantiles $q_{1-\alpha}$ in exact `Fraction` (`≥95%` coverage, `0` drift crashes).
  3. **MechanoProof:** Multi-physics CoM tipping + Whitney friction-cone wedging (`50% → 100%`, `+50.0` pts).
  4. **KinodynamicShield 2.0 & Unified Arbitrator (`v3.2`):** ISO 10218-2:2025 3D CBF (`73.5%` safe motion, `0` crashes) + counterfactual safe recovery (`25.0% → 83.3%` mission completion, `0` unsafe executions).
- **Agentic Integration:** `9` deterministic JSON-RPC 2.0 **MCP Physics Oracle** tools (`python -m actuglyph.mcp_server`) and RLHF/DPO JSONL export.

---

## 3. Real Application Screenshots

| Command Center (`Home & Overview`) | Interactive 3D CAD (`TwinLab 3D`) |
| :---: | :---: |
| ![Overview Studio White](verification/screenshots/01-overview-white.png) | ![TwinLab Interactive 3D](verification/screenshots/15-twinlab-interactive-3d.png) |

| Parametric 2D (`World Lab 2D`) | Genuine VLM Failure (`Failure Microscope`) |
| :---: | :---: |
| ![World Lab 2D Gold](verification/screenshots/02-world-lab-gold.png) | ![Failure Microscope RGB](verification/screenshots/05-failure-microscope-rgb.png) |

---

## 4. How It Works & Architecture

```
Parametric Spec & Seed ──▶ 2D/3D Scene Generator (Blind PNG + 3D CAD + URDF)
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
  Engine 1: Shapely (float64)             Engine 2: AST-Isolated Fraction / SAT
        └───────────────────────┬───────────────────────┘
                                ▼
              SHA-256 ProofCertificate + BlindShield (8-Channel Strip)
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
  VLM / PACER / CounterForge               4-Layer Safe-VLA Arbitrator (< 1 ms)
  (2x2 Causal, VNAS=1.00, -20% reduction)  (ZeroTrust -> Conformal -> Mechano -> CBF)
```

- **Presentation & Protocol Layer:** Vanilla ES6+ 3D CAD Web Studio (`5` themes), FastAPI REST API, MCP JSON-RPC 2.0 Server (`9` tools), CLI, and HF/DPO/URDF exporters.
- **Safety & Audit Layer:** `ZeroTrustIntentShield`, `ConformalShield`, `MechanoProof`, `KinodynamicShield 2.0`, Unified Arbitrator, PACER 9-layer verifier, BlindShield 8-channel auditor, and Evidence Graph 3.0.
- **Dual-Engine Core:** Parallel `float64` + exact `fractions.Fraction`/SAT with a content-addressed `geometry_hash` proof cache (`~10.8×` speedup, `17,500+` warm tasks/sec).

---

## 5. Technology Stack

- **Backend & Solvers:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Shapely, Python `fractions.Fraction` exact SAT verifier, Pillow, Matplotlib, SHA-256 provenance hashing.
- **Frontend & 3D CAD:** Vanilla ES6+ HTML5/CSS3 (zero heavy bundler), custom HTML5 Canvas 3D CAD engine (3-point lighting, gap lasers, CBF rings, glTF/GLB, URDF XML), SVG charts.
- **Protocols & Quality:** MCP JSON-RPC 2.0 (`9` tools), `pytest`, Playwright Chromium (`15` views, `0` console errors).

---

## 6. Installation & Run Instructions

```bash
# 1. Create virtual environment and install ActuGlyph
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .

# 2. Check runtime health (offline-ready; zero API keys required)
python -m actuglyph doctor

# 3. Launch ActuGlyph Research Studio
uvicorn actuglyph.api.app:app --host 127.0.0.1 --port 8000
```
Open `http://127.0.0.1:8000` in your browser.

---

## 7. Example CLI & MCP Usage

```bash
# Generate a 12-family (48-task) smoke cohort and independently verify all ProofCertificates
python -m actuglyph generate --seed 42 --families 12 --out runs/smoke
python -m actuglyph verify --dataset runs/smoke

# Run strict acceptance & BoundaryAtlas / InterventionIQ
python -m actuglyph boundary-atlas --seed 42 --out runs/boundary-atlas
python -m actuglyph intervention-iq --seed 42 --out runs/intervention-iq
python -m actuglyph accept --scope host_browser --strict

# Start the 9-tool MCP Physics Oracle stdio server
python -m actuglyph.mcp_server
```

---

## 8. Actual Testing & Benchmark Evidence

- **Automated Test Suite (`pytest`):** `150/150` PASS verified at `v3.0.2` (`de4de4e`) and `151/151` PASS at `v3.1.0` (`ee42ec0`); `v3.2.0` adds `test_v32_unified_4layer_safe_vla_arbitrator_and_benchmark` (pending final re-run after fixing `all_dual_engines_agreed` key).
- **Host Browser & Acceptance (`v3.1.0` `ee42ec0`):** `15/15` Chromium screenshots PASS (`0` console errors, `8/8` interactive 3D/SVG/PACER checks `true`) and `9/9` strict `host_browser` acceptance PASS.
- **Genuine Archived Pilot VLM (`runs/pilot`, `gemini-3.5-flash-lite`, `N=24`):** `33.3%` overall · `44.4%` valid-response · `8.3%` physical mutation pair · `0%` complete 2×2 family · CounterForge reduced `3/3` failing task `ag-5056434b5cc8` by `20%` in components and vertices.
- **Sub-ms VLA Safety Benchmarks:** MechanoProof `50% → 100%` (`20/20` exact); KinodynamicShield 2.0 `73.5%` safe motion (`0` crashes, `24/24` exact, `0.137 ms/chunk`); ZeroTrustIntentShield `30% → 100%` (`5/5` benign labels preserved, `20/20` exact, `0.145 ms/eval`).

---

## 9. Limitations & Explicit Scientific Boundaries

- **Human Visual Validation (`S09`):** Explicitly marked `DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING` (historical `20`-item audit showed pre-selected form default bias, which is now repaired in UI with a fresh blind cohort ready).
- **Offline-First VLM Evaluation:** Live multimodal model evaluation is strictly opt-in (requires user API keys); no live VLM claims are fabricated.

---

## 10. Demo Video

- **Demo Video Link:** `<ADD_UNLISTED_YOUTUBE_OR_PUBLIC_DRIVE_URL_AFTER_RECORDING>`

