/* ActuGlyph Research Studio Pro — Lightweight Accessible SVG Scientific Charts */
window.AGCharts = (() => {
  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  /** Horizontal bar chart with exact denominators & explicit missing-data display */
  function renderMetricBars(items, title = "") {
    const rows = items.map(it => {
      const missing = it.value === null || it.value === undefined;
      const pct = missing ? 0 : Math.max(0, Math.min(100, Number(it.value) * 100));
      const color = it.tone === "feasible" ? "var(--sci-feasible)" : it.tone === "blocked" ? "var(--sci-blocked)" : it.tone === "uncertain" ? "var(--sci-uncertain)" : "var(--accent)";
      const valText = missing ? "Not evaluated" : `${pct.toFixed(1)}%${it.denom ? ` (${it.denom})` : ""}`;
      return `
        <div style="margin-bottom:10px;">
          <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;">
            <span>${esc(it.label)}</span>
            <span class="mono" style="color:${missing ? "var(--sci-untested)" : "var(--text-primary)"};font-weight:600;">${esc(valText)}</span>
          </div>
          <div style="height:8px;border-radius:4px;background:var(--surface-secondary);overflow:hidden;border:1px solid var(--border);">
            ${missing ? `<div style="width:100%;height:100%;background:repeating-linear-gradient(45deg,transparent,transparent 6px,var(--border) 6px,var(--border) 8px);"></div>` : `<div style="width:${pct.toFixed(1)}%;height:100%;background:${color};transition:width var(--motion-slow) var(--ease-out);"></div>`}
          </div>
        </div>`;
    }).join("");
    return `<div role="region" aria-label="${esc(title)}">${rows}</div>`;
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
      return `<rect x="${x1.toFixed(1)}" y="24" width="${Math.max(4, x2 - x1).toFixed(1)}" height="28" rx="4" fill="${fill}" opacity="0.78"><title>${esc(iv.decision)}: [${iv.start}, ${iv.end}] ${esc(cert.spec.parameter_unit || "")}</title></rect>`;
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

  return { esc, renderMetricBars, renderBoundaryIntervals };
})();
