# ActuGlyph — A Certified Visual Task Factory for Physical Action Feasibility

**See. Reason. Act. Prove.**

*Innodata Frontier AI Hackathon 2026 — Visual Task Factory*

ActuGlyph procedurally generates constrained mechanical scenes, turns each into a visual "can this part move?" question, and **certifies the answer with two independent mathematical solvers** rather than human labels. It then tests whether a vision-language model actually reasons about the geometry — or just pattern-matches.

![ActuGlyph Command Center](docs/screenshots/01-home-overview.png)

---

## The problem

Vision-language models can name the objects in an engineering drawing (*"battery"*, *"wrench"*) yet still confidently get physical feasibility wrong: they hallucinate a millimeter of clearance that isn't there, miss a friction wedge, or flip an answer when only the paint colour changes. Static image benchmarks cannot measure this, because their ground truth is itself human-labelled and rarely tied to a computable physical quantity.

## The idea

**Ground truth should be computed, not annotated.** ActuGlyph builds worlds where the correct answer is a geometric theorem — then proves it twice, with two algorithms that share no geometry code.

## What is implemented

- **Procedural world generator** — four mechanical families (`battery_bay`, `motor_cradle`, `tool_station`, `service_assembly`) rendered to blind images plus parametric 3D scenes.
- **Dual-engine verification** — a Shapely `float64` swept-volume solver and a *separate* independent verifier: exact rational (`fractions.Fraction`) arithmetic and separating-axis checks for translation, and an independent analytic float-geometry construction for rotation. The two packages (`geometry/` vs `verifier/`) share the `domain` data model but **no geometry code**; agreement yields a SHA-256 `ProofCertificate`.
- **Shortcut-resistant cohorts** — a cross-cohort audit rejects datasets where a text-only model could win by guessing (e.g. all answers "A").
- **Evaluation probes** — physical-vs-appearance mutation pairs, boundary sweeps (`BoundaryAtlas`), minimum-cost interventions (`InterventionIQ`), viewpoint robustness (`ViewQuest`).
- **Failure analysis** — `CounterForge` auto-reduces a repeatable model failure to a smaller counterexample.
- **Interactive studio** — FastAPI + a vanilla-JS 3D CAD UI, a CLI, and a 9-tool MCP server.

## Why it is technically meaningful

| Ordinary benchmark | ActuGlyph |
|---|---|
| Human-labelled answer | Two independent solvers must agree |
| One accuracy number | Physical-mutation sensitivity + appearance-invariance controls |
| Shortcuts invisible | Every cohort audited for text-only leakage |
| Hard to regenerate | Deterministic seeds → reproducible manifests |

## How it works

```text
Seed ──▶ World Generator ──▶ Blind image + hidden witness + 3D scene
                                  │
              ┌───────────────────┴───────────────────┐
              ▼                                        ▼
   Primary solver (Shapely float64)      Independent verifier (exact rational + analytic)
              └───────────────────┬───────────────────┘
                                  ▼
                 AGREE ──▶ SHA-256 ProofCertificate ──▶ public task
                 DISAGREE ──▶ candidate rejected + DisagreementArtifact
```

The public payload carries only the image, question and options. Answers, witnesses and certificates stay in a separate evaluator-only record, enforced by a regression test.

## Screenshots

All captured from the running application.

| Command Center | Interactive 3D CAD |
| :---: | :---: |
| ![Home](docs/screenshots/01-home-overview.png) | ![TwinLab 3D](docs/screenshots/02-twinlab-3d.png) |

| Physical Proof Lab | Boundary Atlas |
| :---: | :---: |
| ![Proof Lab](docs/screenshots/03-physical-proof-lab.png) | ![Boundary Atlas](docs/screenshots/06-boundary-atlas.png) |

| Intervention IQ | Failure Microscope |
| :---: | :---: |
| ![Intervention IQ](docs/screenshots/07-intervention-iq.png) | ![Future Tech Lab](docs/screenshots/10-future-tech-lab.png) |

## Technology stack

- **Backend & geometry:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Shapely, exact `fractions.Fraction` / SAT verifier, Pillow.
- **Frontend:** vanilla ES6+ HTML5/CSS3 and a canvas 3D CAD engine (no bundler).
- **Protocols:** REST (FastAPI), MCP JSON-RPC 2.0 (9 tools).
- **Tests:** `pytest` (+ Hypothesis).

## Quickstart

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"

# Health check — offline, no API keys needed
python -m actuglyph doctor

# Launch the studio
python -m actuglyph serve --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**.

Docker (optional):

```bash
docker build -t actuglyph .
docker run -p 8000:8000 actuglyph
```

## Generate and verify a cohort

```bash
# 12 families -> 48 tasks, deterministic seed
python -m actuglyph generate --seed 42 --families 12 --out runs/smoke

# Independent verification: checksums, public/private isolation, all certificates
python -m actuglyph verify --dataset runs/smoke
# -> {"checked_certificates": 48, "checked_tasks": 48, "errors": [], "passed": true}

# Bit-for-bit reproduction from the manifest
python -m actuglyph reproduce --manifest runs/smoke/manifest.json --out /tmp/repro-smoke
```

## Test evidence

The repository ships an automated test suite covering geometry, verifier independence, certificate validation, mutation operators, dataset export, public/private isolation, the API and the CLI. Run it directly:

```bash
python -m pytest -q
```

The exact count and result for this commit are recorded in [`docs/evaluation/RELEASE_VALIDATION.md`](docs/evaluation/RELEASE_VALIDATION.md).

## Research evidence

- **344 tasks reproduce bit-for-bit** with the current generator (`fixed-320` + `pilot`). The larger **789-task total across 8 cohorts** is historical evidence recorded in the committed [`verification/v1.5.0-final-summary.json`](verification/v1.5.0-final-summary.json); the exact per-cohort reproduction and verification status is documented honestly in [`docs/evaluation/REPRODUCIBILITY.md`](docs/evaluation/REPRODUCIBILITY.md) (305 legacy tasks carry an older manifest schema that the current verifier cannot load).
- **Shortcut audit** ([`verification/shortcut-audit-v1.5.0-rc.16.json`](verification/shortcut-audit-v1.5.0-rc.16.json)) classified most cohorts `STRONG_VISUAL_NECESSITY` and flagged one historical cohort as `SHORTCUT_RISK`; the finding and its debiased replacement are disclosed in the reproducibility guide.
- **Archived pilot model results** live under [`submission_pack/evidence/`](submission_pack/evidence/) as historical evidence, clearly separated from the current build.

## Limitations

- **Scope:** planar / 2.5D rigid-body feasibility — not full 3D deformable or frictional dynamics.
- **Cohorts are not committed:** `runs/` is gitignored; datasets are regenerated from seeds or verified from manifests.
- **Live model evaluation is opt-in** and needs your own credentials; no model results are fabricated.
- **Not a safety certification.** This is a research prototype; it is not certified for real-world robot safety or equipment maintenance.

Full list: [`docs/limitations.md`](docs/limitations.md).

## Reproducibility

See [`docs/evaluation/REPRODUCIBILITY.md`](docs/evaluation/REPRODUCIBILITY.md) for exact seeds, commands, expected outputs, and the honest per-cohort reproduction status.

## Demo

A recording walkthrough guide is at [`docs/demo/recording-guide.md`](docs/demo/recording-guide.md). A hosted video URL will be added here once recorded — it is not claimed until it exists.

## License

MIT — see [`LICENSE`](LICENSE). Security and data-handling notes: [`SECURITY.md`](SECURITY.md). Full documentation index: [`docs/README.md`](docs/README.md).