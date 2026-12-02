/* ActuGlyph TwinLab 3D Workstation & TwinCompare UI Module */
window.AGTwinLabUI = (() => {
  let activeViewer = null;
  let compareViewerA = null;
  let compareViewerB = null;

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function cleanup() {
    if (activeViewer) { activeViewer.dispose(); activeViewer = null; }
    if (compareViewerA) { compareViewerA.dispose(); compareViewerA = null; }
    if (compareViewerB) { compareViewerB.dispose(); compareViewerB = null; }
  }

  async function renderTwinLab(el, { api, toast }) {
    cleanup();
    let sess = null;
    let selectedId = null;
    let viewMode = "3d"; // 3d | 2d | split
    let measureA = null;

    el.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title">TwinLab 3D — Physical Digital Twin</h1>
          <p class="page-subtitle">Interactive right-handed 3D workstation driven by canonical backend verification (illustrative extrusion clearly distinguished from certified planar/layered physics)</p>
        </div>
        <div class="header-actions">
          <select id="tlTpl" class="select" style="width:165px;"><option value="battery_bay">battery_bay</option><option value="motor_cradle">motor_cradle</option><option value="tool_station">tool_station</option><option value="service_assembly">service_assembly</option></select>
          <input id="tlSeed" class="input mono" type="number" value="42" style="width:82px;"/>
          <input id="tlMargin" class="input mono" type="number" step="1" value="6" style="width:74px;" title="Signed margin (mm)"/>
          <button class="btn btn-primary" id="tlCreateBtn">Load 3D Twin</button>
          <button class="btn btn-outline btn-sm" id="tlUndoBtn" disabled>Undo</button>
          <button class="btn btn-outline btn-sm" id="tlRedoBtn" disabled>Redo</button>
          <button class="btn btn-secondary btn-sm" id="tlExportGltf" disabled>Export glTF</button>
          <button class="btn btn-outline btn-sm" id="tlSaveExp" disabled>Save Exp</button>
        </div>
      </div>

      <div class="world-layout">
        <section class="panel">
          <div class="panel-head"><h2 class="panel-title">Component Explorer</h2><button class="btn btn-ghost btn-sm" id="tlShowAll">Show All</button></div>
          <div id="tlTree" style="display:grid;gap:6px;"></div>
          <hr style="border:none;border-top:1px solid var(--border);margin:12px 0;"/>
          <h2 class="panel-title">Visualization Controls</h2>
          <label class="field-label">Exploded View (Explanatory Only): <span class="mono" id="tlExpVal">0%</span></label>
          <input id="tlExplode" type="range" min="0" max="100" value="0" style="width:100%;"/>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:8px;font-size:12px;">
            <label><input id="tlXray" type="checkbox"/> X-Ray</label>
            <label><input id="tlWire" type="checkbox"/> Wireframe</label>
            <label><input id="tlGrid" type="checkbox" checked/> Grid</label>
          </div>
          <label class="field-label">Section Clipping Plane</label>
          <div style="display:flex;gap:6px;">
            <select id="tlClipAxis" class="select" style="width:86px;"><option value="none">Off</option><option value="x">X</option><option value="y">Y</option><option value="z">Z</option></select>
            <input id="tlClipVal" type="range" min="-260" max="320" value="320" style="flex:1;"/>
          </div>
        </section>

        <section class="panel">
          <div class="canvas-toolbar">
            <div style="display:flex;gap:4px;flex-wrap:wrap;">
              <button class="btn btn-outline btn-sm" data-vmode="3d">3D</button>
              <button class="btn btn-outline btn-sm" data-vmode="2d">2D Fallback</button>
              <button class="btn btn-outline btn-sm" data-vmode="split">Split</button>
              <button class="btn btn-ghost btn-sm" data-cam="isometric">Iso</button>
              <button class="btn btn-ghost btn-sm" data-cam="top">Top</button>
              <button class="btn btn-ghost btn-sm" data-cam="front">Front</button>
              <button class="btn btn-ghost btn-sm" data-cam="left">Left</button>
              <button class="btn btn-ghost btn-sm" data-cam="right">Right</button>
              <button class="btn btn-ghost btn-sm" id="tlProjBtn">Ortho/Persp</button>
            </div>
            <span class="mono muted" id="tlRevBadge" style="font-size:11px;">Rev —</span>
          </div>
          <div id="tlStageWrap">
            <div id="tl3dWrap" class="canvas-stage" style="background:var(--surface-secondary);">
              <canvas id="tlCanvas" width="680" height="420" style="width:100%;height:auto;cursor:grab;"></canvas>
            </div>
            <div id="tl2dWrap" class="canvas-stage" style="display:none;margin-top:8px;">
              <img id="tl2dImg" alt="Canonical 2D public fallback"/>
            </div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:10px;">
            <button class="btn btn-primary btn-sm" id="tlPlay">Play Proof</button>
            <button class="btn btn-secondary btn-sm" id="tlPause">Pause</button>
            <button class="btn btn-outline btn-sm" id="tlResetPlay">Restart</button>
            <input id="tlPlaySlider" type="range" min="0" max="100" value="0" style="flex:1;min-width:120px;"/>
            <span class="mono muted" id="tlPlayLbl" style="font-size:11px;">t=0.00</span>
          </div>
        </section>

        <section class="panel">
          <h2 class="panel-title">Property Inspector &amp; Editing</h2>
          <div id="tlInspector" class="muted" style="font-size:12.5px;">Click any 3D component or tree item to inspect canonical geometry &amp; apply verified physical mutations.</div>
          <hr style="border:none;border-top:1px solid var(--border);margin:12px 0;"/>
          <h2 class="panel-title">Canonical Measurements</h2>
          <div id="tlMeasureOut" class="muted" style="font-size:12px;">Select a component and click "Measure" or measure distance to a second component.</div>
        </section>
      </div>`;

    const canvas = document.getElementById("tlCanvas");
    activeViewer = window.AGTwinViewer3D.createViewer(canvas, {
      onSelect: cid => { selectedId = cid; renderTreeAndInspector(); },
      onPlayTick: t => {
        document.getElementById("tlPlaySlider").value = Math.round(t * 100);
        document.getElementById("tlPlayLbl").textContent = `t=${t.toFixed(2)}`;
      },
    });

    function syncViewMode() {
      document.getElementById("tl3dWrap").style.display = viewMode === "2d" ? "none" : "flex";
      document.getElementById("tl2dWrap").style.display = viewMode === "3d" ? "none" : "flex";
    }

    function renderTreeAndInspector() {
      if (!sess) return;
      const twin = sess.twin_scene;
      document.getElementById("tlRevBadge").textContent = `Rev ${sess.scene_revision} · ${twin.verification_status} (${twin.verification_summary.independent_decision || "—"})`;
      document.getElementById("tlUndoBtn").disabled = !sess.can_undo;
      document.getElementById("tlRedoBtn").disabled = !sess.can_redo;
      document.getElementById("tlExportGltf").disabled = false;
      document.getElementById("tlSaveExp").disabled = false;
      document.getElementById("tl2dImg").src = sess.fallback_2d_data_url;

      const tree = document.getElementById("tlTree");
      tree.innerHTML = twin.components.map(c => `
        <div style="display:flex;gap:4px;">
          <button class="choice-card ${selectedId === c.component_id ? "selected" : ""}" data-cid="${esc(c.component_id)}" style="flex:1;padding:6px 8px;font-size:12px;">
            <span><strong>${esc(c.label)}</strong> <span class="muted mono">(${esc(c.role)})</span></span>
          </button>
          <button class="btn btn-ghost btn-sm" data-hide="${esc(c.component_id)}" title="Hide/Show (viewer only)">👁</button>
        </div>`).join("");
      tree.querySelectorAll("[data-cid]").forEach(b => b.onclick = () => { selectedId = b.dataset.cid; activeViewer.select(selectedId); renderTreeAndInspector(); });
      tree.querySelectorAll("[data-hide]").forEach(b => b.onclick = () => { activeViewer.toggleHide(b.dataset.hide); });

      const comp = twin.components.find(c => c.component_id === selectedId) || twin.components[0];
      if (!comp) return;
      selectedId = comp.component_id;
      const ins = document.getElementById("tlInspector");
      ins.innerHTML = `
        <div style="margin-bottom:8px;"><strong>${esc(comp.label)}</strong> <span class="mono muted">(${esc(comp.component_id)})</span></div>
        <div style="margin-bottom:8px;"><span class="sci-badge sci-info">${esc(comp.certification_class)}</span></div>
        <pre class="code-box" style="max-height:130px;">${esc(JSON.stringify({ type: comp.geometry_type, params: comp.geometry_parameters, pose: comp.backend_pose, z_mm: comp.height_interval_mm }, null, 2))}</pre>
        <div style="display:grid;gap:6px;margin-top:10px;">
          <button class="btn btn-secondary btn-sm" id="tlEditFlip">Apply Physical Mutation (Shift/Resize)</button>
          <button class="btn btn-outline btn-sm" id="tlMeasureSingle">Measure Canonical Dimensions</button>
          <button class="btn btn-outline btn-sm" id="tlMeasurePair">${measureA ? `Measure Gap to ${esc(measureA)}` : "Set as Measure Anchor A"}</button>
        </div>`;

      document.getElementById("tlEditFlip").onclick = async () => {
        let operator = "resize_opening", parameters = { left_id: "left_wall", right_id: "right_wall", axis: "x", delta_each_mm: -12 };
        if (twin.template === "motor_cradle") parameters = { left_id: "bottom_stop", right_id: "top_stop", axis: "y", delta_each_mm: -12 };
        if (twin.template === "tool_station") { operator = "change_tool_dimensions"; parameters = { component_id: "wrench", delta_length_mm: 14 }; }
        if (twin.template === "service_assembly") { operator = "shift_blocker"; parameters = { component_id: "bracket_b1", dx_mm: -88, dy_mm: 0 }; }
        try {
          sess = await api(`/v1/twin/scenes/${sess.session_id}/edit`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ expected_revision: sess.scene_revision, operator, parameters }),
          });
          activeViewer.loadScene(sess.twin_scene, sess.motion_trace);
          toast(`Committed Rev ${sess.scene_revision} (${sess.twin_scene.verification_summary.independent_decision})`);
          renderTreeAndInspector();
        } catch (e) { toast(`Edit rejected: ${e.message}`); }
      };

      document.getElementById("tlMeasureSingle").onclick = async () => {
        const m = await api(`/v1/twin/scenes/${sess.session_id}/measure`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ component_a: comp.component_id }) });
        document.getElementById("tlMeasureOut").innerHTML = `<span class="sci-badge sci-feasible">${esc(m.measurement_class)}</span><pre class="code-box" style="margin-top:6px;">${esc(JSON.stringify(m.dimensions_a, null, 2))}</pre>`;
      };

      document.getElementById("tlMeasurePair").onclick = async () => {
        if (!measureA || measureA === comp.component_id) { measureA = comp.component_id; renderTreeAndInspector(); toast(`Anchor A set to ${measureA}`); return; }
        const m = await api(`/v1/twin/scenes/${sess.session_id}/measure`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ component_a: measureA, component_b: comp.component_id }) });
        measureA = null;
        document.getElementById("tlMeasureOut").innerHTML = `<span class="sci-badge sci-feasible">${esc(m.measurement_class)}</span><pre class="code-box" style="margin-top:6px;">${esc(JSON.stringify({ pair: [m.component_a, m.component_b], center_distance_mm: m.center_distance_mm, planar_edge_gap_mm: m.planar_edge_gap_mm, vertical_layer_gap_mm: m.vertical_layer_gap_mm }, null, 2))}</pre>`;
        renderTreeAndInspector();
      };
    }

    async function loadNewTwin() {
      sess = await api("/v1/twin/scenes", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ template: document.getElementById("tlTpl").value, seed: parseInt(document.getElementById("tlSeed").value, 10) || 42, target_margin_mm: parseFloat(document.getElementById("tlMargin").value) || 6.0 }),
      });
      selectedId = sess.twin_scene.components[0]?.component_id || null;
      activeViewer.loadScene(sess.twin_scene, sess.motion_trace);
      renderTreeAndInspector();
    }

    document.getElementById("tlCreateBtn").onclick = loadNewTwin;
    document.getElementById("tlUndoBtn").onclick = async () => { sess = await api(`/v1/twin/scenes/${sess.session_id}/undo`, { method: "POST" }); activeViewer.loadScene(sess.twin_scene, sess.motion_trace); renderTreeAndInspector(); };
    document.getElementById("tlRedoBtn").onclick = async () => { sess = await api(`/v1/twin/scenes/${sess.session_id}/redo`, { method: "POST" }); activeViewer.loadScene(sess.twin_scene, sess.motion_trace); renderTreeAndInspector(); };
    document.getElementById("tlShowAll").onclick = () => activeViewer.restoreVisibility();
    document.getElementById("tlExplode").oninput = e => { document.getElementById("tlExpVal").textContent = `${e.target.value}%`; activeViewer.setExplode(parseInt(e.target.value, 10) / 100); };
    document.getElementById("tlXray").onchange = e => activeViewer.setXRay(e.target.checked);
    document.getElementById("tlWire").onchange = e => activeViewer.setWireframe(e.target.checked);
    document.getElementById("tlGrid").onchange = e => activeViewer.setGrid(e.target.checked);
    const applyClip = () => activeViewer.setClip(document.getElementById("tlClipAxis").value, document.getElementById("tlClipVal").value);
    document.getElementById("tlClipAxis").onchange = applyClip;
    document.getElementById("tlClipVal").oninput = applyClip;
    el.querySelectorAll("[data-vmode]").forEach(b => b.onclick = () => { viewMode = b.dataset.vmode; syncViewMode(); });
    el.querySelectorAll("[data-cam]").forEach(b => b.onclick = () => activeViewer.setCameraPreset(b.dataset.cam));
    let isOrtho = false;
    document.getElementById("tlProjBtn").onclick = () => { isOrtho = !isOrtho; activeViewer.setProjection(isOrtho ? "orthographic" : "perspective"); toast(`Projection: ${isOrtho ? "Orthographic" : "Perspective"}`); };
    document.getElementById("tlPlay").onclick = () => activeViewer.play(1.0, false);
    document.getElementById("tlPause").onclick = () => activeViewer.pause();
    document.getElementById("tlResetPlay").onclick = () => { activeViewer.pause(); activeViewer.setPlayT(0); document.getElementById("tlPlaySlider").value = 0; document.getElementById("tlPlayLbl").textContent = "t=0.00"; };
    document.getElementById("tlPlaySlider").oninput = e => { activeViewer.pause(); const t = parseInt(e.target.value, 10) / 100; activeViewer.setPlayT(t); document.getElementById("tlPlayLbl").textContent = `t=${t.toFixed(2)}`; };
    document.getElementById("tlExportGltf").onclick = async () => {
      const exp = await api(`/v1/twin/scenes/${sess.session_id}/export/gltf`);
      const blob = new Blob([JSON.stringify(exp.gltf, null, 2)], { type: "model/gltf+json" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${sess.twin_scene.scene_id}.gltf`; a.click();
      toast(`Exported glTF 2.0 (${exp.gltf.nodes.length} nodes)`);
    };
    document.getElementById("tlSaveExp").onclick = async () => {
      const rec = await api("/v1/twin/experiments", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: `${sess.twin_scene.template} rev ${sess.scene_revision}`, scene_id: sess.session_id }) });
      toast(`Saved experiment ${rec.experiment_id}`);
    };

    await loadNewTwin();
  }

  async function renderTwinCompare(el, { api, toast }) {
    cleanup();
    el.innerHTML = `
      <div class="page-header">
        <div><h1 class="page-title">TwinCompare — Synchronized 3D Comparison</h1><p class="page-subtitle">Side-by-side feasible vs blocked 3D twins with loop-free camera sync and O(N+M) changed-component highlighting</p></div>
        <div class="header-actions">
          <select id="tcTpl" class="select" style="width:160px;"><option value="battery_bay">battery_bay</option><option value="motor_cradle">motor_cradle</option><option value="tool_station">tool_station</option></select>
          <button class="btn btn-primary" id="tcRunBtn">Compare Twins</button>
          <button class="btn btn-outline btn-sm" id="tcCert3dBtn">Test Certified 3D Cuboid (ADV3D-01)</button>
        </div>
      </div>
      <div class="grid-2">
        <section class="panel"><div class="panel-head"><h2 class="panel-title">World A (Feasible +6 mm)</h2><span class="sci-badge sci-feasible" id="tcBadgeA">—</span></div><div class="canvas-stage"><canvas id="tcCanvasA" width="520" height="340" style="width:100%;height:auto;"></canvas></div></section>
        <section class="panel"><div class="panel-head"><h2 class="panel-title">World B (Blocked -6 mm)</h2><span class="sci-badge sci-blocked" id="tcBadgeB">—</span></div><div class="canvas-stage"><canvas id="tcCanvasB" width="520" height="340" style="width:100%;height:auto;"></canvas></div></section>
      </div>
      <section class="panel"><h2 class="panel-title">Component Diff &amp; Certified 3D Check</h2><pre class="code-box" id="tcDiff">Loading comparison…</pre></section>`;

    let syncing = false;
    compareViewerA = window.AGTwinViewer3D.createViewer(document.getElementById("tcCanvasA"), {
      onCameraChange: cam => { if (syncing) return; syncing = true; compareViewerB.syncCamera(cam); syncing = false; },
    });
    compareViewerB = window.AGTwinViewer3D.createViewer(document.getElementById("tcCanvasB"), {
      onCameraChange: cam => { if (syncing) return; syncing = true; compareViewerA.syncCamera(cam); syncing = false; },
    });

    async function runCompare() {
      const d = await api("/v1/twin/compare", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ template: document.getElementById("tcTpl").value, seed: 42, margin_a_mm: 6.0, margin_b_mm: -6.0 }) });
      compareViewerA.loadScene(d.scene_a, d.trace_a);
      compareViewerB.loadScene(d.scene_b, d.trace_b);
      compareViewerA.setHighlights(d.changed_component_ids);
      compareViewerB.setHighlights(d.changed_component_ids);
      document.getElementById("tcBadgeA").textContent = d.scene_a.verification_summary.independent_decision || "—";
      document.getElementById("tcBadgeB").textContent = d.scene_b.verification_summary.independent_decision || "—";
      document.getElementById("tcDiff").textContent = JSON.stringify({ changed_component_ids: d.changed_component_ids, unmatched_component_ids: d.unmatched_component_ids }, null, 2);
    }

    document.getElementById("tcRunBtn").onclick = runCompare;
    document.getElementById("tcCert3dBtn").onclick = async () => {
      const r = await api("/v1/twin/certified-3d-check", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
      document.getElementById("tcDiff").textContent = JSON.stringify(r, null, 2);
      toast(`Certified 3D check agreed=${r.agreed} (${r.primary.decision})`);
    };
    await runCompare();
  }

  return { renderTwinLab, renderTwinCompare, cleanup };
})();
