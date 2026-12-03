/* ActuGlyph Spatial Intelligence & Active Perception Studio — Smooth 60 FPS 3D Mechanical Renderer (v1.5.0-rc.14)
 *
 * - rAF frame-coalesced rendering (`scheduleRender`) + smooth ease-out camera preset & Fit transitions
 * - Smooth sub-frame keyframe linear interpolation (lerp) for fluid 60 FPS motion playback & scrubbing
 * - Directional studio key/rim lighting from true 3D face normals + projected ground contact shadows
 * - Interactive component hover detection with floating HUD readout + grab/grabbing/pointer cursor states
 * - Sutherland-Hodgman convex polygon near-plane clipping + outward CCW back-face culling
 * - High-DPI (devicePixelRatio) rendering + ResizeObserver + visibilitychange auto-pause + full dispose()
 * - Overlays: PathForge 3D verified paths, Clearance Field C-space slice, Ghost Overlay, Robust Twin Envelopes
 */
window.AGTwinViewer3D = (() => {
  const NEAR_PLANE = 12.0;

  const MAT_COLORS = {
    anodized_blue: [37, 99, 235],
    champagne_gold: [215, 181, 109],
    brushed_steel: [148, 163, 184],
    graphite_slate: [71, 85, 105],
    dark_titanium: [51, 65, 85],
    neutral_matte: [148, 163, 184],
    neutral_silver: [168, 180, 196],
  };

  function createViewer(canvas, opts = {}) {
    const ctx = canvas.getContext("2d");
    const state = {
      scene: null,
      ghostScene: null,
      uncertaintyEnvelopes: [],
      trace: null,
      pathCert: null,
      altPathCert: null,
      clearanceSlice: null,
      showExploredSample: false,
      yaw: 35 * Math.PI / 180,
      pitch: 36 * Math.PI / 180,
      distance: 340,
      target: [160, 8, -120],
      projection: "perspective",
      displayMode: "shaded",
      selectedId: null,
      hoveredId: null,
      hiddenIds: new Set(),
      highlightChangedIds: new Set(),
      bookmarks: {},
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
      renderQueued: false,
      tweenRafId: null,
      lastTs: 0,
      hitRegions: [],
      dragging: false,
      didDrag: false,
      dragMode: "orbit",
      lastMouse: [0, 0],
      disposed: false,
    };

    const onSelect = opts.onSelect || (() => {});
    const onCameraChange = opts.onCameraChange || (() => {});
    const onPlayTick = opts.onPlayTick || (() => {});

    function prefersReducedMotion() {
      try {
        if (document.documentElement.getAttribute("data-reduced-motion") === "true") return true;
        return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      } catch (_) {
        return false;
      }
    }

    function scheduleRender() {
      if (state.disposed || state.renderQueued) return;
      state.renderQueued = true;
      requestAnimationFrame(() => {
        state.renderQueued = false;
        render();
      });
    }

    function cancelCameraTween() {
      if (state.tweenRafId) {
        cancelAnimationFrame(state.tweenRafId);
        state.tweenRafId = null;
      }
    }

    function animateCameraTo(goalCam, durationMs = 240) {
      cancelCameraTween();
      if (prefersReducedMotion() || durationMs <= 0) {
        state.yaw = goalCam.yaw;
        state.pitch = goalCam.pitch;
        state.distance = goalCam.distance;
        state.target = [...goalCam.target];
        if (goalCam.projection) state.projection = goalCam.projection;
        render();
        emitCamera();
        return;
      }
      const startCam = {
        yaw: state.yaw,
        pitch: state.pitch,
        distance: state.distance,
        target: [...state.target],
      };
      if (goalCam.projection) state.projection = goalCam.projection;
      const t0 = performance.now();
      function step(now) {
        if (state.disposed) return;
        const u = Math.min(1, (now - t0) / durationMs);
        const e = 1 - Math.pow(1 - u, 3); // cubic ease-out
        state.yaw = startCam.yaw + (goalCam.yaw - startCam.yaw) * e;
        state.pitch = startCam.pitch + (goalCam.pitch - startCam.pitch) * e;
        state.distance = startCam.distance + (goalCam.distance - startCam.distance) * e;
        state.target = [
          startCam.target[0] + (goalCam.target[0] - startCam.target[0]) * e,
          startCam.target[1] + (goalCam.target[1] - startCam.target[1]) * e,
          startCam.target[2] + (goalCam.target[2] - startCam.target[2]) * e,
        ];
        render();
        emitCamera();
        if (u < 1) {
          state.tweenRafId = requestAnimationFrame(step);
        } else {
          state.tweenRafId = null;
        }
      }
      state.tweenRafId = requestAnimationFrame(step);
    }

    function syncDpi() {
      if (!canvas || state.disposed) return;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      const rect = canvas.getBoundingClientRect ? canvas.getBoundingClientRect() : null;
      const cssW = rect && rect.width > 40 ? rect.width : (canvas.width || 680);
      const cssH = rect && rect.height > 40 ? rect.height : (canvas.height || 420);
      const targetW = Math.round(cssW * dpr);
      const targetH = Math.round(cssH * dpr);
      if (canvas.width !== targetW || canvas.height !== targetH) {
        canvas.width = targetW;
        canvas.height = targetH;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      return { w: cssW, h: cssH };
    }

    function worldToCam(wx, wy, wz) {
      const rx = wx - state.target[0];
      const ry = wy - state.target[1];
      const rz = wz - state.target[2];
      const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
      const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
      const x1 = rx * cy - rz * sy;
      const z1 = rx * sy + rz * cy;
      const y2 = ry * cp - z1 * sp;
      const z2 = ry * sp + z1 * cp;
      return { x: x1, y: y2, depth: state.distance - z2 };
    }

    function projectCam(cp, viewW, viewH) {
      if (state.projection === "perspective" && cp.depth <= NEAR_PLANE - 1e-6) {
        return { sx: 0, sy: 0, depth: cp.depth, scale: 0, clipped: true };
      }
      const scale = state.projection === "orthographic"
        ? (Math.min(viewW, viewH) * 0.92) / Math.max(80, state.distance)
        : (Math.min(viewW, viewH) * 1.15) / Math.max(NEAR_PLANE, cp.depth);
      return { sx: viewW / 2 + cp.x * scale, sy: viewH / 2 - cp.y * scale, depth: cp.depth, scale, clipped: false };
    }

    function projectPoint(wx, wy, wz, viewW, viewH) {
      return projectCam(worldToCam(wx, wy, wz), viewW, viewH);
    }

    function clipPolyNearPlane(camVerts) {
      if (state.projection === "orthographic") return camVerts;
      const out = [];
      const n = camVerts.length;
      for (let i = 0; i < n; i++) {
        const a = camVerts[i];
        const b = camVerts[(i + 1) % n];
        const aIn = a.depth >= NEAR_PLANE;
        const bIn = b.depth >= NEAR_PLANE;
        if (aIn && bIn) {
          out.push(b);
        } else if (aIn && !bIn) {
          const t = (NEAR_PLANE - a.depth) / (b.depth - a.depth);
          out.push({ x: a.x + t * (b.x - a.x), y: a.y + t * (b.y - a.y), depth: NEAR_PLANE });
        } else if (!aIn && bIn) {
          const t = (NEAR_PLANE - a.depth) / (b.depth - a.depth);
          out.push({ x: a.x + t * (b.x - a.x), y: a.y + t * (b.y - a.y), depth: NEAR_PLANE });
          out.push(b);
        }
      }
      return out;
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

    // Smooth sub-frame keyframe linear interpolation (lerp)
    function effectiveTransform(comp) {
      let pos = [...comp.position_mm];
      let ang = comp.orientation_deg || 0;
      if (state.trace && state.trace.component_id === comp.component_id && state.trace.keyframes && state.trace.keyframes.length) {
        const kfs = state.trace.keyframes;
        const fIdx = Math.max(0, Math.min(kfs.length - 1, state.playT * (kfs.length - 1)));
        const i0 = Math.floor(fIdx);
        const i1 = Math.min(kfs.length - 1, i0 + 1);
        const frac = fIdx - i0;
        const p0 = kfs[i0].position_mm, p1 = kfs[i1].position_mm;
        pos = [
          p0[0] + (p1[0] - p0[0]) * frac,
          p0[1] + (p1[1] - p0[1]) * frac,
          p0[2] + (p1[2] - p0[2]) * frac,
        ];
        const a0 = kfs[i0].orientation_deg || 0, a1 = kfs[i1].orientation_deg || 0;
        ang = a0 + (a1 - a0) * frac;
      }
      if (state.explode > 0 && comp.exploded_offset_mm) {
        pos[0] += comp.exploded_offset_mm[0] * state.explode;
        pos[1] += comp.exploded_offset_mm[1] * state.explode;
        pos[2] += comp.exploded_offset_mm[2] * state.explode;
      }
      return { pos, ang };
    }

    const FACE_IDX = [
      [4, 5, 6, 7],
      [1, 0, 3, 2],
      [3, 7, 6, 2],
      [0, 1, 5, 4],
      [5, 1, 2, 6],
      [0, 4, 7, 3],
    ];

    // Normalized studio key light direction (top-front-right) + cool fill
    const LIGHT_KEY = [0.45, 0.78, 0.43];

    function faceLightingFactor(p0, p1, p2) {
      const ux = p1[0] - p0[0], uy = p1[1] - p0[1], uz = p1[2] - p0[2];
      const vx = p2[0] - p0[0], vy = p2[1] - p0[1], vz = p2[2] - p0[2];
      let nx = uy * vz - uz * vy;
      let ny = uz * vx - ux * vz;
      let nz = ux * vy - uy * vx;
      const len = Math.hypot(nx, ny, nz) || 1;
      nx /= len; ny /= len; nz /= len;
      const diff = Math.max(0, nx * LIGHT_KEY[0] + ny * LIGHT_KEY[1] + nz * LIGHT_KEY[2]);
      const hemi = 0.5 + 0.5 * ny; // soft sky/ground hemisphere
      return 0.58 + 0.34 * diff + 0.16 * hemi;
    }

    function collectSceneFaces(sceneObj, isGhost, viewW, viewH) {
      const out = [];
      for (const comp of sceneObj.components) {
        if (!isGhost && state.hiddenIds.has(comp.component_id)) continue;
        const { pos, ang } = isGhost ? { pos: [...comp.position_mm], ang: comp.orientation_deg || 0 } : effectiveTransform(comp);
        if (state.clipAxis === "x" && pos[0] > state.clipValue) continue;
        if (state.clipAxis === "y" && pos[1] > state.clipValue) continue;
        if (state.clipAxis === "z" && pos[2] > state.clipValue) continue;

        const pts3 = boxCorners(comp, pos, ang);
        const camPts = pts3.map(p => worldToCam(p[0], p[1], p[2]));

        let baseRgb = MAT_COLORS[comp.material_hint] || MAT_COLORS.neutral_silver;
        if (isGhost) baseRgb = [100, 116, 139];
        else if (state.selectedId === comp.component_id) baseRgb = [37, 99, 235];
        else if (state.highlightChangedIds.has(comp.component_id)) baseRgb = [234, 88, 12];
        else if (state.trace && state.trace.decision === "BLOCKED" && state.trace.obstacle_id === comp.component_id) baseRgb = [220, 38, 38];

        const isHovered = !isGhost && state.hoveredId === comp.component_id && state.selectedId !== comp.component_id;

        for (const [a, b, c, d] of FACE_IDX) {
          const clippedCam = clipPolyNearPlane([camPts[a], camPts[b], camPts[c], camPts[d]]);
          if (clippedCam.length < 3) continue;
          const poly2 = clippedCam.map(cp => projectCam(cp, viewW, viewH));
          const cross = (poly2[1].sx - poly2[0].sx) * (poly2[2].sy - poly2[0].sy) - (poly2[1].sy - poly2[0].sy) * (poly2[2].sx - poly2[0].sx);
          const isOpaqueMode = !state.xray && !state.wireframe && !isGhost && state.displayMode !== "xray" && state.displayMode !== "wireframe";
          if (isOpaqueMode && cross > 0) continue;

          const avgDepth = poly2.reduce((s, p) => s + p.depth, 0) / poly2.length;
          const light = state.displayMode === "solid" ? 0.92 : faceLightingFactor(pts3[a], pts3[b], pts3[c]);
          const boost = isHovered ? 1.12 : 1.0;
          out.push({
            compId: comp.component_id,
            isGhost,
            isEnvelope: false,
            isHovered,
            poly: poly2,
            depth: avgDepth,
            rgb: baseRgb.map(v => Math.min(255, Math.round(v * light * boost))),
          });
        }
      }
      return out;
    }

    function collectEnvelopeFaces(viewW, viewH) {
      const out = [];
      for (const env of state.uncertaintyEnvelopes || []) {
        const vx = env.cx, vy = env.cz, vz = -env.cy;
        const hx = env.wx / 2, hh = env.wz / 2, hd = env.wy / 2;
        const local = [
          [-hx, -hh, -hd], [hx, -hh, -hd], [hx, hh, -hd], [-hx, hh, -hd],
          [-hx, -hh,  hd], [hx, -hh,  hd], [hx, hh,  hd], [-hx, hh,  hd],
        ];
        const camPts = local.map(([lx, ly, lz]) => worldToCam(vx + lx, vy + ly, vz + lz));
        for (const [a, b, c, d] of FACE_IDX) {
          const clippedCam = clipPolyNearPlane([camPts[a], camPts[b], camPts[c], camPts[d]]);
          if (clippedCam.length < 3) continue;
          const poly2 = clippedCam.map(cp => projectCam(cp, viewW, viewH));
          const avgDepth = poly2.reduce((s, p) => s + p.depth, 0) / poly2.length;
          out.push({
            compId: env.id,
            isGhost: true,
            isEnvelope: true,
            isHovered: false,
            poly: poly2,
            depth: avgDepth,
            rgb: [245, 158, 11],
          });
        }
      }
      return out;
    }

    function drawStudioBackdrop(w, h) {
      const theme = document.documentElement.getAttribute("data-theme") || "white";
      const isDark = theme === "gold" || theme === "classic" || theme === "rgb";
      const grad = ctx.createRadialGradient(w * 0.5, h * 0.42, 20, w * 0.5, h * 0.5, Math.max(w, h) * 0.72);
      if (isDark) {
        grad.addColorStop(0, "rgba(38, 49, 68, 0.42)");
        grad.addColorStop(1, "rgba(11, 15, 25, 0.72)");
      } else {
        grad.addColorStop(0, "#FFFFFF");
        grad.addColorStop(1, "#E8EEF6");
      }
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, w, h);
      return isDark;
    }

    function drawContactShadows(w, h, isDark) {
      if (!state.scene || state.wireframe || state.displayMode === "wireframe") return;
      ctx.fillStyle = isDark ? "rgba(0, 0, 0, 0.28)" : "rgba(15, 23, 42, 0.08)";
      for (const comp of state.scene.components) {
        if (state.hiddenIds.has(comp.component_id)) continue;
        const { pos, ang } = effectiveTransform(comp);
        const pts3 = boxCorners(comp, pos, ang);
        // Bottom 4 corners projected onto ground y = 0.2
        const baseCam = [pts3[0], pts3[1], pts3[5], pts3[4]].map(p => worldToCam(p[0], 0.2, p[2]));
        const clipped = clipPolyNearPlane(baseCam);
        if (clipped.length < 3) continue;
        const poly2 = clipped.map(cp => projectCam(cp, w, h));
        ctx.beginPath();
        ctx.moveTo(poly2[0].sx, poly2[0].sy);
        for (let i = 1; i < poly2.length; i++) ctx.lineTo(poly2[i].sx, poly2[i].sy);
        ctx.closePath();
        ctx.fill();
      }
    }

    function drawPath(cert, strokeColor, dashed, viewW, viewH) {
      if (!cert || !cert.path_positions || cert.path_positions.length === 0) return;
      const pts = cert.path_positions.map(p => projectPoint(p[0], p[2], -p[1], viewW, viewH)).filter(p => !p.clipped);
      if (pts.length > 1) {
        ctx.save();
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        ctx.moveTo(pts[0].sx, pts[0].sy);
        for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].sx, pts[i].sy);
        ctx.strokeStyle = strokeColor;
        ctx.lineWidth = 3.2;
        if (dashed) ctx.setLineDash([7, 4]);
        ctx.stroke();
        ctx.restore();
      }
      pts.forEach((p, idx) => {
        ctx.beginPath();
        ctx.arc(p.sx, p.sy, idx === 0 || idx === pts.length - 1 ? 5.5 : 3.2, 0, Math.PI * 2);
        ctx.fillStyle = idx === 0 ? "#2563EB" : (idx === pts.length - 1 ? "#16A34A" : strokeColor);
        ctx.fill();
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 1.2;
        ctx.stroke();
      });
    }

    function render() {
      if (state.disposed || !ctx) return;
      const dims = syncDpi() || { w: canvas.width, h: canvas.height };
      const w = dims.w, h = dims.h;
      ctx.clearRect(0, 0, w, h);
      const isDark = drawStudioBackdrop(w, h);
      state.hitRegions = [];

      if (state.showGrid && state.scene) {
        const cx = state.target[0], cz = state.target[2];
        for (let g = -160; g <= 160; g += 20) {
          const isMajor = g % 40 === 0;
          ctx.strokeStyle = isDark
            ? (isMajor ? "rgba(148,163,184,0.22)" : "rgba(148,163,184,0.09)")
            : (isMajor ? "rgba(71,85,105,0.20)" : "rgba(71,85,105,0.08)");
          ctx.lineWidth = isMajor ? 1.05 : 0.7;
          const p1 = projectPoint(cx + g, 0, cz - 160, w, h), p2 = projectPoint(cx + g, 0, cz + 160, w, h);
          if (!p1.clipped && !p2.clipped) { ctx.beginPath(); ctx.moveTo(p1.sx, p1.sy); ctx.lineTo(p2.sx, p2.sy); ctx.stroke(); }
          const q1 = projectPoint(cx - 160, 0, cz + g, w, h), q2 = projectPoint(cx + 160, 0, cz + g, w, h);
          if (!q1.clipped && !q2.clipped) { ctx.beginPath(); ctx.moveTo(q1.sx, q1.sy); ctx.lineTo(q2.sx, q2.sy); ctx.stroke(); }
        }
      }

      if (!state.scene) return;
      drawContactShadows(w, h, isDark);

      let faces = collectSceneFaces(state.scene, false, w, h);
      if (state.ghostScene) faces = faces.concat(collectSceneFaces(state.ghostScene, true, w, h));
      if (state.uncertaintyEnvelopes.length) faces = faces.concat(collectEnvelopeFaces(w, h));

      faces.sort((a, b) => b.depth - a.depth);
      const isWire = state.wireframe || state.displayMode === "wireframe";
      const isXray = state.xray || state.displayMode === "xray";
      const isTech = state.displayMode === "technical_edges";

      ctx.lineJoin = "round";
      for (const f of faces) {
        ctx.beginPath();
        ctx.moveTo(f.poly[0].sx, f.poly[0].sy);
        for (let i = 1; i < f.poly.length; i++) ctx.lineTo(f.poly[i].sx, f.poly[i].sy);
        ctx.closePath();
        if (!isWire) {
          const alpha = f.isEnvelope ? 0.16 : (f.isGhost ? 0.22 : (isXray ? 0.34 : 0.96));
          ctx.fillStyle = `rgba(${f.rgb[0]},${f.rgb[1]},${f.rgb[2]},${alpha})`;
          ctx.fill();
        }
        ctx.strokeStyle = f.isEnvelope
          ? "rgba(217,119,6,0.78)"
          : (f.isGhost
            ? "rgba(100,116,139,0.5)"
            : (state.selectedId === f.compId
              ? "#2563EB"
              : (f.isHovered
                ? "#38BDF8"
                : (isTech ? "rgba(15,23,42,0.9)" : (isDark ? "rgba(15,23,42,0.65)" : "rgba(15,23,42,0.38)")))));
        ctx.lineWidth = state.selectedId === f.compId ? 2.2 : (f.isHovered ? 1.7 : (isTech ? 1.45 : 0.95));
        if (f.isEnvelope) ctx.setLineDash([4, 3]);
        ctx.stroke();
        ctx.setLineDash([]);
        if (!f.isGhost && !f.isEnvelope) {
          state.hitRegions.push({ compId: f.compId, poly: f.poly });
        }
      }

      if (state.clearanceSlice && state.clearanceSlice.samples) {
        for (const s of state.clearanceSlice.samples) {
          const [bx, by, bz] = s.pos_mm;
          const pt = projectPoint(bx, bz, -by, w, h);
          if (pt.clipped) continue;
          ctx.fillStyle = s.status === "FEASIBLE" ? "rgba(22,163,74,0.72)" : "rgba(220,38,38,0.60)";
          ctx.beginPath(); ctx.arc(pt.sx, pt.sy, 2.7, 0, Math.PI * 2); ctx.fill();
        }
      }

      if (state.pathCert && state.showExploredSample && state.pathCert.explored_sample) {
        ctx.fillStyle = "rgba(148,163,184,0.45)";
        for (const ep of state.pathCert.explored_sample) {
          const p = projectPoint(ep[0], ep[2], -ep[1], w, h);
          if (!p.clipped) { ctx.beginPath(); ctx.arc(p.sx, p.sy, 1.8, 0, Math.PI * 2); ctx.fill(); }
        }
      }
      drawPath(state.pathCert, "#10B981", false, w, h);
      drawPath(state.altPathCert, "#D97706", true, w, h);

      if (state.trace && state.trace.keyframes && state.trace.keyframes.length > 1) {
        const kpts = state.trace.keyframes.map(k => projectPoint(k.position_mm[0], k.position_mm[1], k.position_mm[2], w, h)).filter(p => !p.clipped);
        if (kpts.length > 1) {
          ctx.beginPath(); ctx.moveTo(kpts[0].sx, kpts[0].sy);
          for (let i = 1; i < kpts.length; i++) ctx.lineTo(kpts[i].sx, kpts[i].sy);
          ctx.strokeStyle = state.trace.decision === "FEASIBLE" ? "#16A34A" : "#DC2626";
          ctx.lineWidth = 2.5; ctx.setLineDash([6, 4]); ctx.stroke(); ctx.setLineDash([]);
        }
      }

      // Floating subtle HUD pill for hovered/selected component
      const hudId = state.hoveredId || state.selectedId;
      if (hudId && state.scene) {
        const hc = state.scene.components.find(c => c.component_id === hudId);
        if (hc) {
          const txt = `${hc.label} · ${hc.role}`;
          ctx.font = "600 11px -apple-system, BlinkMacSystemFont, Inter, sans-serif";
          const tw = ctx.measureText(txt).width + 18;
          ctx.fillStyle = isDark ? "rgba(15, 23, 42, 0.78)" : "rgba(255, 255, 255, 0.88)";
          ctx.strokeStyle = isDark ? "rgba(148, 163, 184, 0.28)" : "rgba(15, 23, 42, 0.14)";
          ctx.lineWidth = 1;
          ctx.beginPath();
          if (ctx.roundRect) ctx.roundRect(12, 12, tw, 24, 6);
          else ctx.rect(12, 12, tw, 24);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = isDark ? "#F1F5F9" : "#0F172A";
          ctx.fillText(txt, 21, 28);
        }
      }

      // Crisp orientation triad
      const ox = 44, oy = h - 40;
      const axes = [["X", [26, 0, 0], "#EF4444"], ["Y", [0, 26, 0], "#22C55E"], ["Z", [0, 0, 26], "#3B82F6"]];
      for (const [lbl, vec, col] of axes) {
        const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
        const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
        const x1 = vec[0] * cy - vec[2] * sy;
        const z1 = vec[0] * sy + vec[2] * cy;
        const y2 = vec[1] * cp - z1 * sp;
        ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ox + x1, oy - y2);
        ctx.strokeStyle = col; ctx.lineWidth = 2.1; ctx.stroke();
        ctx.fillStyle = col; ctx.font = "bold 11px monospace";
        ctx.fillText(lbl, ox + x1 * 1.2 - 3, oy - y2 * 1.2 + 3);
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

    function hitTest(clientX, clientY) {
      const rect = canvas.getBoundingClientRect();
      const px = clientX - rect.left, py = clientY - rect.top;
      for (let i = state.hitRegions.length - 1; i >= 0; i--) {
        if (pointInPoly(px, py, state.hitRegions[i].poly)) return state.hitRegions[i].compId;
      }
      return null;
    }

    function emitCamera() {
      onCameraChange({ yaw: state.yaw, pitch: state.pitch, distance: state.distance, target: [...state.target], projection: state.projection });
    }

    function onMouseDown(e) {
      cancelCameraTween();
      state.dragging = true;
      state.didDrag = false;
      state.dragMode = e.shiftKey || e.button === 2 ? "pan" : "orbit";
      state.lastMouse = [e.clientX, e.clientY];
      if (canvas && canvas.style) canvas.style.cursor = "grabbing";
    }
    function onMouseMove(e) {
      if (state.dragging) {
        const dx = e.clientX - state.lastMouse[0], dy = e.clientY - state.lastMouse[1];
        if (Math.hypot(dx, dy) > 1.5) state.didDrag = true;
        state.lastMouse = [e.clientX, e.clientY];
        if (state.dragMode === "pan") { state.target[0] -= dx * 0.45; state.target[2] -= dy * 0.45; }
        else { state.yaw += dx * 0.01; state.pitch = Math.max(-1.48, Math.min(1.52, state.pitch + dy * 0.01)); }
        scheduleRender();
        emitCamera();
        return;
      }
      if (e.target === canvas) {
        const hit = hitTest(e.clientX, e.clientY);
        if (hit !== state.hoveredId) {
          state.hoveredId = hit;
          if (canvas && canvas.style) canvas.style.cursor = hit ? "pointer" : "grab";
          scheduleRender();
        }
      }
    }
    function onMouseUp() {
      if (state.dragging) {
        state.dragging = false;
        if (canvas && canvas.style) canvas.style.cursor = state.hoveredId ? "pointer" : "grab";
      }
    }
    function onMouseLeave() {
      if (state.hoveredId !== null) {
        state.hoveredId = null;
        scheduleRender();
      }
    }
    function onClick(e) {
      if (state.didDrag) return;
      const hit = hitTest(e.clientX, e.clientY);
      if (hit) {
        state.selectedId = hit;
        scheduleRender();
        onSelect(state.selectedId);
      }
    }
    function onWheel(e) {
      e.preventDefault();
      cancelCameraTween();
      state.distance = Math.max(90, Math.min(900, state.distance + e.deltaY * 0.32));
      scheduleRender();
      emitCamera();
    }
    function onVisibilityChange() {
      if (document.hidden && state.playing) { state.playing = false; if (state.rafId) cancelAnimationFrame(state.rafId); state.rafId = null; }
    }

    let ro = null;
    if (canvas && canvas.addEventListener) {
      canvas.addEventListener("mousedown", onMouseDown);
      canvas.addEventListener("mouseleave", onMouseLeave);
      window.addEventListener("mousemove", onMouseMove);
      window.addEventListener("mouseup", onMouseUp);
      canvas.addEventListener("click", onClick);
      canvas.addEventListener("wheel", onWheel, { passive: false });
      document.addEventListener("visibilitychange", onVisibilityChange);
      if (typeof ResizeObserver !== "undefined") { ro = new ResizeObserver(() => scheduleRender()); ro.observe(canvas); }
    }

    function playTick(ts) {
      if (!state.playing || state.disposed) return;
      const dt = state.lastTs ? Math.min(0.05, (ts - state.lastTs) / 1000) : 0;
      state.lastTs = ts;
      state.playT += dt * 0.45 * state.speed;
      if (state.playT >= 1.0) { if (state.loop) state.playT = 0.0; else { state.playT = 1.0; state.playing = false; } }
      render();
      onPlayTick(state.playT);
      if (state.playing) state.rafId = requestAnimationFrame(playTick);
    }

    return {
      loadScene(scene, trace = null) {
        cancelCameraTween();
        state.scene = scene; state.trace = trace; state.playT = 0.0;
        if (scene && scene.camera_presets && scene.camera_presets.length) {
          const p = scene.camera_presets[0];
          state.yaw = p.yaw_deg * Math.PI / 180; state.pitch = p.pitch_deg * Math.PI / 180;
          state.distance = p.distance_mm; state.target = [...p.target_mm]; state.projection = p.projection;
        }
        scheduleRender();
      },
      setGhostScene(scene) { state.ghostScene = scene; scheduleRender(); },
      setUncertaintyEnvelopes(envs) { state.uncertaintyEnvelopes = envs || []; scheduleRender(); },
      setPathOverlay(cert, showExplored = false, altCert = null) { state.pathCert = cert; state.altPathCert = altCert; state.showExploredSample = Boolean(showExplored); scheduleRender(); },
      setClearanceSlice(slice) { state.clearanceSlice = slice; scheduleRender(); },
      setDisplayMode(mode) { state.displayMode = mode; state.wireframe = mode === "wireframe"; state.xray = mode === "xray"; scheduleRender(); },
      setCameraPreset(name) {
        if (!state.scene) return;
        const p = (state.scene.camera_presets || []).find(x => x.name === name);
        if (!p) return;
        animateCameraTo({
          yaw: p.yaw_deg * Math.PI / 180,
          pitch: p.pitch_deg * Math.PI / 180,
          distance: p.distance_mm,
          target: [...p.target_mm],
          projection: p.projection,
        });
      },
      fitSelected() {
        if (!state.scene || !state.selectedId) return;
        const comp = state.scene.components.find(c => c.component_id === state.selectedId);
        if (!comp) return;
        animateCameraTo({ yaw: state.yaw, pitch: state.pitch, distance: 185, target: [...comp.position_mm] });
      },
      saveBookmark(name) {
        state.bookmarks[name] = { yaw: state.yaw, pitch: state.pitch, distance: state.distance, target: [...state.target], projection: state.projection };
        return Object.keys(state.bookmarks);
      },
      loadBookmark(name) {
        const bm = state.bookmarks[name];
        if (!bm) return false;
        animateCameraTo(bm);
        return true;
      },
      syncCamera(cam) { cancelCameraTween(); state.yaw = cam.yaw; state.pitch = cam.pitch; state.distance = cam.distance; state.target = [...cam.target]; state.projection = cam.projection; scheduleRender(); },
      setProjection(proj) { state.projection = proj; scheduleRender(); emitCamera(); },
      select(id) { state.selectedId = id; scheduleRender(); },
      setExplode(v) { state.explode = Math.max(0, Math.min(1, Number(v) || 0)); scheduleRender(); },
      setXRay(v) { state.xray = Boolean(v); scheduleRender(); },
      setWireframe(v) { state.wireframe = Boolean(v); scheduleRender(); },
      setClip(axis, val) { state.clipAxis = axis; state.clipValue = Number(val); scheduleRender(); },
      setGrid(v) { state.showGrid = Boolean(v); scheduleRender(); },
      toggleHide(id) { if (state.hiddenIds.has(id)) state.hiddenIds.delete(id); else state.hiddenIds.add(id); scheduleRender(); },
      isolateSelected() { if (!state.scene || !state.selectedId) return; state.hiddenIds.clear(); for (const c of state.scene.components) { if (c.component_id !== state.selectedId) state.hiddenIds.add(c.component_id); } scheduleRender(); },
      restoreVisibility() { state.hiddenIds.clear(); scheduleRender(); },
      setHighlights(ids) { state.highlightChangedIds = new Set(ids || []); scheduleRender(); },
      setPlayT(t) { state.playT = Math.max(0, Math.min(1, Number(t) || 0)); scheduleRender(); },
      play(speed = 1.0, loop = false) { state.speed = speed; state.loop = loop; state.playing = true; state.lastTs = 0; state.rafId = requestAnimationFrame(playTick); },
      pause() { state.playing = false; if (state.rafId) cancelAnimationFrame(state.rafId); state.rafId = null; },
      render,
      dispose() {
        state.disposed = true; state.playing = false;
        cancelCameraTween();
        if (state.rafId) cancelAnimationFrame(state.rafId);
        if (ro) { ro.disconnect(); ro = null; }
        if (canvas && canvas.removeEventListener) {
          canvas.removeEventListener("mousedown", onMouseDown);
          canvas.removeEventListener("mouseleave", onMouseLeave);
          window.removeEventListener("mousemove", onMouseMove);
          window.removeEventListener("mouseup", onMouseUp);
          canvas.removeEventListener("click", onClick);
          canvas.removeEventListener("wheel", onWheel);
          document.removeEventListener("visibilitychange", onVisibilityChange);
        }
      },
    };
  }
  return { createViewer };
})();
