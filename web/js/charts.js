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
      { id: "proof-lab", x: 162, label: "2. Dual Solver", sub: "Shapely ∥ Exact SAT", c1: "#059669", c2: "#10B981" },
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

  return {
    esc,
    renderMetricBars,
    renderGaugeRingSVG,
    renderSystemArchitectureSVG,
    renderCohortComparisonSVG,
    renderRadarFingerprintSVG,
    renderBoundaryIntervals,
  };
})();
