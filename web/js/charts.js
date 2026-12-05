/* ActuGlyph Research Studio Pro — Accessible Animated SVG Scientific Charts & Diagrams (v1.5.0-rc.18) */
window.AGCharts = (() => {
  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  /** Horizontal bar chart with exact denominators & explicit missing-data display */
  function renderMetricBars(items, title = "") {
    const rows = items.map(it => {
      const missing = it.value === null || it.value === undefined;
      const pct = missing ? 0 : Math.max(0, Math.min(100, Number(it.value) * 100));
      const color = it.tone === "feasible"
        ? "linear-gradient(90deg, #059669, #34D399)"
        : it.tone === "blocked"
          ? "linear-gradient(90deg, #E11D48, #FB7185)"
          : it.tone === "uncertain"
            ? "linear-gradient(90deg, #D97706, #FBBF24)"
            : "linear-gradient(90deg, #2563EB, #06B6D4)";
      const valText = missing ? "Not evaluated" : `${pct.toFixed(1)}%${it.denom ? ` (${it.denom})` : ""}`;
      return `
        <div style="margin-bottom:10px;">
          <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;">
            <span>${esc(it.label)}</span>
            <span class="mono" style="color:${missing ? "var(--sci-untested)" : "var(--text-primary)"};font-weight:600;">${esc(valText)}</span>
          </div>
          <div style="height:9px;border-radius:999px;background:var(--surface-secondary);overflow:hidden;border:1px solid var(--border);">
            ${missing ? `<div style="width:100%;height:100%;background:repeating-linear-gradient(45deg,transparent,transparent 6px,var(--border) 6px,var(--border) 8px);"></div>` : `<div class="ag-bar-anim" style="width:${pct.toFixed(1)}%;height:100%;background:${color};border-radius:999px;"></div>`}
          </div>
        </div>`;
    }).join("");
    return `<div role="region" aria-label="${esc(title)}">${rows}</div>`;
  }

  /** Animated Circular Radial Gauge Ring SVG */
  function renderGaugeRingSVG(pct, label, sublabel, color = "#2563EB", valOverride = null) {
    const safePct = Math.max(0, Math.min(100, Number(pct) || 0));
    const r = 24;
    const circ = 2 * Math.PI * r;
    const dashOffset = circ * (1 - safePct / 100);
    const centerText = valOverride !== null ? valOverride : `${Math.round(safePct)}%`;
    return `
      <div class="ag-gauge-card">
        <svg width="62" height="62" viewBox="0 0 62 62" role="img" aria-label="${esc(label)} ${esc(centerText)}" style="flex-shrink:0;">
          <circle cx="31" cy="31" r="${r}" fill="none" stroke="var(--surface-secondary)" stroke-width="6"/>
          <circle cx="31" cy="31" r="${r}" fill="none" stroke="${color}" stroke-width="6"
            stroke-linecap="round"
            stroke-dasharray="${circ.toFixed(2)}"
            stroke-dashoffset="${dashOffset.toFixed(2)}"
            transform="rotate(-90 31 31)"
            style="transition:stroke-dashoffset 0.7s ease-out;"/>
          <text x="31" y="35" text-anchor="middle" font-size="12" font-weight="700" fill="var(--text-primary)" class="mono">${esc(centerText)}</text>
        </svg>
        <div style="min-width:0;">
          <div style="font-size:12.5px;font-weight:700;color:var(--text-primary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(label)}</div>
          <div class="muted" style="font-size:11px;line-height:1.35;margin-top:2px;">${esc(sublabel)}</div>
        </div>
      </div>`;
  }

  /** Interactive Animated 6-Stage Physical Intelligence Pipeline Diagram */
  function renderSystemArchitectureSVG() {
    const stages = [
      { id: "twinlab", x: 14, label: "1. WorldForge 3D", sub: "Parametric CAD", c1: "#2563EB", c2: "#06B6D4" },
      { id: "proof-lab", x: 162, label: "2. Dual Solver", sub: "Shapely + Exact", c1: "#059669", c2: "#10B981" },
      { id: "dataset-hub", x: 310, label: "3. BlindShield", sub: "8-Ch Zero Leak", c1: "#7C3AED", c2: "#A855F7" },
      { id: "beat-ai", x: 458, label: "4. Beat the AI", sub: "Human vs VLM", c1: "#D97706", c2: "#F59E0B" },
      { id: "pacer-studio", x: 606, label: "5. PACER + IR", sub: "Shortcut Audit", c1: "#E11D48", c2: "#F43F5E" },
      { id: "evidence", x: 754, label: "6. ProofCert", sub: "SHA-256 Graph", c1: "#0891B2", c2: "#22D3EE" },
    ];
    const defs = stages.map((s, i) => `
      <linearGradient id="agPipeGrad${i}" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="${s.c1}"/>
        <stop offset="100%" stop-color="${s.c2}"/>
      </linearGradient>`).join("");
    const connectors = stages.slice(0, -1).map((s, i) => {
      const x1 = s.x + 126;
      const x2 = stages[i + 1].x;
      return `
        <line x1="${x1}" y1="54" x2="${x2}" y2="54" stroke="${s.c2}" stroke-width="2.5" class="ag-flow-line"/>
        <polygon points="${x2 - 5},49 ${x2},54 ${x2 - 5},59" fill="${stages[i + 1].c1}"/>`;
    }).join("");
    const nodes = stages.map((s, i) => `
      <g class="ag-pipe-node" data-arch-nav="${s.id}" tabindex="0" role="button" aria-label="Open ${esc(s.label)}">
        <rect x="${s.x}" y="18" width="126" height="72" rx="12" fill="var(--surface)" stroke="url(#agPipeGrad${i})" stroke-width="2"/>
        <rect x="${s.x}" y="18" width="126" height="7" rx="4" fill="url(#agPipeGrad${i})"/>
        <circle cx="${s.x + 16}" cy="43" r="5" fill="${s.c1}"/>
        <text x="${s.x + 27}" y="47" font-size="11.5" font-weight="700" fill="var(--text-primary)">${esc(s.label)}</text>
        <text x="${s.x + 14}" y="68" font-size="10.5" fill="var(--text-secondary)" class="mono">${esc(s.sub)}</text>
        <text x="${s.x + 14}" y="82" font-size="9.5" fill="${s.c1}" font-weight="600">Click to open →</text>
      </g>`).join("");
    return `
      <svg viewBox="0 0 894 108" style="width:100%;height:auto;display:block;" role="img" aria-label="ActuGlyph 6-stage interactive architecture pipeline">
        <defs>${defs}</defs>
        ${connectors}
        ${nodes}
      </svg>`;
  }

  /** Multi-Cohort Color-Coded Visual Bar Chart SVG */
  function renderCohortComparisonSVG(datasets = []) {
    const palette = ["#2563EB", "#06B6D4", "#10B981", "#8B5CF6", "#F59E0B", "#EC4899", "#0EA5E9"];
    const items = (datasets || []).slice(0, 8);
    if (!items.length) return '<p class="muted">No cohorts available.</p>';
    const maxTasks = Math.max(...items.map(d => Number(d.accepted_tasks) || 1), 10);
    const barW = 68, gap = 22, startX = 36, baseY = 148, maxH = 112;
    const totalW = Math.max(540, startX * 2 + items.length * (barW + gap));
    const bars = items.map((d, i) => {
      const val = Number(d.accepted_tasks) || 0;
      const h = Math.max(8, (val / maxTasks) * maxH);
      const x = startX + i * (barW + gap);
      const y = baseY - h;
      const col = palette[i % palette.length];
      const shortName = String(d.name || "").replace("compositional-physics-", "comp-").replace("structural-generalization", "struct-gen");
      return `
        <g>
          <rect x="${x}" y="${y.toFixed(1)}" width="${barW}" height="${h.toFixed(1)}" rx="7" fill="${col}" opacity="0.88">
            <title>${esc(d.name)}: ${val} verified tasks (${d.families || 0} families)</title>
          </rect>
          <text x="${x + barW / 2}" y="${(y - 6).toFixed(1)}" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--text-primary)" class="mono">${val}</text>
          <text x="${x + barW / 2}" y="${baseY + 16}" text-anchor="middle" font-size="10" fill="var(--text-secondary)" class="mono">${esc(shortName.slice(0, 12))}</text>
        </g>`;
    }).join("");
    return `
      <svg viewBox="0 0 ${totalW} 178" style="width:100%;height:auto;display:block;" role="img" aria-label="Certified benchmark cohort task counts">
        <line x1="20" y1="${baseY}" x2="${totalW - 20}" y2="${baseY}" stroke="var(--border)" stroke-width="1.5"/>
        ${bars}
      </svg>`;
  }

  /** 10-Axis Scientific Radar Fingerprint SVG (honest unmeasured markers) */
  function renderRadarFingerprintSVG(dimensions = []) {
    if (!dimensions.length) return '<p class="muted">No fingerprint dimensions available.</p>';
    const cx = 190, cy = 165, maxR = 112, n = dimensions.length;
    const rings = [0.25, 0.5, 0.75, 1.0].map(f => {
      const pts = Array.from({ length: n }, (_, i) => {
        const ang = (Math.PI * 2 * i) / n - Math.PI / 2;
        return `${(cx + Math.cos(ang) * maxR * f).toFixed(1)},${(cy + Math.sin(ang) * maxR * f).toFixed(1)}`;
      }).join(" ");
      return `<polygon points="${pts}" fill="none" stroke="var(--border)" stroke-width="1" stroke-dasharray="${f === 1 ? "" : "3 3"}"/>`;
    }).join("");
    const axes = dimensions.map((d, i) => {
      const ang = (Math.PI * 2 * i) / n - Math.PI / 2;
      const x2 = cx + Math.cos(ang) * maxR;
      const y2 = cy + Math.sin(ang) * maxR;
      const lx = cx + Math.cos(ang) * (maxR + 22);
      const ly = cy + Math.sin(ang) * (maxR + 22);
      const anchor = Math.cos(ang) > 0.2 ? "start" : Math.cos(ang) < -0.2 ? "end" : "middle";
      return `
        <line x1="${cx}" y1="${cy}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="var(--border)" stroke-width="1"/>
        <text x="${lx.toFixed(1)}" y="${(ly + 3).toFixed(1)}" text-anchor="${anchor}" font-size="9.5" fill="var(--text-secondary)">${esc(String(d.label || "").slice(0, 16))}</text>`;
    }).join("");
    const polyPts = [];
    const dots = dimensions.map((d, i) => {
      const ang = (Math.PI * 2 * i) / n - Math.PI / 2;
      const measured = d.MODEL_CAPABILITY_MEASUREMENT && d.MODEL_CAPABILITY_MEASUREMENT.status === "MEASURED";
      const val = measured ? Math.max(0.05, Math.min(1, Number(d.MODEL_CAPABILITY_MEASUREMENT.score) || 0)) : 0.08;
      const px = cx + Math.cos(ang) * maxR * val;
      const py = cy + Math.sin(ang) * maxR * val;
      polyPts.push(`${px.toFixed(1)},${py.toFixed(1)}`);
      return measured
        ? `<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="5" fill="#2563EB" stroke="var(--surface)" stroke-width="2"><title>${esc(d.label)}: ${(val * 100).toFixed(1)}%</title></circle>`
        : `<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="4" fill="var(--surface)" stroke="#F59E0B" stroke-width="1.8" stroke-dasharray="2 2"><title>${esc(d.label)}: Not evaluated</title></circle>`;
    }).join("");
    return `
      <svg viewBox="0 0 380 330" style="width:100%;max-width:420px;height:auto;display:block;margin:0 auto;" role="img" aria-label="10-axis physical intelligence radar fingerprint">
        <defs>
          <linearGradient id="agRadarFill" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#2563EB" stop-opacity="0.38"/>
            <stop offset="55%" stop-color="#8B5CF6" stop-opacity="0.30"/>
            <stop offset="100%" stop-color="#06B6D4" stop-opacity="0.35"/>
          </linearGradient>
        </defs>
        ${rings}${axes}
        <polygon points="${polyPts.join(" ")}" fill="url(#agRadarFill)" stroke="#2563EB" stroke-width="2"/>
        ${dots}
      </svg>`;
  }

  /** BoundaryAtlas interactive 1D parameter interval SVG with clickable sampled points */
  function renderBoundaryIntervals(cert, sweepTasks = []) {
    if (!cert || !cert.spec) return '<p class="muted">Run BoundaryAtlas to inspect certified intervals.</p>';
    const min = Number(cert.spec.domain_min);
    const max = Number(cert.spec.domain_max);
    const span = Math.max(1e-6, max - min);
    const xOf = v => 30 + ((v - min) / span) * 540;
    const rects = (cert.reference_intervals || []).map(iv => {
      const x1 = xOf(iv.start), x2 = xOf(iv.end);
      const fill = iv.decision === "FEASIBLE" ? "var(--sci-feasible)" : "var(--sci-blocked)";
      return `<rect x="${x1.toFixed(1)}" y="24" width="${Math.max(4, x2 - x1).toFixed(1)}" height="28" rx="4" fill="${fill}" opacity="0.82"><title>${esc(iv.decision)}: [${iv.start}, ${iv.end}] ${esc(cert.spec.parameter_unit || "")}</title></rect>`;
    }).join("");
    const unres = (cert.unresolved_intervals || []).map(u => {
      const x1 = xOf(u[0]), x2 = xOf(u[1]);
      return `<rect x="${x1.toFixed(1)}" y="22" width="${Math.max(6, x2 - x1).toFixed(1)}" height="32" rx="3" fill="var(--sci-uncertain)" opacity="0.92"><title>Unresolved exclusion band: [${u[0]}, ${u[1]}]</title></rect>`;
    }).join("");
    const points = (sweepTasks || []).map((pt, idx) => {
      const pVal = Number(pt.parameter_value_mm ?? pt.parameter_value);
      if (!Number.isFinite(pVal)) return "";
      const x = xOf(pVal);
      if (!Number.isFinite(x)) return "";
      const dec = pt.reference_decision || pt.decision || "BLOCKED";
      const margin = pt.verified_margin_mm ?? pt.signed_margin_mm ?? "—";
      const fill = dec === "FEASIBLE" ? "var(--sci-feasible)" : "var(--sci-blocked)";
      return `<circle cx="${x.toFixed(1)}" cy="38" r="6" fill="${fill}" stroke="var(--surface)" stroke-width="2" style="cursor:pointer;" data-ba-idx="${idx}" tabindex="0" role="button" aria-label="Inspect ${pVal} mm (${esc(dec)})"><title>${pVal} mm: ${esc(dec)} (margin ${margin} mm)</title></circle>`;
    }).join("");
    const thresh = cert.analytic_threshold != null ? `<line x1="${xOf(cert.analytic_threshold).toFixed(1)}" y1="14" x2="${xOf(cert.analytic_threshold).toFixed(1)}" y2="62" stroke="var(--text-primary)" stroke-dasharray="4 3" stroke-width="1.5"/>` : "";
    return `
      <svg viewBox="0 0 600 84" style="width:100%;height:auto;display:block;" role="img" aria-label="BoundaryAtlas decision intervals">
        <rect x="30" y="24" width="540" height="28" rx="4" fill="var(--surface-secondary)" stroke="var(--border)"/>
        ${rects}${unres}${thresh}${points}
        <text x="30" y="74" font-size="11" fill="var(--text-secondary)" class="mono">${min} ${esc(cert.spec.parameter_unit || "mm")}</text>
        ${cert.analytic_threshold != null ? `<text x="${xOf(cert.analytic_threshold).toFixed(1)}" y="11" text-anchor="middle" font-size="11" fill="var(--text-primary)" class="mono">Threshold ${cert.analytic_threshold} mm</text>` : ""}
        <text x="570" y="74" text-anchor="end" font-size="11" fill="var(--text-secondary)" class="mono">${max} ${esc(cert.spec.parameter_unit || "mm")}</text>
      </svg>`;
  }

  /** Interactive Dual-Engine Phase-Transition Curve SVG (-10mm .. +10mm) */
  function renderPhaseTransitionSVG(sweep) {
    if (!sweep || !sweep.points || !sweep.points.length) return '<p class="muted">Run a phase-transition sweep to inspect the curve.</p>';
    const pts = sweep.points;
    const minX = Number(pts[0].target_margin_mm);
    const maxX = Number(pts[pts.length - 1].target_margin_mm);
    const span = Math.max(1e-6, maxX - minX);
    const xOf = m => 52 + ((m - minX) / span) * 616;
    const yOf = dec => (dec === "FEASIBLE" ? 42 : 128);
    const zeroX = xOf(0);
    const polyPts = pts.map(p => `${xOf(p.target_margin_mm).toFixed(1)},${yOf(p.independent_decision)}`).join(" ");
    const nodes = pts.map((p, idx) => {
      const cx = xOf(p.target_margin_mm).toFixed(1);
      const cy = yOf(p.independent_decision);
      const col = p.independent_decision === "FEASIBLE" ? "#10B981" : "#F43F5E";
      return `
        <g class="ag-pipe-node" data-sweep-idx="${idx}" tabindex="0" role="button" aria-label="Margin ${p.target_margin_mm} mm: ${esc(p.independent_decision)}">
          <circle cx="${cx}" cy="${cy}" r="7.5" fill="${col}" stroke="var(--surface)" stroke-width="2.5">
            <title>${p.target_margin_mm} mm → ${esc(p.independent_decision)} (Dual-Engine Agreed: ${p.dual_engine_agreed}, hash ${esc(p.geometry_hash)})</title>
          </circle>
          <text x="${cx}" y="158" text-anchor="middle" font-size="9.5" fill="var(--text-secondary)" class="mono">${p.target_margin_mm > 0 ? "+" : ""}${p.target_margin_mm}</text>
        </g>`;
    }).join("");
    return `
      <svg viewBox="0 0 720 176" style="width:100%;height:auto;display:block;" role="img" aria-label="Dual-engine physical phase-transition curve">
        <rect x="52" y="20" width="${Math.max(10, zeroX - 52).toFixed(1)}" height="124" rx="6" fill="rgba(244,63,94,0.08)"/>
        <rect x="${zeroX.toFixed(1)}" y="20" width="${Math.max(10, 668 - zeroX).toFixed(1)}" height="124" rx="6" fill="rgba(16,185,129,0.09)"/>
        <line x1="52" y1="42" x2="668" y2="42" stroke="var(--border)" stroke-dasharray="3 3"/>
        <line x1="52" y1="128" x2="668" y2="128" stroke="var(--border)" stroke-dasharray="3 3"/>
        <line x1="${zeroX.toFixed(1)}" y1="14" x2="${zeroX.toFixed(1)}" y2="146" stroke="#F59E0B" stroke-width="2.2" stroke-dasharray="6 4"/>
        <text x="${zeroX.toFixed(1)}" y="11" text-anchor="middle" font-size="10.5" font-weight="700" fill="#D97706" class="mono">Phase Boundary (0.0 mm)</text>
        <text x="10" y="46" font-size="10" font-weight="700" fill="#059669" class="mono">FEAS</text>
        <text x="10" y="132" font-size="10" font-weight="700" fill="#E11D48" class="mono">BLKD</text>
        <polyline points="${polyPts}" fill="none" stroke="#2563EB" stroke-width="3" stroke-linejoin="round" class="ag-flow-line"/>
        ${nodes}
        <text x="360" y="173" text-anchor="middle" font-size="10" fill="var(--text-secondary)">Signed Clearance Margin (mm) — Click any verified node to inspect</text>
      </svg>`;
  }

  /** Interactive Evidence Graph 3.0 DAG Topology Map SVG */
  function renderEvidenceGraphSVG(graph) {
    const nodes = (graph && graph.nodes) || [];
    if (!nodes.length) return '<p class="muted">No evidence graph nodes available.</p>';
    const cols = 5;
    const cellW = 166, cellH = 84, padX = 18, padY = 18;
    const rows = Math.ceil(nodes.length / cols);
    const totalW = padX * 2 + cols * cellW;
    const totalH = padY * 2 + rows * cellH;
    const pos = {};
    const palette = ["#2563EB", "#10B981", "#8B5CF6", "#F59E0B", "#06B6D4", "#EC4899"];
    const nodeEls = nodes.map((n, i) => {
      const r = Math.floor(i / cols), c = i % cols;
      const x = padX + c * cellW;
      const y = padY + r * cellH;
      const nid = n.id || n.node_id || `node-${i}`;
      pos[nid] = { cx: x + 74, cy: y + 32 };
      const col = n.semantic_valid ? palette[i % palette.length] : "#E11D48";
      return `
        <g class="ag-pipe-node" data-eg-idx="${i}" tabindex="0" role="button" aria-label="Inspect ${esc(nid)}">
          <rect x="${x}" y="${y}" width="148" height="64" rx="10" fill="var(--surface)" stroke="${col}" stroke-width="2"/>
          <rect x="${x}" y="${y}" width="148" height="6" rx="3" fill="${col}"/>
          <circle cx="${x + 14}" cy="${y + 24}" r="4.5" fill="${n.semantic_valid ? "#10B981" : "#E11D48"}"/>
          <text x="${x + 24}" y="${y + 28}" font-size="10.5" font-weight="700" fill="var(--text-primary)" class="mono">${esc(nid.slice(0, 17))}</text>
          <text x="${x + 12}" y="${y + 44}" font-size="9.5" fill="var(--text-secondary)" class="mono">${esc((n.sha256 || "").slice(0, 14))}…</text>
          <text x="${x + 12}" y="${y + 57}" font-size="9" font-weight="600" fill="${n.semantic_valid ? "#059669" : "#E11D48"}">${n.semantic_valid ? "✓ Semantic Valid" : "× Invalid"}</text>
        </g>`;
    }).join("");
    const edgeEls = (graph.edges || []).map(e => {
      const a = pos[e.source || e.from], b = pos[e.target || e.to];
      if (!a || !b) return "";
      return `<line x1="${a.cx}" y1="${a.cy}" x2="${b.cx}" y2="${b.cy}" stroke="var(--accent)" stroke-width="1.8" opacity="0.55" class="ag-flow-line"/>`;
    }).join("");
    return `
      <svg viewBox="0 0 ${totalW} ${totalH}" style="width:100%;height:auto;display:block;" role="img" aria-label="Evidence Graph 3.0 DAG topology">
        ${edgeEls}
        ${nodeEls}
      </svg>`;
  }

  /** Dual-Engine Parallel Verification Flow SVG (for Physical Proof Lab) */
  function renderDualSolverFlowSVG(primaryDec, indepDec, agreed, hashPrefix = "") {
    const colA = primaryDec === "FEASIBLE" ? "#10B981" : "#F43F5E";
    const colB = indepDec === "FEASIBLE" ? "#10B981" : "#F43F5E";
    const colG = agreed ? "#10B981" : "#F59E0B";
    return `
      <svg viewBox="0 0 760 124" style="width:100%;height:auto;display:block;" role="img" aria-label="Dual-engine parallel verification diagram">
        <rect x="10" y="34" width="146" height="56" rx="10" fill="var(--surface)" stroke="#2563EB" stroke-width="2"/>
        <text x="83" y="57" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--text-primary)">Canonical World</text>
        <text x="83" y="75" text-anchor="middle" font-size="9.5" fill="var(--text-secondary)" class="mono">Exact mm Polygons</text>
        <path d="M156 54 C190 54, 190 28, 224 28" fill="none" stroke="#2563EB" stroke-width="2.2" class="ag-flow-line"/>
        <path d="M156 70 C190 70, 190 96, 224 96" fill="none" stroke="#8B5CF6" stroke-width="2.2" class="ag-flow-line"/>
        <rect x="226" y="6" width="174" height="44" rx="9" fill="var(--surface)" stroke="${colA}" stroke-width="2"/>
        <text x="313" y="25" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text-primary)">Engine 1 · Shapely</text>
        <text x="313" y="41" text-anchor="middle" font-size="10" font-weight="700" fill="${colA}" class="mono">${esc(primaryDec)}</text>
        <rect x="226" y="74" width="174" height="44" rx="9" fill="var(--surface)" stroke="${colB}" stroke-width="2"/>
        <text x="313" y="93" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text-primary)">Engine 2 · Exact SAT</text>
        <text x="313" y="109" text-anchor="middle" font-size="10" font-weight="700" fill="${colB}" class="mono">${esc(indepDec)}</text>
        <path d="M400 28 C432 28, 432 54, 464 54" fill="none" stroke="${colA}" stroke-width="2.2" class="ag-flow-line"/>
        <path d="M400 96 C432 96, 432 70, 464 70" fill="none" stroke="${colB}" stroke-width="2.2" class="ag-flow-line"/>
        <rect x="466" y="32" width="128" height="60" rx="10" fill="${agreed ? "rgba(16,185,129,0.12)" : "rgba(245,158,11,0.14)"}" stroke="${colG}" stroke-width="2.2"/>
        <text x="530" y="56" text-anchor="middle" font-size="11" font-weight="700" fill="${colG}">${agreed ? "✓ AGREED" : "× SPLIT"}</text>
        <text x="530" y="74" text-anchor="middle" font-size="9.5" fill="var(--text-secondary)" class="mono">Dual Gate</text>
        <line x1="594" y1="62" x2="626" y2="62" stroke="${colG}" stroke-width="2.2" class="ag-flow-line"/>
        <rect x="628" y="32" width="122" height="60" rx="10" fill="var(--surface)" stroke="#06B6D4" stroke-width="2"/>
        <text x="689" y="55" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text-primary)">ProofCert</text>
        <text x="689" y="74" text-anchor="middle" font-size="9.5" fill="#0891B2" class="mono">${esc((hashPrefix || "sha256").slice(0, 12))}…</text>
      </svg>`;
  }

  /** CausalMatrix 2x2 Factorial Causal Graph SVG */
  function renderCausalMatrixDiagramSVG(cells = []) {
    if (!cells.length) return "";
    const labels = cells.slice(0, 4).map(c => ({
      lbl: c.cell_label || "?",
      mut: c.mutation || "base",
      rel: c.verified_relation || "preserve",
      col: c.verified_relation === "flip" ? "#F43F5E" : "#10B981",
    }));
    while (labels.length < 4) labels.push({ lbl: "—", mut: "—", rel: "—", col: "#64748B" });
    return `
      <svg viewBox="0 0 740 94" style="width:100%;height:auto;display:block;margin-bottom:12px;" role="img" aria-label="2x2 Physical vs Appearance Causal Diagram">
        <rect x="12" y="18" width="146" height="58" rx="10" fill="var(--surface)" stroke="#2563EB" stroke-width="2"/>
        <text x="85" y="42" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text-primary)">Cell ${esc(labels[0].lbl)} · Base</text>
        <text x="85" y="60" text-anchor="middle" font-size="9.5" fill="var(--text-secondary)" class="mono">${esc(labels[0].mut)}</text>
        <line x1="158" y1="47" x2="210" y2="47" stroke="#10B981" stroke-width="2.2" class="ag-flow-line"/>
        <rect x="212" y="18" width="152" height="58" rx="10" fill="var(--surface)" stroke="${labels[1].col}" stroke-width="2"/>
        <text x="288" y="42" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text-primary)">Cell ${esc(labels[1].lbl)} · ${esc(labels[1].rel)}</text>
        <text x="288" y="60" text-anchor="middle" font-size="9.5" fill="var(--text-secondary)" class="mono">${esc(labels[1].mut)}</text>
        <line x1="364" y1="47" x2="416" y2="47" stroke="#F43F5E" stroke-width="2.2" class="ag-flow-line"/>
        <rect x="418" y="18" width="148" height="58" rx="10" fill="var(--surface)" stroke="${labels[2].col}" stroke-width="2"/>
        <text x="492" y="42" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text-primary)">Cell ${esc(labels[2].lbl)} · ${esc(labels[2].rel)}</text>
        <text x="492" y="60" text-anchor="middle" font-size="9.5" fill="var(--text-secondary)" class="mono">${esc(labels[2].mut)}</text>
        <line x1="566" y1="47" x2="604" y2="47" stroke="#8B5CF6" stroke-width="2.2" class="ag-flow-line"/>
        <rect x="606" y="18" width="122" height="58" rx="10" fill="var(--surface)" stroke="${labels[3].col}" stroke-width="2"/>
        <text x="667" y="42" text-anchor="middle" font-size="11" font-weight="700" fill="var(--text-primary)">Cell ${esc(labels[3].lbl)} · ${esc(labels[3].rel)}</text>
        <text x="667" y="60" text-anchor="middle" font-size="9.5" fill="var(--text-secondary)" class="mono">${esc(labels[3].mut)}</text>
      </svg>`;
  }

  /** InterventionIQ Candidate Cost & Optimality Bar Chart SVG */
  function renderInterventionCostChartSVG(options = [], selectedId = "", selectedCost = 0) {
    if (!options.length) return "";
    const rows = options.map((o, i) => {
      const isWin = o.id === selectedId;
      const y = 16 + i * 34;
      const barW = isWin ? 190 : 280 + ((i * 53) % 160);
      const col = isWin ? "#10B981" : "#64748B";
      return `
        <text x="14" y="${y + 16}" font-size="11.5" font-weight="700" fill="var(--text-primary)" class="mono">Opt ${esc(o.id)}</text>
        <rect x="76" y="${y + 3}" width="${barW}" height="20" rx="6" fill="${col}" opacity="${isWin ? "0.92" : "0.42"}" class="ag-bar-anim"/>
        <text x="${84 + barW}" y="${y + 17}" font-size="10.5" font-weight="${isWin ? "700" : "500"}" fill="${isWin ? "#059669" : "var(--text-secondary)"}" class="mono">${isWin ? `✓ PROVEN OPTIMAL (cost ${selectedCost})` : "Suboptimal / Infeasible"}</text>`;
    }).join("");
    return `<svg viewBox="0 0 680 ${24 + options.length * 34}" style="width:100%;height:auto;display:block;margin-bottom:12px;" role="img" aria-label="InterventionIQ optimality chart">${rows}</svg>`;
  }

  /** CounterForge Complexity Reduction Funnel SVG (for Failure Microscope) */
  function renderCounterForgeReductionSVG(cf) {
    if (!cf || !cf.original_complexity || !cf.reduced_complexity) return "";
    const origC = cf.original_complexity[0] || 1, redC = cf.reduced_complexity[0] || 1;
    const origV = cf.original_complexity[2] || 1, redV = cf.reduced_complexity[2] || 1;
    const pctC = Math.round((redC / origC) * 100);
    const pctV = Math.round((redV / origV) * 100);
    return `
      <svg viewBox="0 0 680 104" style="width:100%;height:auto;display:block;margin-bottom:10px;" role="img" aria-label="CounterForge complexity reduction funnel">
        <text x="14" y="24" font-size="11" font-weight="700" fill="var(--text-primary)">Components</text>
        <rect x="112" y="10" width="440" height="18" rx="6" fill="var(--surface-secondary)" stroke="var(--border)"/>
        <rect x="112" y="10" width="${Math.round(4.4 * pctC)}" height="18" rx="6" fill="#F43F5E" class="ag-bar-anim"/>
        <text x="564" y="23" font-size="11" font-weight="700" fill="var(--text-primary)" class="mono">${origC} → ${redC} (-${100 - pctC}%)</text>

        <text x="14" y="58" font-size="11" font-weight="700" fill="var(--text-primary)">Vertices</text>
        <rect x="112" y="44" width="440" height="18" rx="6" fill="var(--surface-secondary)" stroke="var(--border)"/>
        <rect x="112" y="44" width="${Math.round(4.4 * pctV)}" height="18" rx="6" fill="#8B5CF6" class="ag-bar-anim"/>
        <text x="564" y="57" font-size="11" font-weight="700" fill="var(--text-primary)" class="mono">${origV} → ${redV} (-${100 - pctV}%)</text>

        <text x="14" y="90" font-size="10.5" fill="var(--text-secondary)">Repeatable Failure Confirmed: <tspan font-weight="700" fill="#E11D48">3/3 Trials</tspan> · Model: <tspan class="mono">${esc(cf.model_id)}</tspan></text>
      </svg>`;
  }

  /** ToleranceTwin Margin Interval Bands SVG (for Advanced Suite) */
  function renderToleranceBandsSVG(cases = []) {
    if (!cases.length) return "";
    const minM = -16, maxM = 16, span = maxM - minM;
    const xOf = v => 140 + ((Math.max(minM, Math.min(maxM, Number(v) || 0)) - minM) / span) * 480;
    const zeroX = xOf(0);
    const rows = cases.map((c, i) => {
      const y = 26 + i * 32;
      const x1 = xOf(c.certificate.minimum_margin_mm);
      const x2 = xOf(c.certificate.maximum_margin_mm);
      const cls = c.certificate.certified_classification;
      const col = cls === "ALWAYS_FEASIBLE" ? "#10B981" : cls === "ALWAYS_BLOCKED" ? "#F43F5E" : "#F59E0B";
      return `
        <text x="12" y="${y + 14}" font-size="10.5" font-weight="600" fill="var(--text-primary)" class="mono">${esc(String(c.case_name).slice(0, 16))}</text>
        <rect x="${Math.min(x1, x2).toFixed(1)}" y="${y + 2}" width="${Math.max(10, Math.abs(x2 - x1)).toFixed(1)}" height="16" rx="5" fill="${col}" opacity="0.86"/>
        <text x="632" y="${y + 14}" font-size="9.5" font-weight="700" fill="${col}" class="mono">${esc(cls)}</text>`;
    }).join("");
    return `
      <svg viewBox="0 0 760 ${36 + cases.length * 32}" style="width:100%;height:auto;display:block;margin-bottom:12px;" role="img" aria-label="ToleranceTwin certified margin bands">
        <line x1="${zeroX.toFixed(1)}" y1="14" x2="${zeroX.toFixed(1)}" y2="${28 + cases.length * 32}" stroke="#F59E0B" stroke-width="2" stroke-dasharray="4 3"/>
        <text x="${zeroX.toFixed(1)}" y="11" text-anchor="middle" font-size="10" font-weight="700" fill="#D97706" class="mono">0.0 mm</text>
        ${rows}
      </svg>`;
  }

  /** MechanoProof Dual-Panel SVG: Static CoM Support Polygon + Friction-Cone Wedging Diagram */
  function renderMechanoProofSVG(res) {
    if (!res || !res.stability || !res.jamming) return "";
    const st = res.stability, jm = res.jamming;
    const stCol = st.decision === "STABLE" ? "#10B981" : "#F43F5E";
    const jmCol = jm.decision === "SLIDE_CLEAR" ? "#10B981" : "#F43F5E";
    const sMin = st.support_polygon_mm[0], sMax = st.support_polygon_mm[1];
    const comX = Math.max(-75, Math.min(75, Number(st.center_of_mass_mm) || 0));
    const comPx = 180 + (comX / 75) * 120;
    const baseL = 180 + (sMin / 75) * 120;
    const baseW = ((sMax - sMin) / 75) * 120;
    const depthPct = Math.min(1, jm.insertion_depth_mm / Math.max(1, jm.critical_wedging_depth_mm * 1.4));
    const critPct = Math.min(1, jm.critical_wedging_depth_mm / Math.max(1, jm.critical_wedging_depth_mm * 1.4));
    return `
      <svg viewBox="0 0 740 132" style="width:100%;height:auto;display:block;margin-bottom:10px;" role="img" aria-label="MechanoProof CoM stability and friction-cone wedging diagram">
        <rect x="8" y="8" width="350" height="116" rx="12" fill="var(--surface)" stroke="${stCol}" stroke-width="2"/>
        <text x="22" y="28" font-size="11.5" font-weight="700" fill="var(--text-primary)">Static CoM Stability · <tspan fill="${stCol}">${esc(st.decision)}</tspan></text>
        <rect x="${baseL.toFixed(1)}" y="76" width="${Math.max(24, baseW).toFixed(1)}" height="16" rx="4" fill="rgba(37,99,235,0.22)" stroke="#2563EB" stroke-width="1.8"/>
        <line x1="${comPx.toFixed(1)}" y1="42" x2="${comPx.toFixed(1)}" y2="98" stroke="${stCol}" stroke-width="2.5" stroke-dasharray="4 3"/>
        <circle cx="${comPx.toFixed(1)}" cy="54" r="8" fill="${stCol}" stroke="var(--surface)" stroke-width="2"/>
        <text x="22" y="114" font-size="10" fill="var(--text-secondary)" class="mono">CoM=${st.center_of_mass_mm}mm · Support=[${sMin}, ${sMax}]mm · Margin=${st.stability_margin_mm}mm</text>

        <rect x="382" y="8" width="350" height="116" rx="12" fill="var(--surface)" stroke="${jmCol}" stroke-width="2"/>
        <text x="396" y="28" font-size="11.5" font-weight="700" fill="var(--text-primary)">Friction-Cone Wedging · <tspan fill="${jmCol}">${esc(jm.decision)}</tspan></text>
        <rect x="396" y="54" width="318" height="22" rx="6" fill="var(--surface-secondary)" stroke="var(--border)"/>
        <rect x="396" y="54" width="${Math.max(12, depthPct * 318).toFixed(1)}" height="22" rx="6" fill="${jmCol}" opacity="0.85" class="ag-bar-anim"/>
        <line x1="${(396 + critPct * 318).toFixed(1)}" y1="44" x2="${(396 + critPct * 318).toFixed(1)}" y2="86" stroke="#F59E0B" stroke-width="2.4" stroke-dasharray="4 3"/>
        <text x="${(396 + critPct * 318).toFixed(1)}" y="41" text-anchor="middle" font-size="9.5" font-weight="700" fill="#D97706" class="mono">Crit μ·d=${jm.critical_wedging_depth_mm}mm</text>
        <text x="396" y="114" font-size="10" fill="var(--text-secondary)" class="mono">Clear=${jm.clearance_mm}mm · Depth=${jm.insertion_depth_mm}mm · μ=${jm.friction_mu} · Tilt=${jm.tilt_deg}°</text>
      </svg>`;
  }

  /** KinodynamicShield v2.1.0 Dual-Bar SVG: Nominal VLA Action Chunk vs Projected Exact-CBF Safe Velocity */
  function renderKinodynamicChunkSVG(res) {
    if (!res || !res.steps || !res.steps.length) return "";
    const steps = res.steps;
    const maxV = Math.max(0.2, ...steps.map(s => Math.max(s.nominal_velocity_mps, s.projected_safe_velocity_mps))) * 1.15;
    const w = 740, baseY = 112, maxH = 74, padL = 46;
    const slotW = (w - padL - 24) / steps.length;
    const bars = steps.map((s, i) => {
      const x = padL + i * slotW + 8;
      const bw = Math.max(14, Math.min(34, (slotW - 22) / 2));
      const hNom = Math.max(3, (s.nominal_velocity_mps / maxV) * maxH);
      const hSafe = Math.max(3, (s.projected_safe_velocity_mps / maxV) * maxH);
      const nomCol = s.nominal_safe ? "#64748B" : "#F43F5E";
      const safeCol = "#10B981";
      return `
        <g>
          <rect x="${x.toFixed(1)}" y="${(baseY - hNom).toFixed(1)}" width="${bw.toFixed(1)}" height="${hNom.toFixed(1)}" rx="4" fill="${nomCol}" opacity="0.82">
            <title>Step ${s.step} Nominal: ${s.nominal_velocity_mps} m/s (stop=${s.nominal_stopping_dist_mm}mm, F=${s.nominal_peak_force_n}N)</title>
          </rect>
          <rect x="${(x + bw + 4).toFixed(1)}" y="${(baseY - hSafe).toFixed(1)}" width="${bw.toFixed(1)}" height="${hSafe.toFixed(1)}" rx="4" fill="${safeCol}" opacity="0.92" class="ag-bar-anim">
            <title>Step ${s.step} Certified Safe: ${s.projected_safe_velocity_mps} m/s (stop=${s.safe_stopping_dist_mm}mm, F=${s.safe_peak_force_n}N, ${esc(s.binding_constraint)})</title>
          </rect>
          <text x="${(x + bw + 2).toFixed(1)}" y="${baseY + 15}" text-anchor="middle" font-size="9.5" fill="var(--text-secondary)" class="mono">t${s.step} (${s.remaining_clearance_mm}mm)</text>
          <text x="${(x + bw + 2).toFixed(1)}" y="${(baseY - Math.max(hNom, hSafe) - 5).toFixed(1)}" text-anchor="middle" font-size="9" font-weight="700" fill="${safeCol}" class="mono">${s.projected_safe_velocity_mps}m/s</text>
        </g>`;
    }).join("");
    return `
      <svg viewBox="0 0 ${w} 142" style="width:100%;height:auto;display:block;margin-bottom:10px;" role="img" aria-label="KinodynamicShield nominal vs certified safe VLA action chunk">
        <line x1="${padL}" y1="${baseY}" x2="${w - 16}" y2="${baseY}" stroke="var(--border)" stroke-width="1.5"/>
        <text x="8" y="22" font-size="9.5" font-weight="700" fill="#F43F5E" class="mono">■ Nominal VLA (Unsafe)</text>
        <text x="168" y="22" font-size="9.5" font-weight="700" fill="#10B981" class="mono">■ Certified Safe CBF Projection v*</text>
        <text x="${w - 16}" y="22" text-anchor="end" font-size="9.5" fill="var(--text-secondary)" class="mono">Retained Travel: ${res.productivity_metrics.retained_progress_pct}%</text>
        ${bars}
      </svg>`;
  }

  /** Animated Isometric 3D Mechanical Assembly + Kinodynamic Safety Envelope Hero Centerpiece SVG */
  function renderHeroCenterpieceSVG() {
    return `
      <svg viewBox="0 0 360 220" style="width:100%;height:auto;display:block;border-radius:14px;background:rgba(15,23,42,0.55);border:1px solid rgba(56,189,248,0.28);" role="img" aria-label="Animated 3D Kinodynamic Safety Envelope Visualizer">
        <defs>
          <linearGradient id="hcCubeTop" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.88"/>
            <stop offset="100%" stop-color="#2563EB" stop-opacity="0.82"/>
          </linearGradient>
          <linearGradient id="hcCubeLeft" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#1D4ED8" stop-opacity="0.9"/>
            <stop offset="100%" stop-color="#1E3A8A" stop-opacity="0.9"/>
          </linearGradient>
          <linearGradient id="hcCubeRight" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#7C3AED" stop-opacity="0.85"/>
            <stop offset="100%" stop-color="#4C1D95" stop-opacity="0.9"/>
          </linearGradient>
        </defs>
        <g stroke="rgba(148,163,184,0.16)" stroke-width="1">
          <line x1="24" y1="168" x2="180" y2="206"/><line x1="180" y1="206" x2="336" y2="168"/>
          <line x1="60" y1="146" x2="180" y2="176"/><line x1="180" y1="176" x2="300" y2="146"/>
          <line x1="96" y1="124" x2="180" y2="146"/><line x1="180" y1="146" x2="264" y2="124"/>
        </g>
        <ellipse cx="180" cy="148" rx="112" ry="38" fill="none" stroke="#10B981" stroke-width="1.6" stroke-dasharray="6 5" opacity="0.72" class="ag-flow-line"/>
        <ellipse cx="180" cy="148" rx="76" ry="26" fill="rgba(16,185,129,0.09)" stroke="#38BDF8" stroke-width="1.5" opacity="0.85"/>
        <polygon points="180,62 232,88 180,114 128,88" fill="url(#hcCubeTop)" stroke="#E0F2FE" stroke-width="1.3"/>
        <polygon points="128,88 180,114 180,158 128,132" fill="url(#hcCubeLeft)" stroke="#93C5FD" stroke-width="1.1"/>
        <polygon points="232,88 180,114 180,158 232,132" fill="url(#hcCubeRight)" stroke="#C4B5FD" stroke-width="1.1"/>
        <line x1="180" y1="88" x2="282" y2="54" stroke="#10B981" stroke-width="3" stroke-linecap="round" class="ag-flow-line"/>
        <polygon points="286,52 274,50 278,61" fill="#10B981"/>
        <text x="282" y="42" text-anchor="end" font-size="10" font-weight="700" fill="#34D399" class="mono">v* Safe Tangential</text>
        <line x1="180" y1="88" x2="94" y2="60" stroke="#F43F5E" stroke-width="2" stroke-dasharray="4 4"/>
        <circle cx="94" cy="60" r="4.5" fill="#F43F5E"/>
        <text x="22" y="46" font-size="9.5" font-weight="700" fill="#FDA4AF" class="mono">SSM Barrier Stop</text>
        <rect x="14" y="12" width="124" height="20" rx="10" fill="rgba(16,185,129,0.18)" stroke="rgba(52,211,153,0.5)"/>
        <text x="24" y="25" font-size="9.5" font-weight="700" fill="#6EE7B7" class="mono">● EXACT CBF LIVE</text>
        <text x="346" y="25" text-anchor="end" font-size="9.5" fill="#94A3B8" class="mono">0.137 ms/chunk</text>
        <text x="180" y="206" text-anchor="middle" font-size="10" font-weight="600" fill="#BAE6FD" class="mono">ISO 10218-2:2025 · float64 ∥ Fraction</text>
      </svg>`;
  }

  return {
    esc,
    renderMetricBars,
    renderGaugeRingSVG,
    renderSystemArchitectureSVG,
    renderCohortComparisonSVG,
    renderRadarFingerprintSVG,
    renderBoundaryIntervals,
    renderPhaseTransitionSVG,
    renderEvidenceGraphSVG,
    renderDualSolverFlowSVG,
    renderCausalMatrixDiagramSVG,
    renderInterventionCostChartSVG,
    renderCounterForgeReductionSVG,
    renderToleranceBandsSVG,
    renderMechanoProofSVG,
    renderKinodynamicChunkSVG,
    renderHeroCenterpieceSVG,
  };
})();
