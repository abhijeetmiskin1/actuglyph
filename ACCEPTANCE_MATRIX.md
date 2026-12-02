# ActuGlyph v0.3.0 Acceptance Matrix

Granular status taxonomy: `IMPLEMENTED`, `UNIT_VERIFIED`, `INTEGRATION_VERIFIED`, `HOST_VERIFIED`, `REAL_EXPERIMENT_VERIFIED`, `BLOCKED`, `FAILED`.

| Gate | Description | Status | Evidence / Blocker |
|---|---|---|---|
| V3-G1 | Source integrity & authoritative provenance | `HOST_VERIFIED` | Authoritative macOS repo `/Users/abhijeetmiskin/AppData/Hack2s/actuglyph` committed cleanly on `main`; v0.3.0 archive checksummed |
| V3-G2 | Mathematical correctness (adversarial geometry & planning) | `HOST_VERIFIED` | `tests/geometry/test_geometry_audit.py` + `tests/integration/test_v3_system.py` pass on macOS; `verification/geometry-audit.json` |
| V3-G3 | Certificate integrity & fault rejection | `HOST_VERIFIED` | 8 corruption vectors + AST zero-import isolation verified in `tests/adversarial/test_verifier_certificates.py` |
| V3-G4 | Visual validity & invalid-candidate rejection | `HOST_VERIFIED` (automated) / `BLOCKED` (human review) | 5 adversarial visual invalid modes rejected; 48-item blind review sheet exported to `runs/human-audit/blind_review.jsonl`; awaiting human reviewers |
| V3-G5 | BoundaryAtlas (certified physical boundary + sweep) | `HOST_VERIFIED` | `runs/boundary-atlas/boundary_atlas.json` (5 queries on M=81 via `O(log M)` binary search; nonmonotonic blocker enumeration verified) |
| V3-G6 | InterventionIQ (finite-domain minimum-cost proof) | `HOST_VERIFIED` | `runs/intervention-iq/intervention_iq_s42.json` (`PROVEN_OPTIMAL` + tie & cheaper-`UNKNOWN` tests passing) |
| V3-G7 | Real authorized multimodal model evaluation | `BLOCKED` | No `GEMINI_API_KEY` or `OPENAI_API_KEY` configured in host environment; adapters updated to Gemini 3.5/3.8 & tested |
| V3-G8 | Research evidence from real model runs | `BLOCKED` | Dependent on V3-G7 credentials; mock results strictly excluded from research claims |
| V3-G9 | Measured performance baseline | `HOST_VERIFIED` | `verification/performance-baseline.json` (46.53 tasks/s gen, 592.7 tasks/s verify, 2.91 MB peak RAM on macOS arm64) |
| V3-G10 | Product integration (FastAPI + Research Studio + CLI) | `HOST_VERIFIED` | Live `TestClient` + CLI smoke tests pass across scenes, mutations, proofs, BoundaryAtlas, InterventionIQ, ViewQuest |
| V3-G11 | Reproducibility & manifest verification | `HOST_VERIFIED` | `runs/smoke` (48 tasks, 48 certs, 7 structural signatures) verified and reproduced bit-for-bit in `runs/reproduction` |
| V3-G12 | Clean installation & container verification | `HOST_VERIFIED` (venv) / `BLOCKED` (Docker daemon) | Host Python 3.11.18 `.venv` verified; Docker binary installed but daemon not running (`unix:///var/run/docker.sock` absent) |
