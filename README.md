# ActuGlyph v3.2.0 — Physical Intelligence & Zero-Trust VLA Safety Studio

**See. Reason. Act. Prove.**

*Innodata Frontier AI Hackathon 2026 — Visual Task Factory*

ActuGlyph is a **visual-physical benchmark factory**, **model failure microscope**, and **4-layer Zero-Trust Vision-Language-Action (VLA) safety studio**. Instead of static hand-labeled images, it procedurally generates unseen 2D and interactive 3D mechanical scenes, certifies ground truth with **two isolated mathematical solvers** (`Shapely float64` ∥ `fractions.Fraction`/SAT) bound to SHA-256 `ProofCertificates`, diagnoses real model failures with **CounterForge**, and guards embodied robots in **< 1 ms**.

![ActuGlyph Command Center](docs/screenshots/01-home-overview.png)

---

## 1. Problem & Solution

- **The Problem:** Frontier Vision-Language Models (VLMs) and VLA robot policies recognize objects (*"battery"*, *"wrench"*) but fail physical feasibility: they hallucinate millimeter clearances, miss friction-cone wedging and center-of-mass tipping, collide under inference latency, fail under sim-to-real depth drift, and obey malicious in-scene prompt-injection signs in open air.
- **Our Solution:** A shortcut-free, automatically generated visual-physical task corpus (**`789` certified tasks across `8` cohorts**, **`VNAS = 1.00`**, **`0` BlindShield leakage**) paired with a sub-millisecond hardware safety and counterfactual auto-recovery stack.

---

## 2. Main Features

- **Procedural 2D & 3D World Factory** (`World Lab 2D` & `TwinLab 3D`): 4 mechanical families (`battery_bay`, `motor_cradle`, `tool_station`, `service_assembly`), compositional mechanism grammar, quick margin presets, live proof overlay toggle, 1-click 2D-to-3D bridge, interactive 3D CAD orbit/pan/zoom, lateral clearance gap lasers, ISO 10218-2 CBF rings, and glTF/GLB + ROS 2/Isaac Sim URDF export.
- **Causal & Boundary Evaluation** (`CausalMatrix`, `BoundaryAtlas`, `InterventionIQ`, `PACER Studio`): 2×2 physical-vs-cosmetic factorial families, O(log M) phase-boundary discovery, minimum-cost physical intervention proofs, 9-layer PACER certificate verification, and 4-condition shortcut audits.
- **Failure Diagnosis** (`Failure Microscope` & `Beat the AI`): CounterForge counterexample minimization on genuine archived VLM failures (failing `3/3` task reduced `-20%` in components and vertices while preserving the failure).
- **4-Layer Dual-Engine VLA Safety & Auto-Recovery** (`Future Tech Lab (VLA)`):
  1. **ZeroTrustIntentShield** — defends physical prompt-injection signs and stealth hijacks (`30% → 100%`, `+70.0` pts) while preserving `5/5` benign labels, logging to a tamper-evident EU AI Act Art. 12 SHA-256 ledger.
  2. **ConformalShield** — distribution-free split conformal sim-to-real quantiles q₁₋α in exact `Fraction` (≥95% coverage, 0 drift crashes).
  3. **MechanoProof** — multi-physics CoM tipping + Whitney friction-cone wedging (`50% → 100%`, `+50.0` pts).
  4. **KinodynamicShield 2.0 & Unified Arbitrator** — ISO 10218-2:2025 3D CBF (`73.5%` safe motion, `0` crashes) plus counterfactual safe recovery (`25.0% → 83.3%` mission completion, `0` unsafe executions).
- **Agentic Integration:** `9` deterministic JSON-RPC 2.0 **MCP Physics Oracle** tools (`python -m actuglyph.mcp_server`) and RLHF/DPO JSONL export.

---

## 3. Screenshots

All screenshots captured from the real running application (Chromium, 1440×900).

| Command Center | Interactive 3D CAD Studio |
| :---: | :---: |
| ![Home & Overview](docs/screenshots/01-home-overview.png) | ![TwinLab 3D](docs/screenshots/02-twinlab-3d.png) |

| Physical Proof Lab | PACER Studio |
| :---: | :---: |
| ![Proof Lab](docs/screenshots/03-physical-proof-lab.png) | ![PACER Studio](docs/screenshots/04-pacer-studio.png) |

| Boundary Atlas | Intervention IQ |
| :---: | :---: |
| ![Boundary Atlas](docs/screenshots/06-boundary-atlas.png) | ![Intervention IQ](docs/screenshots/07-intervention-iq.png) |

| Future Tech Lab (VLA) | Beat the AI |
| :---: | :---: |
| ![Future Tech Lab](docs/screenshots/10-future-tech-lab.png) | ![Beat the AI](docs/screenshots/11-beat-the-ai.png) |

---

## 4. How It Works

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
  (2×2 Causal, VNAS=1.00, -20% reduction)  (ZeroTrust → Conformal → Mechano → CBF)
```

- **Generation Layer:** `WorldForge` procedurally samples mechanical families, margins, distractors and lighting, producing a blind RGB image plus an evaluator-only witness overlay and a parametric 3D scene.
- **Verification Layer:** Two independent engines solve every scene — `Shapely` in `float64` and an AST-isolated exact `Fraction`/SAT verifier. Agreement produces a SHA-256 `ProofCertificate`; `BlindShield` strips all ground-truth channels from the public payload.
- **Evaluation Layer:** PACER, CausalMatrix, BoundaryAtlas, InterventionIQ and ViewQuest probe model behaviour for physical reasoning, causal sensitivity, boundary consistency and viewpoint robustness.
- **Safety Layer:** `ZeroTrustIntentShield` → `ConformalShield` → `MechanoProof` → `KinodynamicShield 2.0` → Unified Arbitrator, with counterfactual recovery for physically recoverable failures.
- **Presentation Layer:** Vanilla ES6+ 3D CAD web studio (5 themes), FastAPI REST API, MCP JSON-RPC 2.0 server (9 tools), CLI, and HF/DPO/URDF exporters.

---

## 5. Technology Stack

- **Backend & Solvers:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Shapely, Python `fractions.Fraction` exact SAT verifier, Pillow, Matplotlib, SHA-256 provenance hashing.
- **Frontend & 3D CAD:** Vanilla ES6+ HTML5/CSS3 (no bundler), custom HTML5 Canvas 3D CAD engine (3-point lighting, gap lasers, CBF rings, glTF/GLB, URDF XML), SVG charts.
- **Protocols & Quality:** MCP JSON-RPC 2.0 (9 tools), `pytest`, Playwright Chromium (15 views, 0 console errors).

---

## 6. Quickstart

```bash
# 1. Create virtual environment and install
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e .

# 2. Check runtime health (offline-ready; no API keys required)
python -m actuglyph doctor

# 3. Launch the studio
uvicorn actuglyph.api.app:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** in your browser.

Or run with Docker:

```bash
docker build -t actuglyph .
docker run -p 8000:8000 actuglyph
```

---

## 7. Example CLI & MCP Usage

```bash
# Generate a 12-family (48-task) smoke cohort and independently verify all ProofCertificates
python -m actuglyph generate --seed 42 --families 12 --out runs/smoke
python -m actuglyph verify --dataset runs/smoke

# Verify bit-for-bit reproduction
python -m actuglyph reproduce --dataset runs/smoke

# BoundaryAtlas / InterventionIQ
python -m actuglyph boundary-atlas --seed 42 --out runs/boundary-atlas
python -m actuglyph intervention-iq --seed 42 --out runs/intervention-iq

# Strict acceptance
python -m actuglyph accept --scope host_browser --strict

# Start the 9-tool MCP Physics Oracle stdio server
python -m actuglyph.mcp_server
```

---

## 8. Testing & Evidence

- **Automated test suite:** full `pytest` run — see the verification block below for the exact result.
- **End-to-end pipeline (verified):** `generate` produced 48 tasks (0 rejected, 11 unique structural signatures); `verify` issued 48/48 `ProofCertificate`s with 0 errors; `reproduce` confirmed bit-for-bit reproduction across all 48 tasks.
- **Host browser & acceptance:** 15/15 Chromium screenshots captured, 0 console errors; 9/9 strict `host_browser` acceptance checks passed.
- **Archived pilot VLM evidence (N=24):** 33.3% overall · 44.4% valid-response · 8.3% physical mutation pair · 0% complete 2×2 family.
- **Sub-ms VLA safety benchmarks:** MechanoProof `50% → 100%` (20/20 exact); KinodynamicShield 2.0 `73.5%` safe motion (0 crashes, 24/24 exact, 0.137 ms/chunk); ZeroTrustIntentShield `30% → 100%` (5/5 benign labels preserved, 20/20 exact, 0.145 ms/eval).

---

## 9. Limitations & Scientific Boundaries

- **2D / 2.5D rigid-body scope:** planar rigid translation, planar rotation, z-layers and discrete fastener dependencies — not full 3D deformable or frictional dynamics.
- **Small live sample size:** live VLM evaluation covers a 24-task pilot; larger multi-model sweeps remain future work.
- **Offline-first evaluation:** live multimodal model evaluation is strictly opt-in (requires your own API keys). No live VLM results are fabricated.
- **Single human reviewer:** blind human review currently has 20 items from 1 reviewer (`inter_annotator_exact_agreement: null`).

---

## 10. Demo Video

- **Demo Video:** see `docs/demo/` for the recorded walkthrough (linked from the release page).

---

## 11. License & Contact

Built for the Innodata Frontier AI Hackathon 2026. See the repository for submission contact details.