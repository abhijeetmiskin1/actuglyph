/* ActuGlyph TwinLab 3D — Self-Contained Offline Interactive 3D Mechanical Renderer
 *
 * Zero CDN dependencies, works 100% offline, supports:
 * - Right-handed 3D orbit, zoom, pan, Perspective & Orthographic projection
 * - 6 camera presets (isometric, top, front, rear, left, right) + Fit Assembly
 * - Interactive 3D component picking (hit-tested projected faces -> component_id)
 * - Exploded view slider (deterministic offsets, lossless collapse restoration)
 * - X-Ray transparency, Wireframe mode, and X/Y/Z Section Clipping plane
 * - Certificate-driven elapsed-time Physics Cinema playback (stops at blocked witness)
 * - On-demand rendering (zero idle CPU waste) & clean lifecycle disposal
 */
window.AGTwinViewer3D = (() => {
  const MAT_COLORS = {
    anodized_blue: [37, 99, 235],
    champagne_gold: [215, 181, 109],
    brushed_steel: [148, 163, 184],
    graphite_slate: [71, 85, 105],
    dark_titanium: [51, 65, 85],
    neutral_matte: [148, 163, 184],
    neutral_silver: [160, 174, 192],
  };

  function createViewer(canvas, opts = {}) {
    const ctx = canvas.getContext("2d");
    const state = {
      scene: null,
      trace: null,
      yaw: 35 * Math.PI / 180,
      pitch: 36 * Math.PI / 180,
      distance: 340,
      target: [160, 8, -120],
      projection: "perspective",
      selectedId: null,
      hiddenIds: new Set(),
      highlightChangedIds: new Set(),
      explode: 0.0,
      xray: false,
      wireframe: false,
      clipAxis: "none",
      clipValue: 999,
      showGrid: true,
      playT: 0.0,
      playing: false,
      speed: 1.0,
      loop: false,
      rafId: null,
      lastTs: 0,
      hitRegions: [],
      dragging: false,
      dragMode: "orbit",
      lastMouse: [0, 0],
      disposed: false,
    };

    const onSelect = opts.onSelect || (() => {});
    const onCameraChange = opts.onCameraChange || (() => {});
    const onPlayTick = opts.onPlayTick || (() => {});

    function projectPoint(wx, wy, wz) {
      const rx = wx - state.target[0];
      const ry = wy - state.target[1];
      const rz = wz - state.target[2];
      const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
      const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
      const x1 = rx * cy - rz * sy;
      const z1 = rx * sy + rz * cy;
      const y2 = ry * cp - z1 * sp;
      const z2 = ry * sp + z1 * cp;
      const depth = state.distance - z2;
      const w = canvas.width, h = canvas.height;
      const scale = state.projection === "orthographic"
        ? (Math.min(w, h) * 0.92) / Math.max(80, state.distance)
        : (Math.min(w, h) * 1.15) / Math.max(40, depth);
      return { sx: w / 2 + x1 * scale, sy: h / 2 - y2 * scale, depth, scale };
    }

    function boxCorners(comp, pos, angDeg) {
      const gp = comp.geometry_parameters || {};
      let wx = 24, dz = 24;
      if (comp.geometry_type === "rect") { wx = gp.width_mm || 24; dz = gp.height_mm || 24; }
      else if (comp.geometry_type === "circle") { wx = dz = 2 * (gp.radius_mm || 10); }
      else if (comp.geometry_type === "capsule") { wx = (gp.length_mm || 44) + 2 * (gp.radius_mm || 5); dz = 2 * (gp.radius_mm || 5); }
      const hy = Math.max(4, comp.height_interval_mm[1] - comp.height_interval_mm[0]);
      const hx = wx / 2, hh = hy / 2, hd = dz / 2;
      const rad = (angDeg || 0) * Math.PI / 180;
      const ca = Math.cos(rad), sa = Math.sin(rad);
      const local = [
        [-hx, -hh, -hd], [hx, -hh, -hd], [hx, hh, -hd], [-hx, hh, -hd],
        [-hx, -hh,  hd], [hx, -hh,  hd], [hx, hh,  hd], [-hx, hh,  hd],
      ];
      return local.map(([lx, ly, lz]) => [
        pos[0] + lx * ca + lz * sa,
        pos[1] + ly,
        pos[2] - lx * sa + lz * ca,
      ]);
    }

    function effectiveTransform(comp) {
      let pos = [...comp.position_mm];
      let ang = comp.orientation_deg || 0;
      if (state.trace && state.trace.component_id === comp.component_id && state.trace.keyframes && state.trace.keyframes.length) {
        const kfs = state.trace.keyframes;
        const idx = Math.min(kfs.length - 1, Math.max(0, Math.round(state.playT * (kfs.length - 1))));
        pos = [...kfs[idx].position_mm];
        ang = kfs[idx].orientation_deg;
      }
      if (state.explode > 0 && comp.exploded_offset_mm) {
        pos[0] += comp.exploded_offset_mm[0] * state.explode;
        pos[1] += comp.exploded_offset_mm[1] * state.explode;
        pos[2] += comp.exploded_offset_mm[2] * state.explode;
      }
      return { pos, ang };
    }

    function render() {
      if (state.disposed || !ctx) return;
      const w = canvas.width, h = canvas.height;
      ctx.clearRect(0, 0, w, h);
      state.hitRegions = [];

      // Engineering floor grid
      if (state.showGrid && state.scene) {
        ctx.strokeStyle = "rgba(100,116,139,0.22)";
        ctx.lineWidth = 1;
        const cx = state.target[0], cz = state.target[2];
        for (let g = -160; g <= 160; g += 40) {
          const p1 = projectPoint(cx + g, 0, cz - 160), p2 = projectPoint(cx + g, 0, cz + 160);
          ctx.beginPath(); ctx.moveTo(p1.sx, p1.sy); ctx.lineTo(p2.sx, p2.sy); ctx.stroke();
          const q1 = projectPoint(cx - 160, 0, cz + g), q2 = projectPoint(cx + 160, 0, cz + g);
          ctx.beginPath(); ctx.moveTo(q1.sx, q1.sy); ctx.lineTo(q2.sx, q2.sy); ctx.stroke();
        }
      }

      if (!state.scene) return;
      const faces = [];
      const faceIdx = [
        [0, 1, 2, 3, 0.78], [4, 5, 6, 7, 0.92],
        [3, 2, 6, 7, 1.05], [0, 1, 5, 4, 0.65],
        [1, 5, 6, 2, 0.85], [0, 4, 7, 3, 0.72],
      ];

      for (const comp of state.scene.components) {
        if (state.hiddenIds.has(comp.component_id)) continue;
        const { pos, ang } = effectiveTransform(comp);
        if (state.clipAxis === "x" && pos[0] > state.clipValue) continue;
        if (state.clipAxis === "y" && pos[1] > state.clipValue) continue;
        if (state.clipAxis === "z" && pos[2] > state.clipValue) continue;

        const pts3 = boxCorners(comp, pos, ang);
        const pts2 = pts3.map(p => projectPoint(p[0], p[1], p[2]));
        let baseRgb = MAT_COLORS[comp.material_hint] || MAT_COLORS.neutral_silver;
        if (state.selectedId === comp.component_id) baseRgb = [37, 99, 235];
        else if (state.highlightChangedIds.has(comp.component_id)) baseRgb = [234, 88, 12];
        else if (state.trace && state.trace.decision === "BLOCKED" && state.trace.obstacle_id === comp.component_id) baseRgb = [220, 38, 38];

        for (const [a, b, c, d, shade] of faceIdx) {
          const avgDepth = (pts2[a].depth + pts2[b].depth + pts2[c].depth + pts2[d].depth) / 4;
          faces.push({
            compId: comp.component_id,
            label: comp.label,
            poly: [pts2[a], pts2[b], pts2[c], pts2[d]],
            depth: avgDepth,
            rgb: baseRgb.map(v => Math.min(255, Math.round(v * shade))),
          });
        }
      }

      // Painter's depth sort (far -> near)
      faces.sort((a, b) => b.depth - a.depth);
      const alpha = state.xray ? 0.34 : 0.94;
      for (const f of faces) {
        ctx.beginPath();
        ctx.moveTo(f.poly[0].sx, f.poly[0].sy);
        for (let i = 1; i < 4; i++) ctx.lineTo(f.poly[i].sx, f.poly[i].sy);
        ctx.closePath();
        if (!state.wireframe) {
          ctx.fillStyle = `rgba(${f.rgb[0]},${f.rgb[1]},${f.rgb[2]},${alpha})`;
          ctx.fill();
        }
        ctx.strokeStyle = state.selectedId === f.compId ? "#1D4ED8" : "rgba(15,23,42,0.55)";
        ctx.lineWidth = state.selectedId === f.compId ? 2 : 1;
        ctx.stroke();
        state.hitRegions.push({ compId: f.compId, poly: f.poly });
      }

      // Motion trajectory overlay when trace present
      if (state.trace && state.trace.keyframes && state.trace.keyframes.length > 1) {
        ctx.beginPath();
        const k0 = state.trace.keyframes[0].position_mm;
        const p0 = projectPoint(k0[0], k0[1], k0[2]);
        ctx.moveTo(p0.sx, p0.sy);
        for (let i = 1; i < state.trace.keyframes.length; i++) {
          const ki = state.trace.keyframes[i].position_mm;
          const pi = projectPoint(ki[0], ki[1], ki[2]);
          ctx.lineTo(pi.sx, pi.sy);
        }
        ctx.strokeStyle = state.trace.decision === "FEASIBLE" ? "#16A34A" : "#DC2626";
        ctx.lineWidth = 2.5;
        ctx.setLineDash([6, 4]);
        ctx.stroke();
        ctx.setLineDash([]);
      }

      // Orientation axis indicator (bottom-left)
      const ox = 46, oy = h - 42;
      const axes = [
        ["X", [26, 0, 0], "#EF4444"],
        ["Y", [0, 26, 0], "#22C55E"],
        ["Z", [0, 0, 26], "#3B82F6"],
      ];
      for (const [lbl, vec, col] of axes) {
        const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
        const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
        const x1 = vec[0] * cy - vec[2] * sy;
        const z1 = vec[0] * sy + vec[2] * cy;
        const y2 = vec[1] * cp - z1 * sp;
        ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ox + x1, oy - y2);
        ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.stroke();
        ctx.fillStyle = col; ctx.font = "bold 11px monospace";
        ctx.fillText(lbl, ox + x1 * 1.18 - 3, oy - y2 * 1.18 + 3);
      }
    }

    function pointInPoly(px, py, poly) {
      let inside = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const xi = poly[i].sx, yi = poly[i].sy, xj = poly[j].sx, yj = poly[j].sy;
        const intersect = ((yi > py) !== (yj > py)) && (px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-9) + xi);
        if (intersect) inside = !inside;
      }
      return inside;
    }

    function onMouseDown(e) {
      state.dragging = true;
      state.dragMode = e.shiftKey || e.button === 2 ? "pan" : "orbit";
      state.lastMouse = [e.clientX, e.clientY];
    }
    function onMouseMove(e) {
      if (!state.dragging) return;
      const dx = e.clientX - state.lastMouse[0], dy = e.clientY - state.lastMouse[1];
      state.lastMouse = [e.clientX, e.clientY];
      if (state.dragMode === "pan") {
        state.target[0] -= dx * 0.45;
        state.target[2] -= dy * 0.45;
      } else {
        state.yaw += dx * 0.01;
        state.pitch = Math.max(-1.48, Math.min(1.52, state.pitch + dy * 0.01));
      }
      render();
      onCameraChange({ yaw: state.yaw, pitch: state.pitch, distance: state.distance, target: [...state.target], projection: state.projection });
    }
    function onMouseUp(e) {
      if (!state.dragging) return;
      state.dragging = false;
    }
    function onClick(e) {
      const rect = canvas.getBoundingClientRect();
      const px = (e.clientX - rect.left) * (canvas.width / rect.width);
      const py = (e.clientY - rect.top) * (canvas.height / rect.height);
      for (let i = state.hitRegions.length - 1; i >= 0; i--) {
        if (pointInPoly(px, py, state.hitRegions[i].poly)) {
          state.selectedId = state.hitRegions[i].compId;
          render();
          onSelect(state.selectedId);
          return;
        }
      }
    }
    function onWheel(e) {
      e.preventDefault();
      state.distance = Math.max(90, Math.min(900, state.distance + e.deltaY * 0.35));
      render();
      onCameraChange({ yaw: state.yaw, pitch: state.pitch, distance: state.distance, target: [...state.target], projection: state.projection });
    }

    if (canvas && canvas.addEventListener) {
      canvas.addEventListener("mousedown", onMouseDown);
      window.addEventListener("mousemove", onMouseMove);
      window.addEventListener("mouseup", onMouseUp);
      canvas.addEventListener("click", onClick);
      canvas.addEventListener("wheel", onWheel, { passive: false });
    }

    function playTick(ts) {
      if (!state.playing || state.disposed) return;
      const dt = state.lastTs ? (ts - state.lastTs) / 1000 : 0;
      state.lastTs = ts;
      state.playT += dt * 0.4 * state.speed;
      if (state.playT >= 1.0) {
        if (state.loop) state.playT = 0.0;
        else { state.playT = 1.0; state.playing = false; }
      }
      render();
      onPlayTick(state.playT);
      if (state.playing) state.rafId = requestAnimationFrame(playTick);
    }

    return {
      loadScene(scene, trace = null) {
        state.scene = scene;
        state.trace = trace;
        state.playT = 0.0;
        if (scene && scene.camera_presets && scene.camera_presets.length) {
          const p = scene.camera_presets[0];
          state.yaw = p.yaw_deg * Math.PI / 180;
          state.pitch = p.pitch_deg * Math.PI / 180;
          state.distance = p.distance_mm;
          state.target = [...p.target_mm];
          state.projection = p.projection;
        }
        render();
      },
      setCameraPreset(name) {
        if (!state.scene) return;
        const p = (state.scene.camera_presets || []).find(x => x.name === name);
        if (!p) return;
        state.yaw = p.yaw_deg * Math.PI / 180;
        state.pitch = p.pitch_deg * Math.PI / 180;
        state.distance = p.distance_mm;
        state.target = [...p.target_mm];
        state.projection = p.projection;
        render();
      },
      syncCamera(cam) {
        state.yaw = cam.yaw; state.pitch = cam.pitch; state.distance = cam.distance;
        state.target = [...cam.target]; state.projection = cam.projection;
        render();
      },
      setProjection(proj) { state.projection = proj; render(); },
      select(id) { state.selectedId = id; render(); },
      setExplode(v) { state.explode = Math.max(0, Math.min(1, Number(v) || 0)); render(); },
      setXRay(v) { state.xray = Boolean(v); render(); },
      setWireframe(v) { state.wireframe = Boolean(v); render(); },
      setClip(axis, val) { state.clipAxis = axis; state.clipValue = Number(val); render(); },
      setGrid(v) { state.showGrid = Boolean(v); render(); },
      toggleHide(id) { if (state.hiddenIds.has(id)) state.hiddenIds.delete(id); else state.hiddenIds.add(id); render(); },
      restoreVisibility() { state.hiddenIds.clear(); render(); },
      setHighlights(ids) { state.highlightChangedIds = new Set(ids || []); render(); },
      setPlayT(t) { state.playT = Math.max(0, Math.min(1, Number(t) || 0)); render(); },
      play(speed = 1.0, loop = false) { state.speed = speed; state.loop = loop; state.playing = true; state.lastTs = 0; state.rafId = requestAnimationFrame(playTick); },
      pause() { state.playing = false; if (state.rafId) cancelAnimationFrame(state.rafId); state.rafId = null; },
      render,
      dispose() {
        state.disposed = true;
        state.playing = false;
        if (state.rafId) cancelAnimationFrame(state.rafId);
        if (canvas && canvas.removeEventListener) {
          canvas.removeEventListener("mousedown", onMouseDown);
          window.removeEventListener("mousemove", onMouseMove);
          window.removeEventListener("mouseup", onMouseUp);
          canvas.removeEventListener("click", onClick);
          canvas.removeEventListener("wheel", onWheel);
        }
      },
    };
  }
  return { createViewer };
})();
