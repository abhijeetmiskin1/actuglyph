# ActuGlyph v1.0.0-rc.1 Final Completion Contract Matrix

Granular status taxonomy: `IMPLEMENTED`, `UNIT_VERIFIED`, `INTEGRATION_VERIFIED`, `HOST_VERIFIED`, `BROWSER_VERIFIED`, `REAL_EXPERIMENT_VERIFIED`, `BLOCKED`, `FAILED`.

| Gate | Requirement | Status | Evidence / Blocker |
|---|---|---|---|
| F01 | Source integrity & provenance | `HOST_VERIFIED` | Clean Git commit on `main`, v0.3.0 preserved, v1.0.0-rc.1 archive checksummed |
| F02 | Physical correctness (geometry & verifier) | `HOST_VERIFIED` | 14 audited edge cases + AST zero-import isolation in `tests/geometry/test_geometry_audit.py` |
| F03 | Certificate integrity & fault rejection | `HOST_VERIFIED` | 8 corruption vectors + plan replay + option-answer binding in `tests/adversarial/test_verifier_certificates.py` |
| F04 | Seeded generation | `HOST_VERIFIED` | Fresh seeds 42, 100, 2026 generate verified tasks with 0 rejections |
| F05 | Meaningful structural variation | `HOST_VERIFIED` | 30 unique structural signatures across 320-task fixed corpus + composed wrench+dependency+extract |
| F06 | Visual validity & invalid rejection | `HOST_VERIFIED` | 5 adversarial visual invalid modes rejected; VisionGuard passes on all 320 + 48 + 24 tasks |
| F07 | Dataset integrity & reproducibility | `HOST_VERIFIED` | `runs/smoke` bit-for-bit reproduced; `runs/fixed-320` (320/320 certs) & `runs/pilot` (24/24 certs) verified |
| F08 | Planning correctness & ActionReplay | `HOST_VERIFIED` | Parent-pointer BFS/Dijkstra + Kahn topo sort + strict JSON replay verified |
| F09 | BoundaryAtlas | `HOST_VERIFIED` | `O(log M)` 5 queries on M=81 + `O(M)` nonmonotonic `FEASIBLE->BLOCKED->FEASIBLE` + `O(M)` analyzer |
| F10 | InterventionIQ | `HOST_VERIFIED` | `PROVEN_OPTIMAL`, `PROVEN_TIED_OPTIMAL`, and cheaper-`UNKNOWN` -> `BEST_KNOWN_UNPROVEN` verified |
| F11 | ViewQuest + Observation-to-Action | `HOST_VERIFIED` | Pixel-identical initial PNG (`6becc4a8...`) + 4 epistemic action trace statuses verified |
| F12 | Application & Research Studio | `HOST_VERIFIED` (HTTP/JS) / `BLOCKED` (headless browser) | Live `uvicorn`/`httpx` end-to-end check + `node --check` JS syntax PASS; Playwright/Chrome unavailable in sandbox |
| F13 | Clean installation | `HOST_VERIFIED` (venv) / `BLOCKED` (Docker daemon) | Host Python 3.11.18 `.venv` verified; Docker daemon not running on host |
| F14 | Security & secret hygiene | `HOST_VERIFIED` | Path traversal guards, no code execution, public/private isolation, 0 leaked secrets |
| F15 | Release packaging | `HOST_VERIFIED` | `actuglyph-v1.0.0-rc.1.zip` built from clean commit with SHA-256 checksum |
| F16 | Real model evaluation | `BLOCKED` | No authorized vision API credentials in host environment; locked `runs/pilot` & `runs/fixed-320` ready |
| F17 | Human review | `BLOCKED` | Blind review UI & `runs/human-audit/blind_review.jsonl` (48 items) ready; awaiting human reviewers |
| F18 | Private organizer schema | `BLOCKED` | Private portal requires login; flat `organizer_adapter.py` ready |
| F19 | Real failure diagnostics | `BLOCKED` | CounterForge/FaultTrace/SkillForge verified on isolated mock; awaiting real model failures (F16) |
| F20 | Final live demonstration | `BLOCKED` (live model) / `HOST_VERIFIED` (offline lab) | Live studio works offline; live model inference requires F16 credentials |
| ADV-1 | ToleranceTwin (exact interval math) | `HOST_VERIFIED` | `ALWAYS_FEASIBLE`, `ALWAYS_BLOCKED`, `TOLERANCE_DEPENDENT` certified in `runs/tolerance-twin` |
| ADV-2 | Mechanism Composition | `HOST_VERIFIED` | Composed rotation + dependency + extraction verified in `tests/integration/test_v1_rc1.py` |
