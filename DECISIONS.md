# ActuGlyph Architecture Decisions Log

## ADR-001: Dedicated Repository Location
- **Date:** 2026-12-02
- **Decision:** Initialize ActuGlyph in `/Users/abhijeetmiskin/AppData/Hack2s/actuglyph` on branch `main`, preserving `../ActuGlyph.md` untouched.
- **Rationale:** Greenfield project; avoids polluting parent folder.

## ADR-002: Python 3.11+ with Immutable Pydantic v2 Contracts
- **Date:** 2026-12-02
- **Decision:** Use `/opt/homebrew/bin/python3.11` (3.11.18) with Pydantic v2 `frozen=True` models and canonical SHA-256 hashing.
- **Rationale:** Guarantees immutability across solver, verifier, renderer, and dataset export; satisfies Python 3.11+ requirement.

## ADR-003: Strict Independence Between `geometry/` and `verifier/`
- **Date:** 2026-12-02
- **Decision:** Prohibit any import from `actuglyph.geometry` inside `actuglyph.verifier`. Use `fractions.Fraction` exact arithmetic for AABB translation, SAT for convex polygons, and analytic clamped radial projection for capsule-vs-circle rotation.
- **Rationale:** Reduces shared-assumption defects and enables genuine disagreement detection.

## ADR-004: Deterministic Dual-Output Rendering (Pillow PNG + Clean SVG)
- **Date:** 2026-12-02
- **Decision:** Render orthographic public PNGs, private component-ID masks, and evaluator-only proof overlays directly from canonical `World` mm coordinates using Pillow and deterministic SVG serialization.
- **Rationale:** Zero external headless-browser or GPU dependency; deterministic pixel hashes; strict alignment between rendered geometry and physics.

## ADR-005: Configurable Organizer Adapter
- **Date:** 2026-12-02
- **Decision:** Implement an explicit organizer export adapter in `datasets/` since private Hack2skill participant portal schemas are not publicly accessible.
- **Rationale:** Keeps internal canonical schema clean while allowing one-step mapping once private requirements are retrieved.
