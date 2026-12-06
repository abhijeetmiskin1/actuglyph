# ActuGlyph — Project Charter

**Tagline:** See. Reason. Act. Prove.  
**Competition:** Innodata Frontier AI Hackathon 2026 — Visual Task Factory  
**Primary Specification:** [`docs/SPECIFICATION.md`](docs/SPECIFICATION.md) (in-repository copy)  
**Current release:** v3.2.0 — see [`docs/release/RELEASE_PROVENANCE.md`](docs/release/RELEASE_PROVENANCE.md)

> **Status note:** this charter describes the original design intent (v1.0 direction). Some named
> pillars below evolved into the v3.2 modules. For what is actually implemented today, read
> [`README.md`](README.md) and [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Core Mission

ActuGlyph is a reusable, scientifically defensible visual-to-action intelligence laboratory that
evaluates whether multimodal AI models understand physical action feasibility in constrained
mechanical assemblies. It answers five core questions:

1. Can a frontier AI model understand whether a physical action is possible?
2. Does it change its answer when the decisive physical constraint changes?
3. Does it preserve its answer when only irrelevant appearance changes?
4. Can its proposed action actually be executed?
5. Can we automatically discover, reproduce, and investigate its weaknesses?

## Core Architectural Pillars

- **WorldForge**: Seeded procedural mechanical assembly generator (battery bay, tool station, motor cradle, serviceable assembly).
- **BoundaryForge & CausalMatrix**: Signed-margin boundary sampling and verified 2×2 physical/appearance factorial mutation families.
- **CertiMotion**: Primary geometry solver (Shapely swept volumes and adaptive angular subdivision) paired with an independently implemented verifier (exact rational interval arithmetic, separating-axis checks, analytic capsule-circle clearance) and a compact proof-certificate checker.
- **VisionGuard (EvidenceLock)**: Deterministic orthographic SVG/PNG rendering, private component-ID masks, perceptual margin checks, and public/private leakage isolation.
- **ActionReplay**: Finite-state BFS/Dijkstra planner and independent executable action-sequence replay.
- **Model Arena**: Provider-neutral vision evaluation harness with strict budgeting, caching, and truthful offline/mock isolation.
- **CounterForge, FaultTrace & SkillForge**: Reproducible delta-debugging counterexample reduction, controlled behavioral diagnostics, and failure-targeted curriculum generation.
- **Research Studio**: Interactive engineering UI backed by FastAPI.