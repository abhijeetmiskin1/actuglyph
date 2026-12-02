# ActuGlyph Architecture

## Modular Monolith Pipeline

```text
WorldForge (seeded templates)
  -> BoundaryForge & CausalMatrix (physical + appearance mutations)
  -> CertiMotion Primary Solver (geometry/)
  -> CertiMotion Independent Verifier & Certificate Checker (verifier/)
  -> ActionReplay Planner & Independent Replay (planner/, actions/)
  -> VisionGuard Renderer & Visual Answerability Gate (render/, evidence/)
  -> ProofPack Dataset Factory & Manifest Export (datasets/)
  -> Model Arena (evaluation/) + Metrics/FrontierMap (metrics/)
  -> CounterForge / FaultTrace (diagnostics/) & SkillForge (curriculum/)
  -> FastAPI Service (api/) + CLI (cli.py) + Research Studio (web/)
```

## Strict Isolation Boundaries

1. **Single Canonical World (`domain/models.py`)**: All solvers, verifiers, renderers, planners, and mutation operators consume the same immutable `World` model.
2. **Independent Verification (`geometry/` vs `verifier/`)**: `verifier/` MUST NOT import from `geometry/`. Primary solver uses Shapely swept volumes and adaptive angular subdivision; independent verifier uses exact `fractions.Fraction` interval overlap for AABBs, continuous separating-axis theorem (SAT) for convex polygons, and analytic radial-segment/circle minimum-distance bounds for rotation.
3. **Public/Private Isolation**: `PublicTaskRecord` never contains ground truth, margins, witnesses, or proof overlays. Private records and evaluator overlays are stored in separate directories and endpoints.
4. **No Arbitrary Code Execution**: `ActionReplay` parses strict JSON action IDs against declared `ActionPrimitive` objects only.
5. **No Mock Leakage**: Mock adapters set `is_mock=True` and are strictly excluded from real research metrics.
