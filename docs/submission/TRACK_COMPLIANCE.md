# Track Compliance — Visual Task Factory

**Competition:** Innodata Frontier AI Hackathon 2026
**Registered track:** Visual Task Factory
**Project:** ActuGlyph

## Decision gate

The organizer publishes multiple tracks, including **Coding Task Factory** and **Visual Task
Factory**. Some coding-track guidance mentions selecting a compulsory repository (Click / Zod /
JsonCpp), Harbor v0.25.x, and automated coding-task generation.

**That guidance does not apply to this submission.** ActuGlyph is entered under **Visual Task
Factory**, whose deliverable is a reusable *visual* task factory with independent validators and
evidence — not an automated *coding*-task pipeline.

Evidence for this decision:

- The project specification (`docs/SPECIFICATION.md`) names the track as Visual Task Factory.
- The public event page (Hack2skill, checked 2026-12-02, recorded in
  `docs/organizer-requirements.md`) lists Visual Task Factory with the rubric below.
- No Click/Zod/JsonCpp/Harbor requirement appears anywhere in this workspace or its documented
  organizer sources.

ActuGlyph does **not** claim to satisfy the coding-track requirements, and no unrelated Harbor
pipeline has been bolted on to appear compliant.

## Indicative judging rubric (public listing)

| Weight | Dimension | How ActuGlyph addresses it |
|---|---|---|
| 25% | Implementation & repeatability | Working generator, dual solver, CLI/API/UI; `docs/evaluation/REPRODUCIBILITY.md` with seeds and exact commands. |
| 25% | Validity & validation evidence | Two independent solvers must agree; SHA-256 certificates; `python -m actuglyph verify`; `docs/evaluation/RELEASE_VALIDATION.md`. |
| 20% | Meaningful variation | 4 mechanical families, compositional grammar, per-cohort structural diversity; shortcut audit. |
| 15% | Originality & engineering judgment | Compute ground truth instead of labelling; physical-vs-appearance controls; documented ADRs. |
| 15% | Practical impact & communication | Judge-facing README, demo guide, historical evidence pack, honest limitations. |

## Unavailable private-portal items

Exact submission form fields, upload limits, organizer-provided model endpoints, and the precise
cutoff timestamp live behind the authenticated participant dashboard and were not available in this
workspace. See `docs/organizer-requirements.md` for the logged blocker. These are owner-side items,
not implementation gaps.

## Scope statement

ActuGlyph is a research prototype for physical action-feasibility reasoning. It is **not** a
certified robot-safety or equipment-maintenance product, and no such certification is claimed.