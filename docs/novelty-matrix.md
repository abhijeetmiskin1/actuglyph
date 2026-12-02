# Novelty & Capability Matrix

| Capability | [OmniCAD (2026)](https://arxiv.org/abs/2608.22637) | [DominoBench (2026)](https://arxiv.org/html/2611.20385v2) | [ASAP (MIT CSAIL)](https://asap.csail.mit.edu/) | ActuGlyph (Proposed System) |
|---|---|---|---|---|
| Domain | 3D CAD assembly reconstruction | Still-image chain reactions | Robotic assembly planning | Constrained mechanical serviceability |
| Continuous action feasibility (translation / rotation) | No (pose/mate focus) | Passive dynamics simulation | Assembly path planning | Certified primary solver + independent verifier |
| Proof-carrying certificates | No | Simulator trajectories | Physics stability checks | Compact independently checked certificates |
| 2×2 Physical × Appearance factorial families | Color-by-component views | Minimal physical pairs | No | Verified flip + appearance-invariant 2×2 families |
| Executable typed action plan replay | Viewpoint tool calls | No | Hardware/sim execution | Finite-state ActionReplay with first-failing-step localization |
| Automated verified counterexample reduction | No | No | No | CounterForge delta-debugging with re-verification |
| Controlled behavioral diagnostics | No | 4-rung hint ladder | No | FaultTrace matched-control evidence probes |
| Failure-targeted closed-loop task generation | No | No | No | SkillForge curriculum with held-out confirmation |

*Note: Novelty is treated as an empirical engineering hypothesis supported by literature comparison and implementation evidence, not a patentability or absolute priority claim.*
