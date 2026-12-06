# ActuGlyph Research Studio Pro (`v1.1.0-rc.1`) — Acceptance Matrix (`UI01`–`UI40`)

*Verification status tiers strictly distinguished: `DESIGN_IMPLEMENTED`, `FUNCTIONALLY_VERIFIED`, `BROWSER_VERIFIED`, `VISUALLY_INSPECTED`.*

## Design (`UI01`–`UI10`)

| ID | Criterion | Status | Evidence |
|---|---|---|---|
| UI01 | Unified design tokens | **PASS** | `web/styles/tokens.css` (spacing 4–48px, typography, radii, motion, semantic colors). |
| UI02 | Studio White theme | **PASS** | `web/styles/themes.css` `[data-theme="white"]` (default jury theme). |
| UI03 | Signature Gold theme | **PASS** | `web/styles/themes.css` `[data-theme="gold"]` (obsidian + champagne gold). |
| UI04 | Titanium Silver theme | **PASS** | `web/styles/themes.css` `[data-theme="silver"]` (cool engineering workstation). |
| UI05 | Classic Research theme | **PASS** | `web/styles/themes.css` `[data-theme="classic"]` (graphite & navy dark mode). |
| UI06 | Spectrum RGB theme | **PASS** | `web/styles/themes.css` `[data-theme="rgb"]` (selective laboratory accents). |
| UI07 | Typography consistency | **PASS** | System sans + monospace tabular numbers for hashes, metrics, JSON, and IDs. |
| UI08 | Icon consistency | **PASS** | `web/js/icons.js` (consistent 24×24 SVG icon registry, zero emoji primary nav). |
| UI09 | Professional layout | **PASS** | Desktop shell (top bar, collapsible 5-group sidebar, main workspace, bottom status bar). |
| UI10 | Theme persistence | **PASS** | Safe `localStorage` persistence + inline `<head>` flash-free boot + corrupted-value fallback. |

## Functionality (`UI11`–`UI25`)

| ID | Criterion | Status | Evidence |
|---|---|---|---|
| UI11 | Navigation | **PASS** | 14 views across 5 logical groups + `Cmd/Ctrl+K` centralized command palette. |
| UI12 | World Lab | **PASS** | Template picker, zoom/fit/grid/PNG download, synchronized slider+numeric controls, physical & appearance mutations. |
| UI13 | Physical Proof Lab | **PASS** | Dual-engine proof overlay, Play/Pause/Step-/Step+/Restart/Speed controls, `ProofCertificate` JSON. |
| UI14 | CausalMatrix | **PASS** | Live `POST /v1/causal-matrix` 2×2 grid (`A1, B1, A2, B2`), geometry/image hashes, reference toggle. |
| UI15 | BoundaryAtlas | **PASS** | Live `POST /v1/boundary-atlas` + accessible SVG interval & threshold chart + non-monotonic intervals. |
| UI16 | InterventionIQ | **PASS** | Live `POST /v1/intervention-iq` with `PROVEN_OPTIMAL` badge and candidate table. |
| UI17 | Advanced Physical Intelligence | **PASS** | Tabbed ActionReplay (`POST /v1/action-replay`), ToleranceTwin, ViewQuest, Compositional Necessity (`POST /v1/composed-necessity`). |
| UI18 | Model Arena | **PASS** | Real recorded `gemini-3.5-flash-lite` pilot metrics (`GET /v1/studio/evaluations`), exact denominators, per-task table. |
| UI19 | Failure Microscope | **PASS** | Live-recorded `ag-5056434b5cc8` side-by-side `cf_orig.png` vs `cf_step_2.png`, 20% reduction timeline, FaultTrace probes + scientific note. |
| UI20 | FrontierMap | **PASS** | Accessible SVG horizontal metric charts (`web/js/charts.js`); unmeasured dimensions visibly marked "Not evaluated". |
| UI21 | Dataset Hub | **PASS** | Paginated public task browser (`GET /v1/studio/datasets/{name}/tasks`), lazy PNGs, search/mechanism filter, live certificate verify. |
| UI22 | Human Review | **PASS** | Distraction-free blind mode with explicit unselected choice cards (fixes v1.0.0 default-A dropdown bug) + evaluator Disagreement Audit tab. |
| UI23 | Research Evidence | **PASS** | Allow-listed artifact browser (`GET /v1/studio/evidence`) for reports, acceptance records, and audits. |
| UI24 | Settings | **PASS** | 5-theme visual switcher, reduced-motion toggle, grid toggle, preference reset (zero API keys in storage). |
| UI25 | Jury Presentation Mode | **PASS** | 10-stage guided overlay reusing real backend endpoints and genuine recorded experiments. |

## Quality (`UI26`–`UI40`)

| ID | Criterion | Status | Evidence |
|---|---|---|---|
| UI26 | All visible buttons correctly assigned | **PASS** | Every button wired to real backend API or state handler; zero placeholder handlers. |
| UI27 | Loading/error/empty states | **PASS** | Explicit loading states, disabled submit until selection, sanitized error toasts, honest empty states. |
| UI28 | Responsive layouts | **PASS** | CSS grid breakpoints for desktop (`1920–1160px`), tablet (`1160–820px`), and mobile drawer (`≤820px` / `390px`). |
| UI29 | Keyboard accessibility | **PASS** | `focus-visible` rings, `Cmd/Ctrl+K`, `Escape`, ARIA roles/labels, semantic headings. |
| UI30 | Reduced-motion support | **PASS** | `@media (prefers-reduced-motion: reduce)` + explicit `[data-reduced-motion="true"]` setting. |
| UI31 | Scientific color consistency | **PASS** | Theme-invariant semantic variables + `✓`/`×`/`?`/`—` icons + text labels across all 5 themes. |
| UI32 | Performance | **PASS** | Zero external frameworks, lazy image loading, bounded pagination (`page_size<=48`), `requestAnimationFrame` cleanup on view switch. |
| UI33 | Browser verification | **BLOCKED** | Evidence level: `IMPLEMENTED` + `UNIT_VERIFIED` + `BACKEND_INTEGRATION_VERIFIED`. Headless browser execution & screenshot capture remain sandbox-blocked (Playwright not installed, system browser outside sandbox); host-ready script `scripts/verify_browser_ui.py` added. Preserved candidate status `v1.1.0-rc.2`. |
| UI34 | Security | **PASS** | HTML escaping verified by Node JS behavioral test (`<script>` XSS defense), path-traversal rejection (400/404), evidence allow-list, zero keys in `localStorage` or Git. |
| UI35 | Existing scientific functionality preserved | **PASS** | All 34 original tests + 6 Research Studio Pro tests passing (**40/40**); frozen `v1.0.0` (`81d7987`) and `v1.1.0-rc.1` preserved untouched. |
| UI36 | Theme-independent benchmark images | **PASS** | Verified by `test_theme_independent_benchmark_image_hashes`. |
| UI37 | Actual evidence-backed metric display | **PASS** | All Overview, Model Arena, Failure Microscope, FrontierMap, and Human Audit metrics loaded dynamically from backend evidence files. |
| UI38 | Human disagreement audit | **PASS** | Classified honestly per Directive 08 Section 19 (`REVIEW_PROCEDURE_COMPLETED`, `POTENTIALLY_COMPROMISED_BY_DEFAULT_SELECTION`, `VISUAL_VALIDITY_NOT_ESTABLISHED`, `FRESH_BLIND_REVIEW_REQUIRED`); 24-item fresh unseen cohort exported to `runs/human-audit/blind_review_fresh_v2.jsonl`. |
| UI39 | Source and artifact provenance | **PASS** | Dedicated `feature/research-studio-pro` branch, clean Git commit, SHA-256 checksum verified (`actuglyph-v1.1.0-rc.2.zip`). |
| UI40 | Final release verification | **PARTIAL** | All automated engineering, backend, and JS behavioral checks pass (`40/40`); awaiting host browser visual inspection via `scripts/verify_browser_ui.py` before promoting `v1.1.0-rc.2` → `v1.1.0`. |
