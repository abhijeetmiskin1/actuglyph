# ActuGlyph — Behavioral, Action-Space & Causal Diversity Report (Workstream B)

## 1. Label-Inflation Discovery & Correction

Independent red-team auditing (`audit_canonical_structural_diversity`) revealed that raw prefixed action/dependency signatures in `runs/compositional-physics-v2` (80 raw action / 80 raw dependency strings) were inflated by generated `v{code}` and family-name prefixes — stripping all generated identifiers yielded **6 canonical action structures** and **6 canonical dependency graphs**.

## 2. Verified Cross-Cohort Comparison

| Cohort | Accepted Tasks | Composed Multi-Mechanism | Canonical Core Topologies | Canonical Action Structures | Canonical Dependency Graphs | Overlap with `v1` & `v2` |
| --- | --- | --- | --- | --- | --- | --- |
| `runs/fixed-320` (Frozen `v1.0.0`) | 320 | 0 | 5 | 4 | 2 | Frozen baseline |
| `runs/compositional-physics-v1` | 49 | 38 | 28 | 6 (canonical) | 6 (canonical) | 48 shared with `v2` |
| `runs/compositional-physics-v2` | 96 | 56 (`InteractionProof`) | 60 | 6 (canonical; 80 raw) | 6 (canonical; 80 raw) | 48 shared with `v1` |
| `runs/compositional-physics-v3-clean` (`rc.14`) | **80** | **80** | **80** | **32** (label-invariant) | **20** (label-invariant) | **0** (strictly disjoint) |

## 3. How `v3-clean` Eliminates Inflation & Overlap

`generate_multi_interlock_composed_world` varies genuine mechanical structure (`1–2` brackets, `1–3` fasteners, optional wrench sweep, optional cover interlock, optional auxiliary slide step, feasible vs. blocked outcome) and computes canonical signatures strictly from action-type multisets and `(brackets, fasteners, attachments, wrench, cover)` topology tuples — with zero generated prefix labels and explicit exclusion of every historical `SceneDNA 2.0` from `v1` and `v2`.
