# Demo Recording Guide

This guide describes how to record an honest walkthrough of the current build. **No recording is
committed yet.** Do not link a video URL anywhere until it has been recorded and uploaded.

## Pre-flight

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m actuglyph doctor          # confirm dependencies and offline readiness
python -m actuglyph serve --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and record at 1440×900. Do not show machine-specific paths, tokens,
or unrelated browser tabs.

## Shot list (≈2–3 minutes)

1. **The gap (10s).** One sentence: object recognition is not physical feasibility.
2. **Generate a scene (20s).** Use *Generate & Independently Verify* on a `battery_bay`. Show the
   green dual-engine *AGREED*, certificate *VALID*.
3. **Show the proof (15s).** Reveal the evaluator witness overlay and the SHA-256 certificate hash.
4. **Physical counterfactual (20s).** Narrow the opening. The certified answer should flip and the
   new certificate should reflect it.
5. **Appearance-only control (15s).** Change colour only. Confirm `geometry_hash_preserved: true`
   and `answer_flipped: false`.
6. **Verification command (20s).** Run `python -m actuglyph verify --dataset runs/smoke` in a
   terminal and show `"passed": true`.
7. **Close (10s).** Project name + public GitHub URL.

## Rules

- Show only output the running build actually produced. Never stage pre-recorded results as live.
- No performance numbers that were not measured in the session.
- Use neutral, technical language — no vendor or model brand names in narration.
- If a step fails on camera, keep it: an honest failure is stronger than a staged success.
