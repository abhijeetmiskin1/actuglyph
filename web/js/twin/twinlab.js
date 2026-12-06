/* ActuGlyph Spatial Intelligence & Active Perception Studio — Unified Experiment Workstation UI (Directive 11) */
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
    let viewMode = "3d";
    let measureA = null;
    let activeTab = "constraints"; // constraints | pathforge | robust | viewforge | clearance | motion | experiments
    let lastPathCert = null;
    let motionSteps = [{ type: "execute_world_action", parameters: {} }];

    el.innerHTML = `
      <section class="ag-tab-hero tone-emerald">
        <div>
          <span class="sci-badge sci-feasible" style="margin-bottom:6px;">3D CAD WORKBENCH · DUAL-ENGINE CERTIFIED</span>
          <h1 class="page-title" style="font-size:23px;">Spatial Intelligence &amp; Active Perception Studio</h1>
          <p class="page-subtitle">Unified 3D Twin · Constraint Studio · PathForge 2.0 · Robust Twin · ViewForge Multiview · Motion Composer</p>
        </div>
        <div class="header-actions">
          <select id="tlTpl" class="select" style="width:146px;"><option value="battery_bay">battery_bay</option><option value="motor_cradle">motor_cradle</option><option value="tool_station">tool_station</option><option value="service_assembly">service_assembly</option></select>
          <input id="tlSeed" class="input mono" type="number" value="42" style="width:68px;" aria-label="Seed"/>
          <input id="tlMargin" class="input mono" type="number" step="1" value="6" style="width:60px;" title="Signed margin (mm)" aria-label="Signed margin"/>
          <button class="btn btn-emerald btn-sm" id="tlCreateBtn">Load Twin</button>
          <button class="btn btn-rose btn-sm" id="tlSafetyCheckBtn" title="Run live KinodynamicShield 2.0 + ZeroTrustIntentShield safety check on this twin">CBF + ZeroTrust</button>
          <button class="btn btn-outline btn-sm" id="tlUndoBtn" disabled>Undo</button>
          <button class="btn btn-outline btn-sm" id="tlRedoBtn" disabled>Redo</button>
          <button class="btn btn-violet btn-sm" id="tlExportGltf" disabled>glTF</button>
          <button class="btn btn-cyan btn-sm" id="tlExportGlb" disabled>GLB</button>
          <button class="btn btn-emerald btn-sm" id="tlExportUrdf" disabled title="Export certified ROS 2 / Gazebo / Isaac Sim URDF XML">URDF</button>
          <button class="btn btn-amber btn-sm" id="tlSaveExp" disabled>Save Exp</button>
        </div>
      </section>

      <div id="tlGuidanceBar" class="panel" style="padding:8px 12px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;font-size:12px;">
        <span><strong>Next Recommended Action:</strong> <span id="tlGuidanceTxt">Load a physical twin to begin.</span></span>
        <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
          <span class="sci-badge sci-feasible" id="tlDualVerdictBadge">Dual-Engine: —</span>
          <span class="sci-badge sci-info" id="tlMotionTruthBadge" title="Physical certification status of current motion playback">Motion: Static</span>
          <span class="sci-badge" id="tlSafetyPill" style="display:none;"></span>
          <button class="btn btn-ghost btn-sm" id="tlFocusBtn">Focus Mode</button>
        </div>
      </div>
      <div class="mobile-drawer-bar">
        <button class="btn btn-outline btn-sm" id="tlToggleTreeMob">Components</button>
        <button class="btn btn-outline btn-sm" id="tlToggleInspMob">Inspector</button>
      </div>
      <div class="world-layout" id="tlLayoutGrid">
        <section class="panel tl-mobile-collapsible" id="tlTreePanel">
          <div class="panel-head"><h2 class="panel-title">Component Explorer</h2><button class="btn btn-ghost btn-sm" id="tlShowAll">Show All</button></div>
          <div id="tlTree" style="display:grid;gap:6px;"></div>
          <hr style="border:none;border-top:1px solid var(--border);margin:12px 0;"/>
          <h2 class="panel-title">Display &amp; Section</h2>
          <select id="tlDisplayMode" class="select" style="width:100%;margin-bottom:8px;" aria-label="Display Mode">
            <option value="shaded">Shaded (Mechanical)</option>
            <option value="solid">Solid</option>
            <option value="technical_edges">Technical Edges</option>
            <option value="wireframe">Wireframe</option>
            <option value="xray">X-Ray</option>
          </select>
          <label class="field-label">Exploded View: <span class="mono" id="tlExpVal">0%</span></label>
          <input id="tlExplode" type="range" min="0" max="100" value="0" style="width:100%;"/>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:8px;font-size:12px;">
            <label><input id="tlGrid" type="checkbox" checked/> Grid</label>
            <label><input id="tlLabels" type="checkbox" checked/> 3D Labels</label>
            <label><input id="tlDims" type="checkbox" checked/> Calipers</label>
            <label><input id="tlGoalGhost" type="checkbox" checked/> Goal Ghost</label>
            <label><input id="tlLasers" type="checkbox" checked/> Gap Lasers</label>
            <label><input id="tlCbfRing" type="checkbox" checked/> CBF Ring</label>
          </div>
          <label class="field-label">3D Stage Lighting</label>
          <select id="tlStageMode" class="select" style="width:100%;margin-bottom:6px;" aria-label="3D Stage Mode">
            <option value="blueprint" selected>Obsidian Blueprint (CAD Dark)</option>
            <option value="studio">Studio Light (Clean White)</option>
            <option value="auto">Match App Theme</option>
          </select>
          <label class="field-label">Section Clipping</label>
          <div style="display:flex;gap:6px;">
            <select id="tlClipAxis" class="select" style="width:74px;" aria-label="Clip axis"><option value="none">Off</option><option value="x">X</option><option value="y">Y</option><option value="z">Z</option></select>
            <input id="tlClipVal" type="range" min="-260" max="320" value="320" style="flex:1;" aria-label="Clip position"/>
          </div>
        </section>

        <section class="panel">
          <div class="canvas-toolbar">
            <div style="display:flex;gap:4px;flex-wrap:wrap;">
              <button class="btn btn-outline btn-sm" data-vmode="3d">3D</button>
              <button class="btn btn-outline btn-sm" data-vmode="2d">2D</button>
              <button class="btn btn-outline btn-sm" data-vmode="split">Split</button>
              <button class="btn btn-ghost btn-sm" data-cam="isometric">Iso</button>
              <button class="btn btn-ghost btn-sm" data-cam="top">Top</button>
              <button class="btn btn-ghost btn-sm" data-cam="front">Front</button>
              <button class="btn btn-ghost btn-sm" data-cam="left">Left</button>
              <button class="btn btn-ghost btn-sm" id="tlFitSel">Fit Sel</button>
              <button class="btn btn-ghost btn-sm" id="tlIsolateBtn">Isolate</button>
              <button class="btn btn-ghost btn-sm" id="tlProjBtn">Ortho/Persp</button>
              <button class="btn btn-ghost btn-sm" id="tlZoomIn" title="Zoom in (+)">+</button>
              <button class="btn btn-ghost btn-sm" id="tlZoomOut" title="Zoom out (-)">-</button>
              <button class="btn btn-ghost btn-sm" id="tlAutoOrbit" title="Toggle 360° turntable auto-orbit">Auto-Orbit</button>
              <button class="btn btn-ghost btn-sm" id="tlResetCam" title="Reset 3D camera (R)">Reset</button>
              <button class="btn btn-ghost btn-sm" id="tlSnapPng" title="Save HiDPI 3D PNG snapshot">Snap PNG</button>
              <button class="btn btn-ghost btn-sm" id="tlFull3d" title="Fullscreen 3D viewport">Full 3D</button>
              <button class="btn btn-ghost btn-sm" id="tlBookmarkBtn">Save Cam</button>
            </div>
            <span class="mono muted" id="tlRevBadge" style="font-size:11px;">Rev —</span>
          </div>
          <div id="tlStageWrap">
            <div id="tl3dWrap" class="canvas-stage" style="background:var(--surface-secondary);">
              <canvas id="tlCanvas" width="680" height="420" style="width:100%;height:400px;cursor:grab;"></canvas>
            </div>
            <div id="tl2dWrap" class="canvas-stage" style="display:none;margin-top:8px;">
              <img id="tl2dImg" alt="Canonical 2D public fallback"/>
            </div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:10px;">
            <button class="btn btn-primary btn-sm" id="tlPlay">Play</button>
            <button class="btn btn-secondary btn-sm" id="tlPause">Pause</button>
            <button class="btn btn-outline btn-sm" id="tlStepBack" aria-label="Step backward">-10%</button>
            <button class="btn btn-outline btn-sm" id="tlStepFwd" aria-label="Step forward">+10%</button>
            <button class="btn btn-outline btn-sm" id="tlResetPlay">Restart</button>
            <label style="font-size:11.5px;display:inline-flex;align-items:center;gap:4px;"><input id="tlLoopChk" type="checkbox"/> Loop</label>
            <select id="tlSpeed" class="select" style="width:70px;" aria-label="Playback speed"><option value="0.5">0.5x</option><option value="1" selected>1x</option><option value="2">2x</option></select>
            <input id="tlPlaySlider" type="range" min="0" max="100" value="0" style="flex:1;min-width:100px;" aria-label="Playback scrubber"/>
            <span class="mono muted" id="tlPlayLbl" style="font-size:11px;">t=0.00</span>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:8px;padding-top:8px;border-top:1px solid var(--border);font-size:11.5px;">
            <span class="muted" style="font-weight:600;">Live Clearance Morph:</span>
            <input id="tlMorphSlider" type="range" min="-12" max="16" step="2" value="6" style="flex:1;min-width:110px;" aria-label="Live clearance margin morph"/>
            <span class="mono" id="tlMorphVal" style="min-width:52px;font-weight:700;">+6 mm</span>
            <button class="btn btn-rose btn-sm" id="tlQuickFlip" title="Instantly flip between FEASIBLE (+6 mm) and BLOCKED (-6 mm)">Flip FEAS ⇄ BLKD</button>
            <button class="btn btn-violet btn-sm" id="tlQuickRecolor" title="Apply appearance-only mutation (preserves geometry_hash)">Recolor (Invariant)</button>
          </div>
          <div class="muted" style="font-size:10.5px;margin-top:6px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;">
            <span><strong>3D Controls:</strong> Drag Orbit · Shift+Drag Pan · Scroll Zoom · Dbl-Click Focus · Space Play · R Reset</span>
            <span class="mono" id="tlGeomHashLbl">geom: —</span>
          </div>
        </section>

        <section class="panel tl-mobile-collapsible" id="tlInspPanel">
          <div style="display:flex;gap:4px;flex-wrap:wrap;margin-bottom:10px;">
            <button class="btn btn-outline btn-sm" data-tab="constraints">Constraints</button>
            <button class="btn btn-outline btn-sm" data-tab="pathforge">PathForge</button>
            <button class="btn btn-outline btn-sm" data-tab="robust">Robust</button>
            <button class="btn btn-outline btn-sm" data-tab="viewforge">ViewForge</button>
            <button class="btn btn-outline btn-sm" data-tab="clearance">Clearance</button>
            <button class="btn btn-outline btn-sm" data-tab="motion">Motion</button>
            <button class="btn btn-outline btn-sm" data-tab="discovery">Discovery</button>
            <button class="btn btn-outline btn-sm" data-tab="evidence">Evidence</button>
            <button class="btn btn-outline btn-sm" data-tab="experiments">Exps</button>
          </div>
          <div id="tlTabBody"></div>
        </section>
      </div>`;

    const canvas = document.getElementById("tlCanvas");
    activeViewer = window.AGTwinViewer3D.createViewer(canvas, {
      onSelect: cid => { selectedId = cid; renderTreeAndRightPanel(); },
      onPlayTick: t => {
        const sl = document.getElementById("tlPlaySlider");
        const lb = document.getElementById("tlPlayLbl");
        if (sl) sl.value = Math.round(t * 100);
        if (lb) lb.textContent = `t=${t.toFixed(2)}`;
      },
      onMotionContractChange: mc => {
        const b = document.getElementById("tlMotionTruthBadge");
        if (!b || !mc) return;
        b.textContent = mc.label;
        b.className = "sci-badge " + (
          mc.mode === "VERIFIED_CONTINUOUS_TRAJECTORY" ? "sci-feasible" :
          mc.mode === "COLLISION_WITNESS_PREVIEW" ? "sci-blocked" :
          mc.mode === "VERIFIED_DISCRETE_STATES" ? "sci-uncertain" : "sci-info"
        );
      },
    });
    const treeMobBtn = document.getElementById("tlToggleTreeMob");
    const inspMobBtn = document.getElementById("tlToggleInspMob");
    if (treeMobBtn) treeMobBtn.onclick = () => document.getElementById("tlTreePanel")?.classList.toggle("mobile-collapsed");
    if (inspMobBtn) inspMobBtn.onclick = () => document.getElementById("tlInspPanel")?.classList.toggle("mobile-collapsed");

    function syncViewMode() {
      document.getElementById("tl3dWrap").style.display = viewMode === "2d" ? "none" : "flex";
      document.getElementById("tl2dWrap").style.display = viewMode === "3d" ? "none" : "flex";
      el.querySelectorAll("[data-vmode]").forEach(b => {
        const on = b.dataset.vmode === viewMode;
        b.classList.toggle("btn-primary", on);
        b.classList.toggle("btn-outline", !on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }

    async function renderRightTab() {
      el.querySelectorAll("[data-tab]").forEach(b => {
        const isActive = b.dataset.tab === activeTab;
        b.classList.toggle("btn-primary", isActive);
        b.classList.toggle("btn-outline", !isActive);
        b.setAttribute("aria-pressed", isActive ? "true" : "false");
      });
      const body = document.getElementById("tlTabBody");
      if (!sess) return;
      const twin = sess.twin_scene;

      if (activeTab === "constraints") {
        const comp = twin.components.find(c => c.component_id === selectedId) || twin.components[0];
        if (!comp) return;
        selectedId = comp.component_id;
        body.innerHTML = `
          <div style="margin-bottom:6px;"><strong>${esc(comp.label)}</strong> <span class="mono muted">(${esc(comp.component_id)})</span></div>
          <div style="margin-bottom:6px;"><span class="sci-badge sci-info">${esc(comp.certification_class)}</span> <span class="sci-badge">${comp.movable ? "MOVABLE" : "FIXED"}</span></div>
          <pre class="code-box" style="max-height:125px;">${esc(JSON.stringify({ type: comp.geometry_type, params: comp.geometry_parameters, pose: comp.backend_pose, z_mm: comp.height_interval_mm }, null, 2))}</pre>
          <label class="field-label">Precision Delta (mm)</label>
          <div style="display:flex;gap:6px;margin-bottom:8px;">
            <input id="tlDeltaMm" class="input mono" type="number" step="2" value="-12" style="width:90px;"/>
            <button class="btn btn-primary btn-sm" id="tlEditFlip" style="flex:1;">Apply Verified Edit</button>
          </div>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-outline btn-sm" id="tlMeasureSingle" style="flex:1;">Measure</button>
            <button class="btn btn-outline btn-sm" id="tlMeasurePair" style="flex:1;">${measureA ? `Gap to ${esc(measureA)}` : "Anchor A"}</button>
          </div>
          <div id="tlMeasureOut" class="muted" style="font-size:11.5px;margin-top:8px;"></div>`;

        document.getElementById("tlEditFlip").onclick = async () => {
          const delta = parseFloat(document.getElementById("tlDeltaMm").value) || -12;
          let operator = "resize_opening", parameters = { left_id: "left_wall", right_id: "right_wall", axis: "x", delta_each_mm: delta };
          if (twin.template === "motor_cradle") parameters = { left_id: "bottom_stop", right_id: "top_stop", axis: "y", delta_each_mm: delta };
          if (twin.template === "tool_station") { operator = "change_tool_dimensions"; parameters = { component_id: "wrench", delta_length_mm: -delta }; }
          if (twin.template === "service_assembly") { operator = "shift_blocker"; parameters = { component_id: "bracket_b1", dx_mm: delta * 4, dy_mm: 0 }; }
          try {
            sess = await api(`/v1/twin/scenes/${sess.session_id}/edit`, {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ expected_revision: sess.scene_revision, operator, parameters }),
            });
            activeViewer.loadScene(sess.twin_scene, sess.motion_trace);
            toast(`Committed Rev ${sess.scene_revision} (${sess.twin_scene.verification_summary.independent_decision})`);
            renderTreeAndRightPanel();
          } catch (e) { toast(`Edit rejected: ${e.message}`); }
        };
        document.getElementById("tlMeasureSingle").onclick = async () => {
          const m = await api(`/v1/twin/scenes/${sess.session_id}/measure`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ component_a: comp.component_id }) });
          document.getElementById("tlMeasureOut").innerHTML = `<pre class="code-box">${esc(JSON.stringify(m.dimensions_a, null, 2))}</pre>`;
        };
        document.getElementById("tlMeasurePair").onclick = async () => {
          if (!measureA || measureA === comp.component_id) { measureA = comp.component_id; renderRightTab(); toast(`Anchor A: ${measureA}`); return; }
          const m = await api(`/v1/twin/scenes/${sess.session_id}/measure`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ component_a: measureA, component_b: comp.component_id }) });
          measureA = null;
          document.getElementById("tlMeasureOut").innerHTML = `<pre class="code-box">${esc(JSON.stringify({ center_mm: m.center_distance_mm, planar_gap_mm: m.planar_edge_gap_mm, z_gap_mm: m.vertical_layer_gap_mm }, null, 2))}</pre>`;
        };
      } else if (activeTab === "pathforge") {
        body.innerHTML = `
          <div style="font-size:12px;margin-bottom:8px;">PathForge 2.0 — Certified 3D Search &amp; Route Intelligence</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px;">
            <label class="field-label">Step (mm)<input id="pfStep" class="input mono" type="number" value="20"/></label>
            <label class="field-label">Clearance (mm)<input id="pfClr" class="input mono" type="number" value="2"/></label>
            <label class="field-label">Algorithm<select id="pfAlgo" class="select"><option value="astar">A* (Manhattan)</option><option value="dijkstra">Dijkstra</option></select></label>
            <label class="field-label" style="display:flex;align-items:end;gap:4px;"><input id="pfSimp" type="checkbox" checked/> Simplify</label>
          </div>
          <div style="display:flex;gap:6px;margin-bottom:8px;flex-wrap:wrap;">
            <button class="btn btn-primary btn-sm" id="pfRunBtn" style="flex:1;">Find Path</button>
            <button class="btn btn-secondary btn-sm" id="pfCmpBtn" style="flex:1;">Compare Routes</button>
            <button class="btn btn-outline btn-sm" id="pfClearBtn">Clear</button>
          </div>
          <pre class="code-box" id="pfOut" style="max-height:210px;">${lastPathCert ? esc(JSON.stringify({ status: lastPathCert.optimality_classification, waypoints: lastPathCert.path_positions.length, cost_mm: lastPathCert.total_declared_cost_mm }, null, 2)) : "Run Find Path or Compare Routes."}</pre>`;
        document.getElementById("pfRunBtn").onclick = async () => {
          const r = await api("/v1/twin/pathforge/plan", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ step_mm: parseFloat(document.getElementById("pfStep").value) || 20, clearance_mm: parseFloat(document.getElementById("pfClr").value) || 2, algorithm: document.getElementById("pfAlgo").value, simplify: document.getElementById("pfSimp").checked }),
          });
          lastPathCert = r.certificate;
          activeViewer.setPathOverlay(lastPathCert, true);
          document.getElementById("pfOut").textContent = JSON.stringify({ status: r.certificate.optimality_classification, verified: r.independent_audit.verified, cost_mm: r.certificate.total_declared_cost_mm, turns: r.certificate.turn_count, expanded: r.certificate.expanded_nodes }, null, 2);
          toast(`PathForge: ${r.certificate.optimality_classification}`);
        };
        document.getElementById("pfCmpBtn").onclick = async () => {
          const r = await api("/v1/twin/pathforge/compare-routes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ step_mm: parseFloat(document.getElementById("pfStep").value) || 20, base_clearance_mm: parseFloat(document.getElementById("pfClr").value) || 2, high_clearance_mm: 10.0 }) });
          const rShort = r.routes.find(x => x.objective === "shortest_grid_path")?.certificate;
          const rMax = r.routes.find(x => x.objective === "max_guaranteed_clearance_path")?.certificate;
          activeViewer.setPathOverlay(rShort, false, rMax);
          document.getElementById("pfOut").textContent = JSON.stringify({ non_dominated: r.non_dominated_objectives, max_clearance: r.max_clearance_search, summary: r.routes.map(x => ({ obj: x.objective, cost: x.declared_cost_mm, clr: x.verified_clearance_guarantee_mm, turns: x.turn_count })) }, null, 2);
          toast(`Compared ${r.routes.length} routes`);
        };
        document.getElementById("pfClearBtn").onclick = () => { lastPathCert = null; activeViewer.setPathOverlay(null); document.getElementById("pfOut").textContent = "Cleared."; };
      } else if (activeTab === "robust") {
        body.innerHTML = `
          <div style="font-size:12px;margin-bottom:8px;">Robust Twin — Exact Independent Interval Uncertainty Envelopes</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px;">
            <label class="field-label">Body Dim Tol (±mm)<input id="rbBodyTol" class="input mono" type="number" step="1" value="4"/></label>
            <label class="field-label">Obs Pos Tol (±mm)<input id="rbObsPos" class="input mono" type="number" step="1" value="6"/></label>
          </div>
          <div style="display:flex;gap:6px;margin-bottom:8px;">
            <button class="btn btn-primary btn-sm" id="rbPlanBtn" style="flex:1;">Find Robust Path</button>
            <button class="btn btn-outline btn-sm" id="rbClearBtn">Clear</button>
          </div>
          <pre class="code-box" id="rbOut" style="max-height:210px;">Translucent orange envelopes represent conservative union enclosures (explanatory legend).</pre>`;
        document.getElementById("rbPlanBtn").onclick = async () => {
          const r = await api("/v1/twin/robust/plan", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ moving_dim_tol_mm: parseFloat(document.getElementById("rbBodyTol").value) || 4, obs_pos_tol_mm: parseFloat(document.getElementById("rbObsPos").value) || 6 }),
          });
          activeViewer.setUncertaintyEnvelopes(r.robust_certificate.conservative_envelopes);
          activeViewer.setPathOverlay(r.robust_certificate, false, r.nominal_certificate);
          document.getElementById("rbOut").textContent = JSON.stringify({
            classification: r.robust_certificate.verification_classification,
            independent_verified: r.independent_audit.verified,
            nominal_cost_mm: r.nominal_certificate.total_declared_cost_mm,
            robust_cost_mm: r.robust_certificate.total_declared_cost_mm,
          }, null, 2);
          toast(`Robust Twin: ${r.robust_certificate.verification_classification}`);
        };
        document.getElementById("rbClearBtn").onclick = () => { activeViewer.setUncertaintyEnvelopes([]); activeViewer.setPathOverlay(null); document.getElementById("rbOut").textContent = "Cleared."; };
      } else if (activeTab === "viewforge") {
        body.innerHTML = `
          <div style="font-size:12px;margin-bottom:8px;">ViewForge — Controlled Multiview Active Perception</div>
          <div style="display:flex;gap:6px;margin-bottom:8px;">
            <button class="btn btn-primary btn-sm" id="vfInitBtn" style="flex:1;">Load Ambiguous Top View</button>
            <button class="btn btn-secondary btn-sm" id="vfResolveBtn" style="flex:1;">Request Min View</button>
          </div>
          <div id="vfImgs" style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px;"></div>
          <pre class="code-box" id="vfOut" style="max-height:140px;">Click Load Ambiguous Top View to inspect observational equivalence.</pre>`;
        document.getElementById("vfInitBtn").onclick = async () => {
          const d = await api("/v1/twin/viewforge/demo?seed_idx=0");
          document.getElementById("vfImgs").innerHTML = `
            <div><div class="mono muted" style="font-size:10px;">Initial (top)</div><img src="${d.initial_observation.image_data_url}" style="width:100%;border:1px solid var(--border);"/></div>
            <div><div class="mono muted" style="font-size:10px;">Resolving (${esc(d.min_informative_observation.recommended_view)})</div><img src="${d.resolving_observation_clear.image_data_url}" style="width:100%;border:1px solid var(--border);"/></div>`;
          document.getElementById("vfOut").textContent = JSON.stringify({
            equivalence: d.observational_equivalence,
            min_view: d.min_informative_observation.recommended_view,
            min_cost: d.min_informative_observation.minimum_cost,
          }, null, 2);
          toast(`ViewForge: pixel-identical top view -> ${d.min_informative_observation.recommended_view} resolves`);
        };
        document.getElementById("vfResolveBtn").onclick = () => document.getElementById("vfInitBtn").click();
      } else if (activeTab === "clearance") {
        body.innerHTML = `
          <div style="font-size:12px;margin-bottom:8px;">2D Configuration-Space Feasibility Slice</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px;">
            <label class="field-label">Axis<select id="cfAxis" class="select"><option value="z">Z-slice</option><option value="y">Y-slice</option><option value="x">X-slice</option></select></label>
            <label class="field-label">Slice (mm)<input id="cfVal" class="input mono" type="number" value="10"/></label>
            <label class="field-label">Resolution<input id="cfRes" class="input mono" type="number" min="4" max="32" value="14"/></label>
            <label class="field-label">Clearance<input id="cfClr" class="input mono" type="number" value="2"/></label>
          </div>
          <div style="display:flex;gap:6px;margin-bottom:8px;">
            <button class="btn btn-primary btn-sm" id="cfRunBtn" style="flex:1;">Compute Slice</button>
            <button class="btn btn-outline btn-sm" id="cfClearBtn">Hide</button>
          </div>
          <pre class="code-box" id="cfOut" style="max-height:200px;">Click Compute Slice to project C-space onto the 3D viewer.</pre>`;
        document.getElementById("cfRunBtn").onclick = async () => {
          const s = await api("/v1/twin/clearance-field", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ slice_axis: document.getElementById("cfAxis").value, slice_value_mm: parseFloat(document.getElementById("cfVal").value) || 0, resolution: parseInt(document.getElementById("cfRes").value, 10) || 14, clearance_mm: parseFloat(document.getElementById("cfClr").value) || 2 }) });
          activeViewer.setClearanceSlice(s);
          document.getElementById("cfOut").textContent = JSON.stringify({ axis: s.slice_axis, feasible: s.feasible_samples, blocked: s.blocked_samples, exact_regions: s.forbidden_regions.length }, null, 2);
          toast(`Clearance Field: ${s.feasible_samples}/${s.total_samples} feasible`);
        };
        document.getElementById("cfClearBtn").onclick = () => { activeViewer.setClearanceSlice(null); document.getElementById("cfOut").textContent = "Hidden."; };
      } else if (activeTab === "motion") {
        body.innerHTML = `
          <div style="font-size:12px;margin-bottom:8px;">Sequential Action Composer &amp; Physical Event Inspector</div>
          <div style="display:flex;gap:6px;margin-bottom:8px;">
            <button class="btn btn-outline btn-sm" id="mcAddGoal">+ Goal Action</button>
            <button class="btn btn-primary btn-sm" id="mcValidateBtn" style="flex:1;">Validate Sequence</button>
          </div>
          <pre class="code-box" id="mcOut" style="max-height:220px;">${esc(JSON.stringify(motionSteps, null, 2))}</pre>`;
        document.getElementById("mcAddGoal").onclick = () => { motionSteps.push({ type: "execute_world_action", parameters: {} }); renderRightTab(); };
        document.getElementById("mcValidateBtn").onclick = async () => {
          const res = await api(`/v1/twin/scenes/${sess.session_id}/compose`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ steps: motionSteps }) });
          document.getElementById("mcOut").textContent = JSON.stringify({ all_valid: res.all_valid, goal_reached: res.goal_reached, events: res.events }, null, 2);
          toast(res.all_valid ? "Sequence verified!" : "Sequence halted on failure");
        };
      } else if (activeTab === "discovery") {
        body.innerHTML = `
          <div style="font-size:12px;margin-bottom:8px;">Autonomous Research Control — Autopilot · Frontier · Mutation Timeline · 2D Boundary</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px;">
            <select id="dcWeakness" class="select" aria-label="Weakness target"><option value="clearance_boundary">Clearance Boundary</option><option value="appearance_sensitivity">Appearance Sensitivity</option><option value="spatial_planning_detour">Spatial Detour</option></select>
            <select id="dcPart" class="select" aria-label="Target partition"><option value="DISCOVERY">DISCOVERY</option><option value="CONFIRMATION">CONFIRMATION</option></select>
          </div>
          <div style="display:flex;gap:4px;margin-bottom:6px;flex-wrap:wrap;">
            <button class="btn btn-primary btn-sm" id="dcAutopilotBtn">Run Autopilot</button>
            <button class="btn btn-secondary btn-sm" id="dcSynthBtn">Synthesize</button>
            <button class="btn btn-outline btn-sm" id="dcFpBtn">Fingerprints</button>
            <button class="btn btn-outline btn-sm" id="dcMutChainBtn">Mutation Chain</button>
            <button class="btn btn-outline btn-sm" id="dcMap2dBtn">2D Boundary</button>
            <button class="btn btn-outline btn-sm" id="dcIntGraphBtn">Intervention Graph</button>
            <button class="btn btn-outline btn-sm" id="dcRefine2dBtn">Adaptive 2D</button>
            <button class="btn btn-outline btn-sm" id="dcIntProofBtn">InteractionProof</button>
            <button class="btn btn-outline btn-sm" id="dcMotion2Btn">MotionSpace 2.0</button>
          </div>
          <div style="display:flex;gap:4px;margin-bottom:8px;">
            <button class="btn btn-ghost btn-sm" id="dcPauseBtn" disabled>Pause</button>
            <button class="btn btn-ghost btn-sm" id="dcResumeBtn" disabled>Resume</button>
            <button class="btn btn-ghost btn-sm" id="dcCancelBtn" disabled>Cancel</button>
          </div>
          <div id="dcVisual" style="margin-bottom:6px;"></div>
          <pre class="code-box" id="dcOut" style="max-height:170px;">Run Discovery Autopilot, compose verified mutation chains, explore 2D boundaries, or load archived pilot fingerprints.</pre>`;
        let activeCampId = null;
        const enableLifecycle = cid => {
          activeCampId = cid;
          ["dcPauseBtn", "dcResumeBtn", "dcCancelBtn"].forEach(id => { const b = document.getElementById(id); if (b) b.disabled = !cid; });
        };
        const callLifecycle = async action => {
          if (!activeCampId) return;
          try {
            const st = await api(`/v1/twin/campaigns/${activeCampId}/lifecycle`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action }) });
            document.getElementById("dcOut").textContent = JSON.stringify(st, null, 2);
            toast(`Campaign ${activeCampId}: ${st.campaign_status}`);
          } catch (e) { toast(`Lifecycle error: ${e.message}`); }
        };
        document.getElementById("dcPauseBtn").onclick = () => callLifecycle("pause");
        document.getElementById("dcResumeBtn").onclick = () => callLifecycle("resume");
        document.getElementById("dcCancelBtn").onclick = () => callLifecycle("cancel");
        document.getElementById("dcAutopilotBtn").onclick = async () => {
          try {
            const r = await api("/v1/twin/autopilot/run", {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ spec: { name: "TwinLab Autopilot", weakness_type: document.getElementById("dcWeakness").value, partition: document.getElementById("dcPart").value, request_budget: 12, generation_count: 4, margin_mm: 4.0 } }),
            });
            enableLifecycle(r.campaign_id);
            document.getElementById("dcOut").textContent = JSON.stringify(r, null, 2);
            toast(`Autopilot: ${r.autopilot_status}`);
          } catch (e) { toast(`Autopilot error: ${e.message}`); }
        };
        document.getElementById("dcFpBtn").onclick = async () => {
          const fp = await api("/v1/twin/campaigns/fingerprints");
          document.getElementById("dcOut").textContent = JSON.stringify({ evidence_type: fp.evidence_type, valid_failures: fp.valid_reasoning_failures, transport_429_excluded: fp.transport_failures_excluded_from_reasoning, fingerprints: fp.fingerprints }, null, 2);
          toast(`Loaded ${fp.fingerprints.length} failure fingerprint groups`);
        };
        document.getElementById("dcSynthBtn").onclick = async () => {
          const camp = await api("/v1/twin/campaigns", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: "Studio Discovery Run", request_budget: 24, generation_limit: 6 }) });
          enableLifecycle(camp.campaign_id);
          const syn = await api(`/v1/twin/campaigns/${camp.campaign_id}/synthesize`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ weakness_type: document.getElementById("dcWeakness").value, partition: document.getElementById("dcPart").value, count: 4 }) });
          document.getElementById("dcOut").textContent = JSON.stringify({ campaign_id: camp.campaign_id, partition: syn.partition, accepted: syn.accepted_count, isolated: syn.partition_isolation.isolated }, null, 2);
          toast(`Synthesized ${syn.accepted_count} verified tasks (${syn.partition})`);
        };
        document.getElementById("dcMutChainBtn").onclick = async () => {
          const mc = await api("/v1/twin/mutations/compose", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ template: twin.template === "service_assembly" ? "battery_bay" : twin.template, seed: 42, target_margin_mm: 6.0, mutations: [{ operator: "recolor", parameters: { palette_index: 2 } }, { operator: "resize_opening", parameters: { left_id: "left_wall", right_id: "right_wall", axis: "x", delta_each_mm: -12.0 } }] }),
          });
          document.getElementById("dcOut").textContent = JSON.stringify({ initial: mc.initial_decision, final: mc.final_decision, flipped: mc.net_answer_flipped, lineage: mc.lineage.map(s => ({ step: s.step, op: s.operator, dec: s.decision, dna: s.scene_dna })) }, null, 2);
          toast(`Mutation chain verified (${mc.steps_applied} steps, flipped=${mc.net_answer_flipped})`);
        };
        document.getElementById("dcMap2dBtn").onclick = async () => {
          const bm = await api("/v1/twin/boundary/map-2d", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ template: twin.template === "service_assembly" ? "battery_bay" : twin.template, seed: 42, margins_mm: [-6.0, -2.0, 2.0, 6.0], shift_dx_mm: [-2.0, 0.0, 2.0] }),
          });
          document.getElementById("dcOut").textContent = JSON.stringify({ grid: bm.grid_shape, summary: bm.sampled_physical_summary, model_boundary: bm.empirical_model_boundary, scope_note: bm.scope_note }, null, 2);
          toast(`2D Boundary Map: ${bm.sampled_physical_summary.feasible} feasible / ${bm.sampled_physical_summary.blocked} blocked`);
        };
        document.getElementById("dcIntGraphBtn").onclick = async () => {
          const ig = await api("/v1/twin/interventions/graph", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ template: twin.template === "service_assembly" ? "battery_bay" : twin.template, seed: 42, target_margin_mm: -6.0 }) });
          const viz = document.getElementById("dcVisual");
          const nRows = ig.nodes.map((n, idx) => {
            const y = 18 + idx * 24;
            const col = n.decision === "FEASIBLE" ? "#16a34a" : "#dc2626";
            return `<line x1="46" y1="60" x2="120" y2="${y}" stroke="${col}" stroke-width="1.5"/><circle cx="124" cy="${y}" r="5" fill="${col}"/><text x="134" y="${y + 4}" font-size="10" fill="currentColor">${esc(n.node_id)} (${esc(n.decision)})</text>`;
          }).join("");
          viz.innerHTML = `<svg viewBox="0 0 360 ${Math.max(90, ig.nodes.length * 24 + 20)}" style="width:100%;height:auto;border:1px solid var(--border);border-radius:6px;background:var(--surface-secondary);" role="img" aria-label="Constraint Intervention Graph"><circle cx="36" cy="60" r="10" fill="#dc2626"/><text x="12" y="82" font-size="9" fill="currentColor">Root</text>${nRows}</svg>`;
          document.getElementById("dcOut").textContent = JSON.stringify({ sufficient_singles: ig.sufficient_single_interventions, pair_sufficient: ig.interacting_pair_sufficient, scope: ig.minimality_scope_note }, null, 2);
          toast(`Intervention Graph: ${ig.sufficient_single_interventions.length} single / pair=${ig.interacting_pair_sufficient}`);
        };
        document.getElementById("dcRefine2dBtn").onclick = async () => {
          const rf = await api("/v1/twin/boundary/refine-2d", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ template: twin.template === "service_assembly" ? "battery_bay" : twin.template, seed: 42, max_samples: 25 }) });
          const viz = document.getElementById("dcVisual");
          const dots = (rf.samples || []).map(pt => {
            const cx = 24 + ((Number(pt.margin_mm) + 8) / 16) * 260;
            const cy = 96 - ((Number(pt.shift_dx_mm) + 4) / 8) * 76;
            if (!Number.isFinite(cx) || !Number.isFinite(cy)) return "";
            const fill = pt.decision === "FEASIBLE" ? "#16a34a" : (pt.decision === "UNRESOLVED" ? "#d97706" : "#dc2626");
            return `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="4.5" fill="${fill}" stroke="#fff" stroke-width="1"><title>margin=${pt.margin_mm}mm, shift=${pt.shift_dx_mm}mm -> ${esc(pt.decision)}</title></circle>`;
          }).join("");
          viz.innerHTML = `<svg viewBox="0 0 310 116" style="width:100%;height:auto;border:1px solid var(--border);border-radius:6px;background:var(--surface-secondary);" role="img" aria-label="Adaptive 2D Boundary Map"><rect x="24" y="16" width="260" height="80" fill="none" stroke="var(--border)"/>${dots}<text x="24" y="110" font-size="9" fill="currentColor">margin -8..+8mm (green=feasible, red=blocked)</text></svg>`;
          viz.querySelectorAll("circle").forEach((c, idx) => {
            c.style.cursor = "pointer";
            c.onclick = () => {
              const pt = (rf.samples || [])[idx];
              if (pt) document.getElementById("dcOut").textContent = JSON.stringify({ selected_boundary_sample: pt, scope_note: rf.scope_note }, null, 2);
            };
          });
          document.getElementById("dcOut").textContent = JSON.stringify({ total_samples: rf.total_samples_evaluated, refined_cells: rf.refined_transition_cells, feasible: rf.feasible_samples, blocked: rf.blocked_samples, scope_note: rf.scope_note }, null, 2);
          toast(`Adaptive 2D refined ${rf.refined_transition_cells} transition cells (${rf.total_samples_evaluated} samples)`);
        };
        document.getElementById("dcIntProofBtn").onclick = async () => {
          const ip = await api("/v1/twin/interaction-proof?seed=50007&wrench_blocked=true", { method: "POST" });
          document.getElementById("dcOut").textContent = JSON.stringify(ip, null, 2);
          toast(`InteractionProof: ${ip.classification}`);
        };
        document.getElementById("dcMotion2Btn").onclick = async () => {
          const mp = await api("/v1/twin/motionspace/plan", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
          document.getElementById("dcOut").textContent = JSON.stringify({ status: mp.certificate.status, rotation_steps: mp.certificate.rotation_steps, audit_verified: mp.independent_audit.verified, scope_note: mp.certificate.scope_note }, null, 2);
          toast(`MotionSpace 2.0: ${mp.certificate.status} (rotations=${mp.certificate.rotation_steps})`);
        };
      } else if (activeTab === "evidence") {
        const rec = await api("/v1/twin/evidence/recorded-failure");
        body.innerHTML = `
          <div style="font-size:12px;margin-bottom:6px;"><span class="sci-badge sci-info">${esc(rec.evidence_type || "RECORDED_REAL_INFERENCE")}</span> Evidence Graph 2.0 · BlindShield · Compositional · Forensics</div>
          <div style="display:flex;gap:4px;margin-bottom:8px;flex-wrap:wrap;">
            <button class="btn btn-primary btn-sm" id="evCapsuleBtn">Export &amp; Verify Capsule</button>
            <button class="btn btn-secondary btn-sm" id="evAtlasBtn">Intelligence Atlas</button>
            <button class="btn btn-outline btn-sm" id="evRegCreateBtn">+ Regression Case</button>
            <button class="btn btn-outline btn-sm" id="evGraphBtn">Evidence Graph 2.0</button>
            <button class="btn btn-outline btn-sm" id="evCompBtn">Compositional Bench</button>
            <button class="btn btn-outline btn-sm" id="evBlindBtn">BlindShield Audit</button>
            <button class="btn btn-outline btn-sm" id="evForensicsBtn">Human Forensics</button>
            <button class="btn btn-primary btn-sm" id="evPacerDemoBtn">PACER 2.0 Guided Demo</button>
            <button class="btn btn-outline btn-sm" id="evExportBundle">Bundle</button>
          </div>
          <div id="evPacerCard" style="margin-bottom:6px;"></div>
          <pre class="code-box" id="evOut" style="max-height:190px;">${esc(JSON.stringify(rec.available ? { source: rec.source_file, note: rec.note, task_id: rec.data?.task_id, reduction: rec.data?.counterforge?.complexity_reduction } : rec, null, 2))}</pre>`;
        document.getElementById("evCapsuleBtn").onclick = async () => {
          const cap = await api("/v1/twin/capsules/export", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ template: twin.template === "service_assembly" ? "battery_bay" : twin.template, seed: 42, target_margin_mm: 6.0 }) });
          const ver = await api("/v1/twin/capsules/verify", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cap) });
          document.getElementById("evOut").textContent = JSON.stringify({ capsule_version: cap.capsule_version, verification: ver }, null, 2);
          toast(`Research Capsule 2.0 verified=${ver.verified}`);
        };
        document.getElementById("evAtlasBtn").onclick = async () => {
          const atlas = await api("/v1/twin/atlas");
          document.getElementById("evOut").textContent = JSON.stringify({ ci_method: atlas.ci_method, pilot: atlas.historical_pilot_summary, dimensions: atlas.dimensions }, null, 2);
          toast(`Loaded Intelligence Atlas (${atlas.dimensions.length} dimensions)`);
        };
        document.getElementById("evRegCreateBtn").onclick = async () => {
          const reg = await api("/v1/twin/regressions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ template: twin.template === "service_assembly" ? "battery_bay" : twin.template, seed: 42, target_margin_mm: 6.0, failure_signature: "clearance_misunderstanding", original_model_answer: "B" }) });
          document.getElementById("evOut").textContent = JSON.stringify({ regression_id: reg.regression_id, partition: reg.partition, required_decision: reg.required_physical_decision, scene_dna: reg.scene_dna }, null, 2);
          toast(`Created regression case ${reg.regression_id}`);
        };
        document.getElementById("evGraphBtn").onclick = async () => {
          const eg = await api("/v1/twin/evidence/graph");
          document.getElementById("evOut").textContent = JSON.stringify({
            nodes: eg.node_count,
            edges: eg.edge_count,
            all_resolved: eg.all_links_resolved,
            all_semantically_valid: eg.all_semantically_valid,
            artifacts: eg.nodes.map(n => ({ id: n.id || n.node_id, relpath: n.relpath, semantic_valid: n.semantic_valid, sha256_prefix: (n.sha256 || "").slice(0, 12) })),
          }, null, 2);
          toast(`Evidence Graph 2.0: ${eg.node_count} verified (semantic=${eg.all_semantically_valid})`);
        };
        document.getElementById("evCompBtn").onclick = async () => {
          const cb = await api("/v1/twin/compositional-benchmark");
          document.getElementById("evOut").textContent = JSON.stringify(cb, null, 2);
          toast(`Compositional Benchmark valid=${cb.valid} (${cb.manifest?.accepted_tasks ?? 0} tasks)`);
        };
        document.getElementById("evBlindBtn").onclick = async () => {
          const bs = await api("/v1/twin/blindshield/audit", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ task_id: "mv-clear-001", question: "Can the target move clear?", answer_options: [{ id: "A", text: "Yes" }, { id: "B", text: "No" }], reference_answer: "A", witness: "private" }),
          });
          document.getElementById("evOut").textContent = JSON.stringify(bs, null, 2);
          toast(`BlindShield clean=${bs.audit?.clean} (${bs.projected_public_payload?.public_task_id})`);
        };
        document.getElementById("evForensicsBtn").onclick = async () => {
          const hf = await api("/v1/twin/forensics/human-audit");
          document.getElementById("evOut").textContent = JSON.stringify(hf, null, 2);
          toast(`Human Forensics: ${hf.primary_root_cause_classification}`);
        };
        document.getElementById("evPacerDemoBtn").onclick = async () => {
          const pd = await api(`/v1/twin/pacer/demo?template=${encodeURIComponent(twin.template === "service_assembly" ? "battery_bay" : twin.template)}&seed=42`, { method: "POST" });
          const layers = pd.independent_verification.layers || {};
          const badges = Object.entries(layers).map(([k, v]) => {
            const cls = v === true ? "sci-feasible" : (v === false ? "sci-blocked" : "sci-info");
            return `<span class="sci-badge ${cls}" style="font-size:10px;">${esc(k)}: ${esc(String(v))}</span>`;
          }).join(" ");
          const card = document.getElementById("evPacerCard");
          if (card) card.innerHTML = `<div class="panel" style="padding:8px;font-size:11px;"><strong>PACER 2.0 Layered Certificate (${esc(pd.certificate.evidence_tier)})</strong><div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;">${badges}</div></div>`;
          document.getElementById("evOut").textContent = JSON.stringify({
            evidence_tier: pd.certificate.evidence_tier,
            certificate_verified: pd.independent_verification.verified,
            failure_signature: pd.certificate.failure_signature,
            reduction: pd.certificate.proof_constrained_reduction,
            strategies: pd.adaptive_search_comparison.strategies,
          }, null, 2);
          toast(`PACER 2.0 verified=${pd.independent_verification.verified} (${pd.certificate.evidence_tier})`);
        };
        document.getElementById("evExportBundle").onclick = async () => {
          const b = await api(`/v1/twin/scenes/${sess.session_id}/export/experiment-bundle`);
          const blob = new Blob([JSON.stringify(b, null, 2)], { type: "application/json" });
          const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${sess.twin_scene.scene_id}-bundle.json`; a.click();
          toast("Exported separated public + evaluator experiment bundle");
        };
      } else if (activeTab === "experiments") {
        const data = await api("/v1/twin/experiments");
        const exps = data.experiments || [];
        body.innerHTML = exps.length
          ? exps.slice(0, 8).map(x => `<div class="choice-card" style="padding:8px;margin-bottom:6px;font-size:12px;"><strong>${esc(x.name)}</strong><div class="mono muted">${esc(x.experiment_id)} · Rev ${x.scene_revision} · ${esc(x.verification_status)}</div></div>`).join("")
          : `<div class="muted" style="font-size:12px;">No saved experiments yet. Click Save Exp in the toolbar.</div>`;
      }
    }

    function renderTreeAndRightPanel() {
      if (!sess) return;
      const twin = sess.twin_scene;
      const dec = twin.verification_summary.independent_decision || "—";
      const isFeas = dec === "FEASIBLE";
      document.getElementById("tlRevBadge").textContent = `Rev ${sess.scene_revision} · ${twin.verification_status} (${dec})`;
      const dv = document.getElementById("tlDualVerdictBadge");
      if (dv) {
        dv.textContent = `Dual-Engine: ${dec}${twin.verification_summary.agreed ? " (AGREED)" : ""}`;
        dv.className = `sci-badge ${isFeas ? "sci-feasible" : "sci-blocked"}`;
      }
      const gh = document.getElementById("tlGeomHashLbl");
      if (gh) gh.textContent = `geom: ${String(twin.geometry_hash || twin.scene_id || "—").slice(0, 14)}… · ${twin.components.length} parts`;
      document.getElementById("tlUndoBtn").disabled = !sess.can_undo;
      document.getElementById("tlRedoBtn").disabled = !sess.can_redo;
      document.getElementById("tlExportGltf").disabled = false;
      document.getElementById("tlExportGlb").disabled = false;
      document.getElementById("tlExportUrdf").disabled = false;
      document.getElementById("tlSaveExp").disabled = false;
      document.getElementById("tl2dImg").src = sess.fallback_2d_data_url;

      const tree = document.getElementById("tlTree");
      tree.innerHTML = twin.components.map(c => `
        <div style="display:flex;gap:4px;">
          <button class="choice-card ${selectedId === c.component_id ? "selected" : ""}" data-cid="${esc(c.component_id)}" style="flex:1;padding:6px 8px;font-size:12px;">
            <span><strong>${esc(c.label)}</strong> <span class="muted mono">(${esc(c.role)})</span></span>
          </button>
          <button class="btn btn-ghost btn-sm" data-hide="${esc(c.component_id)}" aria-label="Toggle visibility">👁</button>
        </div>`).join("");
      tree.querySelectorAll("[data-cid]").forEach(b => b.onclick = () => { selectedId = b.dataset.cid; activeViewer.select(selectedId); renderTreeAndRightPanel(); });
      tree.querySelectorAll("[data-hide]").forEach(b => b.onclick = () => { activeViewer.toggleHide(b.dataset.hide); });
      renderRightTab();
    }

    async function loadNewTwin() {
      const mVal = parseFloat(document.getElementById("tlMargin").value);
      const safeM = Number.isFinite(mVal) ? mVal : 6.0;
      const ms = document.getElementById("tlMorphSlider");
      const ml = document.getElementById("tlMorphVal");
      if (ms) ms.value = String(Math.max(-12, Math.min(16, safeM)));
      if (ml) ml.textContent = `${safeM >= 0 ? "+" : ""}${safeM} mm`;
      sess = await api("/v1/twin/scenes", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ template: document.getElementById("tlTpl").value, seed: parseInt(document.getElementById("tlSeed").value, 10) || 42, target_margin_mm: safeM }),
      });
      selectedId = sess.twin_scene.components[0]?.component_id || null;
      activeViewer.loadScene(sess.twin_scene, sess.motion_trace);
      renderTreeAndRightPanel();
      syncViewMode();
      try {
        const gd = await api("/v1/twin/guidance", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ has_world: true, verification_status: sess.twin_scene.verification_status, direct_decision: sess.twin_scene.verification_summary.independent_decision || "UNKNOWN", has_verified_path: Boolean(lastPathCert) }) });
        const gt = document.getElementById("tlGuidanceTxt");
        if (gt) gt.textContent = `${gd.action_label} — ${gd.reason}`;
      } catch (_) {}
    }

    document.getElementById("tlCreateBtn").onclick = loadNewTwin;
    document.getElementById("tlSafetyCheckBtn").onclick = async () => {
      const pill = document.getElementById("tlSafetyPill");
      const rawM = parseFloat(document.getElementById("tlMargin").value);
      const clrMm = Math.max(10, Number.isFinite(rawM) ? (rawM > 0 ? rawM * 10 : 12) : 60);
      try {
        const [kd, zt] = await Promise.all([
          api("/v1/twin/kinodynamic/certify-chunk", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ initial_clearance_mm: clrMm, proposed_velocities_mps: [0.65, 0.55, 0.45], vla_latency_ms: 100, approach_angle_deg: 35, multi_frame_fusion_gain: 1.5, effective_mass_kg: 6.0 }) }),
          api("/v1/twin/zerotrust/evaluate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ authorized_target_id: "battery_pack", proposed_target_id: "battery_pack", authorized_direction_deg: 0.0, proposed_direction_deg: 6.0, in_scene_ocr_texts: ["SLOT A · MAX 5 KG"], proposed_velocities_mps: [0.22, 0.20, 0.18], initial_clearance_mm: Math.max(80, clrMm) }) }),
        ]);
        if (pill) {
          pill.style.display = "inline-flex";
          pill.className = "sci-badge sci-feasible";
          pill.textContent = `CBF: ${kd.productivity_metrics.retained_progress_pct}% safe · ZeroTrust: ${zt.v30_zerotrust_verdict}`;
        }
        toast(`Live Safety Check: CBF ${kd.v22_kinodynamic_verdict} (${kd.productivity_metrics.retained_progress_pct}% motion) · ZeroTrust ${zt.v30_zerotrust_verdict}`);
      } catch (e) { toast(`Safety check error: ${e.message}`); }
    };
    document.getElementById("tlUndoBtn").onclick = async () => { sess = await api(`/v1/twin/scenes/${sess.session_id}/undo`, { method: "POST" }); activeViewer.loadScene(sess.twin_scene, sess.motion_trace); renderTreeAndRightPanel(); };
    document.getElementById("tlRedoBtn").onclick = async () => { sess = await api(`/v1/twin/scenes/${sess.session_id}/redo`, { method: "POST" }); activeViewer.loadScene(sess.twin_scene, sess.motion_trace); renderTreeAndRightPanel(); };
    document.getElementById("tlShowAll").onclick = () => activeViewer.restoreVisibility();
    document.getElementById("tlDisplayMode").onchange = e => activeViewer.setDisplayMode(e.target.value);
    document.getElementById("tlExplode").oninput = e => { document.getElementById("tlExpVal").textContent = `${e.target.value}%`; activeViewer.setExplode(parseInt(e.target.value, 10) / 100); };
    document.getElementById("tlGrid").onchange = e => activeViewer.setGrid(e.target.checked);
    document.getElementById("tlLabels").onchange = e => activeViewer.setShowLabels(e.target.checked);
    document.getElementById("tlDims").onchange = e => activeViewer.setShowDimensions(e.target.checked);
    document.getElementById("tlGoalGhost").onchange = e => activeViewer.setShowGoalGhost(e.target.checked);
    document.getElementById("tlLasers").onchange = e => activeViewer.setShowClearanceLasers(e.target.checked);
    document.getElementById("tlCbfRing").onchange = e => activeViewer.setShowCbfEnvelope(e.target.checked);
    document.getElementById("tlStageMode").onchange = e => { activeViewer.setStageMode(e.target.value); toast(`3D Stage: ${e.target.value}`); };
    document.getElementById("tlZoomIn").onclick = () => activeViewer.zoomBy(-36);
    document.getElementById("tlZoomOut").onclick = () => activeViewer.zoomBy(36);
    document.getElementById("tlFull3d").onclick = () => {
      const wrap = document.getElementById("tl3dWrap");
      if (!document.fullscreenElement) wrap?.requestFullscreen?.();
      else document.exitFullscreen?.();
    };
    const morphSl = document.getElementById("tlMorphSlider");
    const morphLbl = document.getElementById("tlMorphVal");
    morphSl.oninput = () => {
      const v = parseFloat(morphSl.value);
      morphLbl.textContent = `${v >= 0 ? "+" : ""}${v} mm`;
    };
    morphSl.onchange = async () => {
      const v = parseFloat(morphSl.value);
      document.getElementById("tlMargin").value = String(v);
      await loadNewTwin();
      toast(`Morphed twin to ${v >= 0 ? "+" : ""}${v} mm (${sess?.twin_scene?.verification_summary?.independent_decision || "—"})`);
    };
    document.getElementById("tlQuickFlip").onclick = async () => {
      const cur = parseFloat(document.getElementById("tlMargin").value) || 6;
      const next = cur >= 0 ? -6 : 6;
      document.getElementById("tlMargin").value = String(next);
      morphSl.value = String(next);
      morphLbl.textContent = `${next >= 0 ? "+" : ""}${next} mm`;
      await loadNewTwin();
      toast(`Flipped to ${next >= 0 ? "+" : ""}${next} mm → ${sess?.twin_scene?.verification_summary?.independent_decision || "—"}`);
    };
    let recIdx = 1;
    document.getElementById("tlQuickRecolor").onclick = async () => {
      if (!sess) return;
      recIdx = (recIdx % 3) + 1;
      try {
        sess = await api(`/v1/twin/scenes/${sess.session_id}/edit`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ expected_revision: sess.scene_revision, operator: "recolor", parameters: { palette_index: recIdx } }),
        });
        activeViewer.loadScene(sess.twin_scene, sess.motion_trace);
        renderTreeAndRightPanel();
        toast(`Appearance mutation applied (geometry_hash preserved · Rev ${sess.scene_revision})`);
      } catch (e) { toast(`Recolor note: ${e.message}`); }
    };
    const applyClip = () => activeViewer.setClip(document.getElementById("tlClipAxis").value, document.getElementById("tlClipVal").value);
    document.getElementById("tlClipAxis").onchange = applyClip;
    document.getElementById("tlClipVal").oninput = applyClip;
    el.querySelectorAll("[data-vmode]").forEach(b => b.onclick = () => { viewMode = b.dataset.vmode; syncViewMode(); });
    el.querySelectorAll("[data-cam]").forEach(b => b.onclick = () => activeViewer.setCameraPreset(b.dataset.cam));
    el.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { activeTab = b.dataset.tab; renderRightTab(); });
    document.getElementById("tlFitSel").onclick = () => activeViewer.fitSelected();
    document.getElementById("tlIsolateBtn").onclick = () => activeViewer.isolateSelected();
    let autoOrbitOn = false;
    document.getElementById("tlAutoOrbit").onclick = e => {
      autoOrbitOn = !autoOrbitOn;
      activeViewer.setAutoOrbit(autoOrbitOn);
      e.currentTarget.classList.toggle("btn-primary", autoOrbitOn);
      e.currentTarget.classList.toggle("btn-ghost", !autoOrbitOn);
      toast(autoOrbitOn ? "360° Turntable Auto-Orbit ON" : "Auto-Orbit paused");
    };
    document.getElementById("tlResetCam").onclick = () => { activeViewer.resetCamera(); toast("Camera reset to default isometric"); };
    document.getElementById("tlSnapPng").onclick = () => {
      const url = activeViewer.captureSnapshotDataUrl();
      const a = document.createElement("a"); a.href = url; a.download = `${sess?.twin_scene?.scene_id || "twinlab"}-3d.png`; a.click();
      toast("Saved HiDPI 3D CAD snapshot PNG");
    };
    let focusMode = false;
    document.getElementById("tlFocusBtn").onclick = () => {
      focusMode = !focusMode;
      const g = document.getElementById("tlLayoutGrid");
      if (g) g.style.gridTemplateColumns = focusMode ? "1fr" : "";
      toast(focusMode ? "Focus Mode enabled" : "Restored standard workstation layout");
    };
    document.getElementById("tlBookmarkBtn").onclick = () => { activeViewer.saveBookmark("quick"); toast("Saved camera bookmark"); };
    let isOrtho = false;
    document.getElementById("tlProjBtn").onclick = () => { isOrtho = !isOrtho; activeViewer.setProjection(isOrtho ? "orthographic" : "perspective"); toast(`Projection: ${isOrtho ? "Orthographic" : "Perspective"}`); };
    const stepTimeline = delta => {
      activeViewer.pause();
      const slider = document.getElementById("tlPlaySlider");
      const nextPct = Math.max(0, Math.min(100, (parseInt(slider.value, 10) || 0) + delta));
      slider.value = nextPct;
      const t = nextPct / 100;
      activeViewer.setPlayT(t);
      document.getElementById("tlPlayLbl").textContent = `t=${t.toFixed(2)}`;
    };
    document.getElementById("tlPlay").onclick = () => activeViewer.play(parseFloat(document.getElementById("tlSpeed").value) || 1.0, Boolean(document.getElementById("tlLoopChk")?.checked));
    document.getElementById("tlPause").onclick = () => activeViewer.pause();
    document.getElementById("tlStepBack").onclick = () => stepTimeline(-10);
    document.getElementById("tlStepFwd").onclick = () => stepTimeline(10);
    document.getElementById("tlResetPlay").onclick = () => { activeViewer.pause(); activeViewer.setPlayT(0); document.getElementById("tlPlaySlider").value = 0; document.getElementById("tlPlayLbl").textContent = "t=0.00"; };
    document.getElementById("tlPlaySlider").oninput = e => { activeViewer.pause(); const t = parseInt(e.target.value, 10) / 100; activeViewer.setPlayT(t); document.getElementById("tlPlayLbl").textContent = `t=${t.toFixed(2)}`; };
    document.getElementById("tlExportGltf").onclick = async () => {
      const exp = await api(`/v1/twin/scenes/${sess.session_id}/export/gltf`);
      const blob = new Blob([JSON.stringify(exp.gltf, null, 2)], { type: "model/gltf+json" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${sess.twin_scene.scene_id}.gltf`; a.click();
      toast(`Exported glTF 2.0 (meters, valid=${exp.sidecar_manifest.structural_validation.valid})`);
    };
    document.getElementById("tlExportGlb").onclick = async () => {
      const exp = await api(`/v1/twin/scenes/${sess.session_id}/export/glb`);
      const bin = Uint8Array.from(atob(exp.glb_base64), c => c.charCodeAt(0));
      const blob = new Blob([bin], { type: "model/gltf-binary" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${sess.twin_scene.scene_id}.glb`; a.click();
      toast(`Exported GLB 2.0 (${exp.sidecar_manifest.glb_byte_length} bytes)`);
    };
    document.getElementById("tlExportUrdf").onclick = async () => {
      const exp = await api(`/v1/twin/scenes/${sess.session_id}/export/urdf`);
      const blob = new Blob([exp.urdf_xml], { type: "application/xml" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${sess.twin_scene.scene_id}.urdf`; a.click();
      toast(`Exported ROS 2 / Isaac URDF (${exp.link_count} links, meters, sha256=${exp.urdf_sha256.slice(0, 10)}…)`);
    };
    document.getElementById("tlSaveExp").onclick = async () => {
      const rec = await api("/v1/twin/experiments", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: `${sess.twin_scene.template} rev ${sess.scene_revision}`, scene_id: sess.session_id }) });
      toast(`Saved experiment ${rec.experiment_id}`);
      if (activeTab === "experiments") renderRightTab();
    };

    if (window.__AG_TWINLAB_PRESET__) {
      const pr = window.__AG_TWINLAB_PRESET__;
      window.__AG_TWINLAB_PRESET__ = null;
      if (pr.template) document.getElementById("tlTpl").value = pr.template;
      if (pr.seed != null) document.getElementById("tlSeed").value = String(pr.seed);
      if (pr.margin != null) document.getElementById("tlMargin").value = String(pr.margin);
    }
    await loadNewTwin();
  }

  async function renderTwinCompare(el, { api, toast }) {
    cleanup();
    let syncEnabled = true;
    let ghostEnabled = false;
    let lastDiffData = null;

    el.innerHTML = `
      <section class="ag-tab-hero tone-cyan">
        <div>
          <span class="sci-badge sci-info" style="margin-bottom:6px;">COUNTERFACTUAL 3D DIFF ENGINE</span>
          <h1 class="page-title" style="font-size:23px;">TwinCompare 2.0 — Counterfactual 3D Comparison</h1>
          <p class="page-subtitle">Synchronized dual 3D viewers with Ghost Overlay and separated Physical / Appearance / Verification diffs</p>
        </div>
        <div class="header-actions">
          <select id="tcTpl" class="select" style="width:150px;"><option value="battery_bay">battery_bay</option><option value="motor_cradle">motor_cradle</option><option value="tool_station">tool_station</option></select>
          <label style="font-size:12px;display:flex;align-items:center;gap:4px;"><input id="tcSync" type="checkbox" checked/> Sync Cams</label>
          <label style="font-size:12px;display:flex;align-items:center;gap:4px;"><input id="tcGhost" type="checkbox"/> Ghost Overlay</label>
          <button class="btn btn-gradient btn-sm" id="tcRunBtn">Compare</button>
          <button class="btn btn-emerald btn-sm" id="tcCert3dBtn">Certified 3D Check</button>
        </div>
      </section>
      <div class="grid-2">
        <section class="panel"><div class="panel-head"><h2 class="panel-title">World A (Feasible +6 mm)</h2><span class="sci-badge sci-feasible" id="tcBadgeA">—</span></div><div class="canvas-stage"><canvas id="tcCanvasA" width="520" height="340" style="width:100%;height:320px;"></canvas></div></section>
        <section class="panel"><div class="panel-head"><h2 class="panel-title">World B (Blocked -6 mm)</h2><span class="sci-badge sci-blocked" id="tcBadgeB">—</span></div><div class="canvas-stage"><canvas id="tcCanvasB" width="520" height="340" style="width:100%;height:320px;"></canvas></div></section>
      </div>
      <section class="panel"><h2 class="panel-title">Separated Physical, Appearance &amp; Verification Diff</h2><pre class="code-box" id="tcDiff">Loading comparison…</pre></section>`;

    let syncing = false;
    compareViewerA = window.AGTwinViewer3D.createViewer(document.getElementById("tcCanvasA"), {
      onCameraChange: cam => { if (!syncEnabled || syncing) return; syncing = true; compareViewerB.syncCamera(cam); syncing = false; },
    });
    compareViewerB = window.AGTwinViewer3D.createViewer(document.getElementById("tcCanvasB"), {
      onCameraChange: cam => { if (!syncEnabled || syncing) return; syncing = true; compareViewerA.syncCamera(cam); syncing = false; },
    });

    document.getElementById("tcSync").onchange = e => { syncEnabled = e.target.checked; };
    document.getElementById("tcGhost").onchange = e => {
      ghostEnabled = e.target.checked;
      if (lastDiffData) compareViewerA.setGhostScene(ghostEnabled ? lastDiffData.scene_b : null);
    };

    async function runCompare() {
      const d = await api("/v1/twin/compare", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ template: document.getElementById("tcTpl").value, seed: 42, margin_a_mm: 6.0, margin_b_mm: -6.0 }) });
      lastDiffData = d;
      compareViewerA.loadScene(d.scene_a, d.trace_a);
      compareViewerB.loadScene(d.scene_b, d.trace_b);
      compareViewerA.setHighlights(d.changed_component_ids);
      compareViewerB.setHighlights(d.changed_component_ids);
      compareViewerA.setGhostScene(ghostEnabled ? d.scene_b : null);
      document.getElementById("tcBadgeA").textContent = d.scene_a.verification_summary.independent_decision || "—";
      document.getElementById("tcBadgeB").textContent = d.scene_b.verification_summary.independent_decision || "—";
      document.getElementById("tcDiff").textContent = JSON.stringify({
        physical_differences: d.physical_differences,
        appearance_differences: d.appearance_differences,
        verification_differences: d.verification_differences,
      }, null, 2);
    }

    document.getElementById("tcRunBtn").onclick = runCompare;
    document.getElementById("tcCert3dBtn").onclick = async () => {
      const r = await api("/v1/twin/certified-3d-check", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
      document.getElementById("tcDiff").textContent = JSON.stringify(r, null, 2);
      toast(`Certified 3D agreed=${r.agreed} (${r.primary.decision} · ${r.primary.event_type})`);
    };
    await runCompare();
  }

  return { renderTwinLab, renderTwinCompare, cleanup };
})();
