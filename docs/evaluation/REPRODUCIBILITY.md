# Reproducibility Guide

This guide lets a reviewer regenerate and verify ActuGlyph evidence from deterministic seeds.
Every number below was measured on 2026-12-06 with the current `3.2.0` tree unless marked
otherwise. Where a claim cannot be reproduced from the published source, it is stated plainly.

## 1. Environment

- **Python:** 3.11+ (validated on 3.11.18)
- **OS:** macOS (validated); Linux is supported; no GPU required for generation/verification.
- **Dependencies:** install from the project metadata (see §2). No network is needed for
  generation or verification; only live model evaluation needs API keys.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

## 2. Generate a verified cohort

```bash
# Health check (offline; no API keys required)
python -m actuglyph doctor

# 12 families -> 48 tasks, seed 42
python -m actuglyph generate --seed 42 --families 12 --out runs/smoke

# Independent verification: checksums, public/private isolation, all certificates
python -m actuglyph verify --dataset runs/smoke
```

Expected `verify` output for a fresh, current-version smoke cohort:

```json
{ "checked_certificates": 48, "checked_tasks": 48, "errors": [], "passed": true }
```

## 3. Deterministic reproduction

The CLI reproduces a cohort **from its manifest** and compares task IDs and public checksums
bit-for-bit:

```bash
python -m actuglyph reproduce --manifest runs/smoke/manifest.json --out /tmp/repro-smoke
```

> Note: the command is `reproduce --manifest <path> --out <dir>` (not `--dataset`).

### Current reproducibility status of the 8 cohorts (789 tasks)

The eight cohorts whose accepted-task counts sum to **789** are listed below. Only cohorts whose
manifests record a seed *and* whose generator version matches current code reproduce exactly.

| Cohort | Tasks | Seed | Generator | `verify` today | `reproduce` bit-for-bit |
|---|---|---|---|---|---|
| fixed-320 | 320 | 100 | 1.0.0-rc.1 | PASS | **YES (320/320)** |
| structural-generalization | 92 | 3001 | 1.0.0-rc.3 | PASS | no (task_ids differ) |
| pilot | 24 | 2026 | 1.0.0-rc.1 | PASS | **YES (24/24)** |
| smoke | 48 | 42 | 0.3.0 | PASS | no (older generator) |
| compositional-physics-v1 | 49 | none | none | manifest schema rejected | no |
| compositional-physics-v2 | 96 | none | none | manifest schema rejected | no |
| compositional-physics-v3-clean | 80 | none | none | manifest schema rejected | no |
| compositional-physics-v3.1-debiased | 80 | none | none | manifest schema rejected | no |
| **Total** | **789** | | | | |

Interpretation:

- **789** is the exact sum of accepted tasks across these eight cohorts (verified, not asserted).
- **344 tasks** (`fixed-320` + `pilot`) reproduce bit-for-bit with the current generator.
- **305 tasks** (the four `compositional-physics-*` cohorts) are historical evidence generated
  before the manifest schema was finalized. They have no recorded seed/generator in their
  manifest and the current verifier cannot load them; they are retained as historical evidence,
  not as currently reproducible data.
- The remaining 140 tasks (`smoke`, `structural-generalization`) verify today (certificates,
  checksums, isolation) but regenerate a different task-ID set because they were produced by an
  earlier generator version.

### The cohorts are not committed

`runs/*` is gitignored. The cohort datasets live only in a local `runs/` directory. This is
intentional: the repository ships the generator + manifests instead of hundreds of MB of images.
To obtain the cohorts, either regenerate them (seeds above) or use the local `runs/` directory if
present. A compact public sample is committed under `submission_pack/samples/public/`.

## 4. Shortcut audit

The cross-cohort anti-shortcut analysis lives at
`verification/shortcut-audit-v1.5.0-rc.16.json`. Its central finding is disclosed, not hidden:

- `compositional-physics-v3-clean` was flagged **`SHORTCUT_RISK`** — all 80 tasks had answer `A`
  (VNAS = 0.20, `no_vision_majority_baseline` = 1.0). This cohort is compromised for evaluation.
- The debiased replacement is `compositional-physics-v3.1-debiased` (80 tasks). It still lacks a
  recorded seed and is not independently reproducible today.
- `fixed-320`, `structural-generalization`, `compositional-physics-v1`, and
  `compositional-physics-v2` are classified `STRONG_VISUAL_NECESSITY` (VNAS 0.87–0.98).

Do not use `compositional-physics-v3-clean` as an evaluation benchmark.

## 5. Public sample

`submission_pack/samples/public/tasks_sample.jsonl` holds 4 public tasks with **no** answers,
witnesses, or certificates. Images sit flat next to the JSONL and `image_relpath` matches the
on-disk filename. A regression test (`tests/adversarial/test_public_sample_leakage.py`) fails if
ground-truth fields ever reappear in a public sample.

## 6. Known limitations of reproduction

- Legacy `compositional-physics-*` manifests are not loadable by the current verifier; do not
  present them as live evidence of the 3.2.0 build.
- Bit-for-bit reproduction is only guaranteed for manifests generated by the current generator
  version. A generator change intentionally alters task IDs.
- No live model numbers are reproduced here; the archived pilot evaluation is historical evidence
  under `submission_pack/evidence/`.