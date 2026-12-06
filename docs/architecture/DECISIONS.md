# ActuGlyph Architecture Decisions Log (v0.3.0)

- **ADR-001 (Pydantic v2 Immutable Contracts):** Frozen domain models with `extra="forbid"`, canonical SHA-256, physics-only `geometry_hash()`, and role-dependency `structural_signature()`.
- **ADR-002 (Strict Verifier Independence & Disagreement Artifacts):** `verifier/` is AST-enforced to never import `geometry/` or `shapely`; any solver disagreement rejects the candidate and emits a structured `DisagreementArtifact`.
- **ADR-003 (Reconciled Euclidean Clearance Semantics):** Both primary Shapely solver and independent exact-rational `Fraction` AABB verifier enforce exact Euclidean surface distance >= `clearance_mm`, avoiding L-infinity vs. Euclidean mismatches.
- **ADR-004 (BoundaryAtlas Monotonicity Discipline):** Use `O(log M)` binary search ONLY for domains with declared monotonicity proofs (`opening_width_mm`), and fall back to complete `O(M)` finite-domain enumeration for nonmonotonic domains (`blocker_x_mm`).
- **ADR-005 (InterventionIQ Optimality Soundness):** An unresolved (`UNKNOWN`) cheaper candidate prevents proving optimality (`BEST_KNOWN_UNPROVEN`), and equal-cost ties are explicitly preserved (`PROVEN_TIED_OPTIMAL`).
- **ADR-006 (Current Gemini API Models):** Updated default Gemini model from deprecated `gemini-2.5-flash` to `gemini-3.5-flash-lite` with live `discover_models()` support per official Gemini API docs (Dec 2026).
