# ActuGlyph v1.0.0-rc.2 Acceptance Matrix

| Gate / Criterion | Status | Evidence & Notes |
|---|---|---|
| Core geometry, independent exact verifier & AST isolation | **PASS** | 31/31 `pytest` tests passing (`1.90s`), zero Shapely imports in `verifier/`. |
| Adversarial rejection-path & security test suite | **PASS** | `tests/adversarial/test_rejection_and_security.py` covers solver disagreement, `UNKNOWN`, VisionGuard sub-threshold rejection, tampered certificates, invalid actions, path traversal, duplicate review HTTP 409, malformed responses, and tier isolation. |
| Smoke (48) & Fixed-320 (320) datasets & bit-for-bit reproduction | **PASS** | `runs/smoke` (48/48 certs), `runs/fixed-320` (320/320 certs), exact reproduction verified. |
| Honest structural diversity audit (`runs/fixed-320`) | **PASS** | `actuglyph diversity-audit`: 5 core physical structures, 30 full signatures (25 from non-interfering auxiliary parts), 2 dependency graphs, 4 action spaces, 160 parameter geometries, 160 appearance-only variations. |
| 8-Capability Advanced Physical Intelligence Suite (`runs/advanced-suite`) | **PASS** | `actuglyph advanced-suite` (`suite_sha256: e164857a...`): 10/10 Physical Intelligence Fingerprint dimensions benchmark-verified; strict separation between `determinate_suite` (including 4 composed wrench+fastener+bracket+extract tasks) and `uncertainty_suite` (ToleranceTwin + ViewQuest/Obs-to-Action). |
| Physical Intelligence Fingerprint (FrontierMap upgrade) | **PASS** | `runs/advanced-suite/physical_intelligence_fingerprint.json` covers all 10 dimensions; model scores remain `AWAITING_REAL_MODEL_EVALUATION` (zero fabrication). |
| Clean isolated source-snapshot installation | **PASS** | `verification/clean-isolated-install-v1.0.0-rc.2.json`: imported strictly from clean snapshot, verified `doctor`, `generate`, `verify`, `reproduce`, and `advanced-suite`. |
| Performance & OS memory re-measurement | **PASS** | `verification/performance-v1.0.0-rc.2.json`: Python `tracemalloc` peak 7.62 MB, OS process RSS (`ru_maxrss`) 88.45 MB, 48-task gen 35.43 tasks/s, verify 429.07 tasks/s, `/health` 16.33 ms, `/v1/scenes` 24.20 ms. |
| Blind human review backend & reviewer guide | **PASS** | `reviewer_id`, duplicate HTTP 409 prevention, `GET /v1/review/agreement`, and `docs/human-reviewer-guide.md` implemented and tested. |
| Single-command acceptance resume | **PASS** | `scripts/resume_acceptance.py` automatically rechecks credentials, Docker daemon, and human reviews. |
| Real multimodal model evaluation (`OFFICIAL_FRONTIER_EVALUATION` / `LOCAL_VISION_EVALUATION`) | **BLOCKED** | 0 provider API keys in environment/local env file and no local vision server (`ollama` / LM Studio) installed or running. |
| Completed blind human review (>=20 items) | **BLOCKED** | 48 blind items exported (`runs/human-audit/blind_review.jsonl`); 0 human submissions recorded yet (cannot fabricate human labels). |
| Host Docker image build (`docker build -t actuglyph:1.0.0-rc.2 .`) | **BLOCKED** | Docker CLI installed at `/opt/homebrew/bin/docker`, but Docker Desktop daemon is not running (`unix:///var/run/docker.sock` absent). |
| Live Chromium / Playwright DOM walkthrough | **PARTIAL** | FastAPI `TestClient` API routes and `web/index.html` JS syntax (`node --check`) verified; Playwright/Chromium not installed and `/Applications/Google Chrome.app` outside sandbox permissions. |
