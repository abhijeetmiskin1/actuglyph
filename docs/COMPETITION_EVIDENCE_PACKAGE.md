# ActuGlyph — Innodata Frontier AI Hackathon 2026 Competition Evidence Package

## 1. Deadline & Protected Fallback

- **Submission deadline:** December 6, 2026, 11:59 PM IST (organizer email verified; login-gated portal submission remains owner-controlled `C06`).
- **Protected Frozen Fallback (`v1.0.0`):** `actuglyph-v1.0.0.zip` (`81d7987`, SHA-256 `622e0c726e2874a979029a34ac15ff6e229d0fa9355c5a6fc50df54deb58d45b`) and `actuglyph-v1.0.0-jury-pack.zip` (`009ac1e`, SHA-256 `c429f2579c8ca3eb0e3a2ccb87c135773839743ecb6a93f836190545e5e2311a`) remain untouched byte-for-byte.
- **Recommended Latest Candidate:** `v3.2.0` (see [`release/RELEASE_PROVENANCE.md`](release/RELEASE_PROVENANCE.md)). Historical PACER 2.1 evidence below was produced on the `v1.5.0-rc.*` line.

## 2. Core Differentiated Contribution (PACER 2.1)

**Proof-constrained adaptive discovery and reduction of mechanical VLM failures under coupled physical, observational, semantic, compositional, and behavioral invariants:**
- **Leakage-Controlled Compositional Benchmark (`compositional-physics-v3-clean`):** 100% zero `SceneDNA 2.0` overlap with `v1` and `v2`, expanding canonical label-invariant action & dependency diversity to `>= 12` distinct structures.
- **5-Strategy WorldForge Benchmark:** Matched-budget multi-seed comparison (`uniform_random`, `stratified_bracket`, `latin_hypercube_strided`, `coverage_guided_structure_first`, `novelty_weighted_adaptive`) with 95% confidence intervals.
- **BlindShield 7-Channel Enforcement:** Audited across URL, headers, JSON body, exceptions, logs, retries, and cached prompts, enforced inside `ModelAdapter.prepare_public_payload`.
- **11-Layer Physical Failure Certificate 2.1:** Independently re-verifies physical proof, strict schema completeness, cross-artifact provenance, and model-ID consistency even if SHA-256 digests are recomputed.

## 3. Reproducible 3-Minute Live Jury Demonstration

```bash
cd actuglyph
# 1. Verify offline engineering acceptance scope (exits 0)
.venv/bin/python -m actuglyph accept --scope offline_engineering --strict

# 2. Run PACER 2.1 validation suite (v3-clean benchmark, 5-strategy WorldForge, 7-channel BlindShield)
.venv/bin/python -m actuglyph pacer-v21-suite

# 3. Launch Research Studio Workstation (TwinLab -> Evidence -> PACER 2.0 Guided Demo)
.venv/bin/python -m actuglyph serve --host 127.0.0.1 --port 8765
```

## 4. Transparent Limitations & External Blockers

- **Live VLM evaluation (`S05`/`S06`/`D08`/`N07`/`N09`):** Requires a freshly rotated API key or running host vision model (archived `v1.0.0` Gemini 3.5 Flash-Lite pilot `N=24` preserved; no mock substitution).
- **Human visual validation (`S09`):** Explicitly `DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING` (fresh blind cohort ready; historical 20/20 `A` audit preserved as compromised).
- **Hardware & Docker (`N14` Docker leg):** Physical benchtop rig not attached (`NOT_EXECUTED_NO_PHYSICAL_RIG_ATTACHED`); Docker CLI unavailable in sandbox.
