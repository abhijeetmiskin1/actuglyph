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
| UI33 | Browser verification | **BLOCKED** | Playwright/Chromium not installed and system browser outside sandbox; verified via `node --check` + FastAPI `TestClient` (reason for `v1.1.0-rc.1` candidate status rather than `v1.1.0`). |
| UI34 | Security | **PASS** | HTML escaping (`esc()`), path-traversal rejection (400/404), evidence allow-list, zero keys in `localStorage` or Git. |
| UI35 | Existing scientific functionality preserved | **PASS** | All 34 existing tests + 5 new Studio Pro tests passing (**39/39**); `v1.0.0` tag (`81d7987`) and archives preserved untouched. |
| UI36 | Theme-independent benchmark images | **PASS** | Verified by `test_theme_independent_benchmark_image_hashes`. |
| UI37 | Actual evidence-backed metric display | **PASS** | All Overview, Model Arena, Failure Microscope, FrontierMap, and Human Audit metrics loaded dynamically from backend evidence files. |
| UI38 | Human disagreement audit | **PASS** | `verification/human-disagreement-audit-v1.1.0.json` identified root cause (20/20 default option `A` from v1.0.0 dropdown); UI repaired while preserving original audit data untouched. |
| UI39 | Source and artifact provenance | **PASS** | Dedicated `feature/research-studio-pro` branch, clean Git commit, SHA-256 checksum verified. |
| UI40 | Final release verification | **PARTIAL** | All automated engineering & functional checks pass (`39/39`); awaiting live browser visual inspection & screenshots on host before promoting `v1.1.0-rc.1` → `v1.1.0`. |
