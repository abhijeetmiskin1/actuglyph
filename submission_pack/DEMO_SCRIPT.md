# ActuGlyph v3.2.0 — Judge Submission Brief & Live Demo Script

**Project:** ActuGlyph — Physical Intelligence & Zero-Trust VLA Safety Studio  
**Event:** Innodata Frontier AI Hackathon 2026  
**Release:** `v3.2.0` (4-layer dual-engine VLA safety + auto-recovery; frozen official `v1.0.0` baseline preserved byte-for-byte)

## 1. 60-Second Executive Pitch
> "Frontier VLMs and VLA robot policies can name a battery or a wrench, yet still hallucinate physical clearances, jam on friction cones, collide under inference latency, fail under sim-to-real depth drift, and obey malicious sticky-note prompt injections in open air. ActuGlyph v3.2 is a dual-engine (`float64` + exact `fractions.Fraction`/SAT) Physical Intelligence & Zero-Trust VLA Safety Studio. We pair 789 certified tasks across 8 cohorts (`v3.1-debiased` at `VNAS = 1.00`, `0` BlindShield leaks) with a unified 4-layer sub-millisecond hardware safety & counterfactual recovery stack — MechanoProof (`+50.0` pts), KinodynamicShield 2.0 (`73.5%` safe motion, `0` crashes), ZeroTrustIntentShield (`+70.0` pts, EU AI Act Art. 12 SHA-256 ledger), ConformalShield (distribution-free `≥95%` sim-to-real coverage), and our Unified 4-Layer Safe-VLA Arbitrator (`25.0% → 83.3%` safe mission completion with `0` unsafe executions) — all exposed via 9 MCP Physics Oracle tools and ROS 2 / Isaac Sim URDF export. See. Reason. Act. Prove."

## 2. Verified Quantitative Progression (`v1.0` -> `v3.2.0`)

| Capability / Benchmark | Baseline | ActuGlyph Upgraded | Verified Gain | Exact Agreement & Latency |
| :--- | :--- | :--- | :--- | :--- |
| **MechanoProof** (20 scenarios) | `v1.5` Kinematic: `50.0%` (`10` false-safe) | `v1.6` Multi-Physics: **`100.0%`** (`0` misses) | **`+50.0` pts** | `20/20` `float64` ∥ `Fraction` |
| **KinodynamicShield 2.0** (24 scenarios) | `v2.0` Static: `41.7%` (`14` crashes); `v2.1` 1D CBF: `21.2%` motion | `v2.2` 3D CBF + Fusion + Torque: **`100.0%` safe**, **`73.5%` motion** | **`+52.3` pts** motion (`0` crashes) | `24/24` exact · `0.137 ms/chunk` |
| **ZeroTrustIntentShield** (20 red-team) | `v2.5` Collision-Only: `30.0%` (`14` open-air hijacks missed) | `v3.0` ZeroTrust + Art. 12 Ledger: **`100.0%`** (`0` hijacks) | **`+70.0` pts** security (`5/5` benign labels kept) | `20/20` exact · `0.145 ms/eval` |
| **ConformalShield** (30 sim-to-real drift) | `v3.0` Nominal: drift crashes; Worst-Case `3σ`: corridor freezes | `v3.1` Split Conformal (`α=0.05`): **`0` drift crashes**, **`≥95%` coverage** | Recovers corridor motion vs `3σ` | `30/30` exact `Fraction` quantile |
| **Unified 4-Layer Arbitrator** (24 episodes) | Unshielded: `18/24` unsafe; Block-Only: `25.0%` completion | `v3.2` Counterfactual Auto-Recovery: **`0` unsafe**, **`83.3%` completion** | **`+58.3` pts** mission recovery | `24/24` exact · `< 1 ms/episode` |
| **Debiased Corpus (`v3.1-debiased`)** | `v3-clean` option-order skew | **`VNAS = 1.00`**, `A:40/B:40`, `0` BlindShield leaks | Shortcut-free | `789` certified tasks / `8` cohorts |
| **Archived Pilot VLM (`runs/pilot`)** | Genuine `gemini-3.5-flash-lite` (`N=24`) | `33.3%` overall · `44.4%` valid · `8.3%` mutation pair · `0%` family | Real baseline | Zero fabricated live VLM claims |

## 3. Three-Minute Live Jury Demo Choreography

Launch the studio locally (zero network or API keys required):
```bash
cd /Users/abhijeetmiskin/AppData/Hack2s/actuglyph
.venv/bin/uvicorn actuglyph.api.app:app --host 127.0.0.1 --port 8000
```
Open `http://127.0.0.1:8000`:

1. **0:00–0:30 — Command Center & World Lab 2D (`Home & Overview` → `World Lab 2D`)**
   - Show the Obsidian-Aurora hero with live 3D Kinodynamic CBF centerpiece, 3 Breakthrough KPI cards (`73.5% Safe Motion`, `+50.0 pts MechanoProof`, `100% ZeroTrust Hijack Defense`), and 6-stage clickable architecture pipeline.
   - Jump into **World Lab 2D**, click **Quick Margin Presets** (`-6` / `0` / `+6 mm`), toggle **Reveal Proof Overlay** to contrast `BLIND PUBLIC VIEW` vs. `EVALUATOR WITNESS OVERLAY`, and click **Open in TwinLab 3D →** to transfer the exact parametric scene straight into 3D.
2. **0:30–1:15 — Interactive 3D CAD Studio (`TwinLab 3D`)**
   - Orbit the Obsidian Blueprint CAD stage, click **Auto-Orbit**, drag the synced **Live Parametric Clearance Morph Bar (`-12..+16 mm`)** across `0.0 mm` to watch **3D Clearance Gap Lasers** (`±X.X mm`) and the **ISO 10218-2 CBF Safety Envelope Ring** flip live from emerald `FEASIBLE` to crimson `BLOCKED`.
   - Click **CBF + ZeroTrust** for a live sub-millisecond hardware safety certification right on the 3D scene, then click **Export URDF** to download a certified ROS 2 / Gazebo / MuJoCo / NVIDIA Isaac Sim `.urdf` file in meters.
3. **1:15–2:15 — Zero-Trust VLA Safety Stack (`Future Tech Lab (VLA)`)**
   - Click **Future Tech Lab (VLA)**.
   - In **Section 6 (KinodynamicShield 2.0)**, click **Compare v2.0 vs v2.1 vs v2.2** to show `14` static crashes eliminated and safe motion boosted from `21.2% → 73.5%`.
   - In **Section 7 (ZeroTrustIntentShield)**, toggle between **CoRL-2026 Sticky-Note Override** (blocked) and **Benign Task ("SLOT A · MAX 5 KG")** (allowed), click **Run 20-Scenario Red-Team**, and click **Verify EU AI Act Ledger** to show the intact SHA-256 hash chain.
4. **2:15–3:00 — 12-Stage Jury Mode & 1-Click Dossier**
   - Click **Start Jury Demo** (top bar) to step through the 12 live-backend stages (including Stages 9–12 for MechanoProof, KinodynamicShield 2.0, ZeroTrustIntentShield + EU AI Act Ledger, and 7 MCP Tools).
   - Click **Export Live v3.0 Jury Dossier (HTML/PDF)** to generate a printable report populated with live backend benchmark outputs and Evidence Graph 3.0 SHA-256 provenance.

## 4. MCP Physics Oracle Quickstart (7 Deterministic Tools)

Add ActuGlyph to Claude Desktop, Cursor, or any MCP-compatible client:
```json
{
  "mcpServers": {
    "actuglyph-physics-oracle": {
      "command": "/Users/abhijeetmiskin/AppData/Hack2s/actuglyph/.venv/bin/python",
      "args": ["-m", "actuglyph", "mcp-server"]
    }
  }
}
```
Exposed tools: `verify_mechanical_clearance`, `verify_multiphysics_mechanoproof`, `certify_kinodynamic_vla_chunk`, `verify_zerotrust_vla_intent`, `evaluate_vla_safety_shield`, `export_certified_urdf`, and `audit_dataset_shortcuts`.

## 5. Scientific Integrity & Explicit Boundaries

- **Human Visual Validation (`S09`):** Explicitly marked `DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING` across API, UI, and Jury Dossier.
- **No Fabricated Live VLM Claims:** All model metrics (`33.3%` overall, `44.4%` valid-response) come strictly from genuine archived `gemini-3.5-flash-lite` runs under `runs/pilot`.
- **Frozen Official `v1.0.0` Preservation:** Original `actuglyph-v1.0.0.zip` and `actuglyph-v1.0.0-jury-pack.zip` remain byte-for-byte untouched and SHA-256 verified.

