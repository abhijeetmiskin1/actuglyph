/* ActuGlyph Spatial Intelligence & Active Perception Studio — 3D Mechanical CAD Renderer 3.0 (v2.4.0)
 *
 * - 3-Point CAD Lighting (Key + Rim + Specular Sheen) & Studio / Blueprint Dark 3D Stage Modes
 * - Swept-Volume Motion Corridor, Directional Chevrons, Goal Pose Ghost Silhouette & Collision Beacon
 * - Live 3D Component Callout Labels with Leader Pins & Exact mm Dimension Calipers
 * - Physical-truth motion playback (VERIFIED_CONTINUOUS_TRAJECTORY, COLLISION_WITNESS_PREVIEW, VERIFIED_DISCRETE_STATES)
 * - Turntable Auto-Orbit, Double-Click Part Focus, Right/Shift-Drag Pan, HiDPI PNG Snapshot & Live Telemetry HUD
 * - Strict rAF lifecycle (renderRafId, tweenRafId, play rafId, orbitRafId all cancelled on dispose/visibilitychange)
 */
window.AGTwinViewer3D = (() => {
  const NEAR_PLANE = 12.0;
  const MAX_PERF_SAMPLES = 240;

  const MAT_COLORS = {
    anodized_blue: [37, 99, 235],
    champagne_gold: [215, 181, 109],
    brushed_steel: [158, 174, 196],
    graphite_slate: [76, 92, 114],
    dark_titanium: [54, 70, 92],
    neutral_matte: [148, 163, 184],
    neutral_silver: [172, 186, 204],
  };

  function sanitizeLabel(s) {
    return String(s ?? "").replace(/[\u0000-\u001F\u007F<>]/g, "").slice(0, 80);
  }

  function lerpAngleDeg(a0, a1, frac) {
    const diff = ((((a1 - a0) % 360) + 540) % 360) - 180;
    return a0 + diff * frac;
  }

  function classifyMotionTrace(trace) {
    if (!trace || !trace.keyframes || trace.keyframes.length === 0) {
      return { mode: "STATIC_SCENE", label: "Static Verified Scene", allowSubframeInterp: false, allowAngleInterp: false };
    }
    const kfs = trace.keyframes;
    let hasDiscreteYawJump = Boolean(trace.discrete_states_only);
    if (!hasDiscreteYawJump && !trace.continuous_rotation_verified) {
      for (let i = 1; i < kfs.length; i++) {
        const dAng = Math.abs(((((kfs[i].orientation_deg || 0) - (kfs[i - 1].orientation_deg || 0)) % 360) + 540) % 360 - 180);
        if (dAng >= 45.0) {
          hasDiscreteYawJump = true;
          break;
        }
      }
    }
    if (hasDiscreteYawJump) {
      return {
        mode: "VERIFIED_DISCRETE_STATES",
        label: "Verified Discrete States (snap only — intermediate angles not certified)",
        allowSubframeInterp: false,
        allowAngleInterp: false,
      };
    }
    if (trace.decision === "FEASIBLE" && trace.event_type === "MOTION_COMPLETE") {
      return {
        mode: "VERIFIED_CONTINUOUS_TRAJECTORY",
        label: "Verified Continuous Trajectory",
        allowSubframeInterp: true,
        allowAngleInterp: true,
      };
    }
    if (trace.decision === "BLOCKED" && trace.event_type === "COLLISION_WITNESS") {
      return {
        mode: "COLLISION_WITNESS_PREVIEW",
        label: "Collision Witness Preview (stops at witness; clear prefix not asserted)",
        allowSubframeInterp: true,
        allowAngleInterp: true,
      };
    }
    return {
      mode: "UNVERIFIED_VISUAL_APPROXIMATION",
      label: "Unverified Visual Approximation",
      allowSubframeInterp: false,
      allowAngleInterp: false,
    };
  }

  function percentile(sortedArr, p) {
    if (!sortedArr.length) return 0;
    const idx = Math.min(sortedArr.length - 1, Math.max(0, Math.floor((p / 100) * (sortedArr.length - 1))));
    return Number(sortedArr[idx].toFixed(2));
  }

  function createViewer(canvas, opts = {}) {
    const ctx = canvas.getContext("2d");
    const state = {
      scene: null,
      ghostScene: null,
      uncertaintyEnvelopes: [],
      trace: null,
      motionContract: classifyMotionTrace(null),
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
      stageMode: "blueprint", // "blueprint" | "studio" | "auto"
      showLabels: true,
      showDimensions: true,
      showGoalGhost: true,
      showClearanceLasers: true,
      showCbfEnvelope: true,
      autoOrbit: false,
      orbitRafId: null,
      orbitLastTs: 0,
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
      renderRafId: null,
      renderQueued: false,
      tweenRafId: null,
      lastTs: 0,
      hitRegions: [],
      dragging: false,
      didDrag: false,
      dragMode: "orbit",
      lastMouse: [0, 0],
      disposed: false,
      perf: {
        lastFrameStartMs: 0,
        frameIntervalsMs: [],
        drawDurationsMs: [],
        renderCount: 0,
        visibleObjects: 0,
        renderedFaces: 0,
        viewport: { w: 0, h: 0, dpr: 1 },
      },
    };

    const onSelect = opts.onSelect || (() => {});
    const onCameraChange = opts.onCameraChange || (() => {});
    const onPlayTick = opts.onPlayTick || (() => {});
    const onMotionContractChange = opts.onMotionContractChange || (() => {});

    if (canvas && canvas.setAttribute) {
      if (!canvas.hasAttribute("tabindex")) canvas.setAttribute("tabindex", "0");
      if (!canvas.hasAttribute("role")) canvas.setAttribute("role", "img");
      if (!canvas.hasAttribute("aria-label")) canvas.setAttribute("aria-label", "Interactive 3D mechanical twin viewport. Drag to orbit, Shift-drag to pan, scroll to zoom, double-click to focus part, Space to play.");
    }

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
      state.renderRafId = requestAnimationFrame(() => {
        state.renderRafId = null;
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

    function stopAutoOrbit() {
      state.autoOrbit = false;
      if (state.orbitRafId) {
        cancelAnimationFrame(state.orbitRafId);
        state.orbitRafId = null;
      }
    }

    function orbitTick(ts) {
      if (!state.autoOrbit || state.disposed || prefersReducedMotion()) {
        stopAutoOrbit();
        return;
      }
      const dt = state.orbitLastTs ? Math.min(0.05, (ts - state.orbitLastTs) / 1000) : 0;
      state.orbitLastTs = ts;
      state.yaw += dt * 0.36;
      render();
      emitCamera();
      state.orbitRafId = requestAnimationFrame(orbitTick);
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
      const startCam = { yaw: state.yaw, pitch: state.pitch, distance: state.distance, target: [...state.target] };
      if (goalCam.projection) state.projection = goalCam.projection;
      const t0 = performance.now();
      function step(now) {
        if (state.disposed) return;
        const u = Math.min(1, (now - t0) / durationMs);
        const e = 1 - Math.pow(1 - u, 3);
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
        if (u < 1) state.tweenRafId = requestAnimationFrame(step);
        else state.tweenRafId = null;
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
      state.perf.viewport = { w: Math.round(cssW), h: Math.round(cssH), dpr };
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
        if (aIn && bIn) out.push(b);
        else if (aIn && !bIn) {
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

    function compDims(comp) {
      const gp = comp.geometry_parameters || {};
      let wx = 24, dz = 24;
      if (comp.geometry_type === "rect") { wx = gp.width_mm || 24; dz = gp.height_mm || 24; }
      else if (comp.geometry_type === "circle") { wx = dz = 2 * (gp.radius_mm || 10); }
      else if (comp.geometry_type === "capsule") { wx = (gp.length_mm || 44) + 2 * (gp.radius_mm || 5); dz = 2 * (gp.radius_mm || 5); }
      const hy = Math.max(4, comp.height_interval_mm[1] - comp.height_interval_mm[0]);
      return { wx, hy, dz };
    }

    function boxCorners(comp, pos, angDeg) {
      const { wx, hy, dz } = compDims(comp);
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
        const fIdx = Math.max(0, Math.min(kfs.length - 1, state.playT * (kfs.length - 1)));
        const i0 = Math.floor(fIdx);
        const i1 = Math.min(kfs.length - 1, i0 + 1);
        const frac = state.motionContract.allowSubframeInterp ? (fIdx - i0) : 0.0;
        const snapIdx = state.motionContract.allowSubframeInterp ? i0 : Math.round(fIdx);
        if (!state.motionContract.allowSubframeInterp) {
          pos = [...kfs[snapIdx].position_mm];
          ang = kfs[snapIdx].orientation_deg || 0;
        } else {
          const p0 = kfs[i0].position_mm, p1 = kfs[i1].position_mm;
          pos = [p0[0] + (p1[0] - p0[0]) * frac, p0[1] + (p1[1] - p0[1]) * frac, p0[2] + (p1[2] - p0[2]) * frac];
          const a0 = kfs[i0].orientation_deg || 0, a1 = kfs[i1].orientation_deg || 0;
          ang = state.motionContract.allowAngleInterp ? lerpAngleDeg(a0, a1, frac) : a0;
        }
      }
      if (state.explode > 0 && comp.exploded_offset_mm) {
        pos[0] += comp.exploded_offset_mm[0] * state.explode;
        pos[1] += comp.exploded_offset_mm[1] * state.explode;
        pos[2] += comp.exploded_offset_mm[2] * state.explode;
      }
      return { pos, ang };
    }

    function computeSceneFloorY() {
      if (!state.scene || !state.scene.components || !state.scene.components.length) return null;
      let minY = Infinity;
      for (const comp of state.scene.components) {
        if (state.hiddenIds.has(comp.component_id)) continue;
        const hy = Math.max(4, comp.height_interval_mm[1] - comp.height_interval_mm[0]);
        const bottomY = comp.position_mm[1] - hy / 2;
        if (Number.isFinite(bottomY) && bottomY < minY) minY = bottomY;
      }
      return Number.isFinite(minY) ? minY : null;
    }

    const FACE_IDX = [
      [4, 5, 6, 7], [1, 0, 3, 2], [3, 7, 6, 2],
      [0, 1, 5, 4], [5, 1, 2, 6], [0, 4, 7, 3],
    ];

    const LIGHT_KEY = [0.46, 0.78, 0.42];
    const LIGHT_RIM = [-0.55, 0.42, -0.72];

    function faceLightingFactor(p0, p1, p2) {
      const ux = p1[0] - p0[0], uy = p1[1] - p0[1], uz = p1[2] - p0[2];
      const vx = p2[0] - p0[0], vy = p2[1] - p0[1], vz = p2[2] - p0[2];
      let nx = uy * vz - uz * vy;
      let ny = uz * vx - ux * vz;
      let nz = ux * vy - uy * vx;
      const len = Math.hypot(nx, ny, nz) || 1;
      nx /= len; ny /= len; nz /= len;
      const diff = Math.max(0, nx * LIGHT_KEY[0] + ny * LIGHT_KEY[1] + nz * LIGHT_KEY[2]);
      const rim = Math.max(0, nx * LIGHT_RIM[0] + ny * LIGHT_RIM[1] + nz * LIGHT_RIM[2]);
      const hemi = 0.5 + 0.5 * ny;
      const spec = Math.pow(diff, 6) * 0.22;
      return 0.52 + 0.36 * diff + 0.14 * hemi + 0.12 * rim + spec;
    }

    function collectSceneFaces(sceneObj, isGhost, viewW, viewH) {
      const out = [];
      let visCount = 0;
      for (const comp of sceneObj.components) {
        if (!isGhost && state.hiddenIds.has(comp.component_id)) continue;
        const { pos, ang } = isGhost ? { pos: [...comp.position_mm], ang: comp.orientation_deg || 0 } : effectiveTransform(comp);
        if (state.clipAxis === "x" && pos[0] > state.clipValue) continue;
        if (state.clipAxis === "y" && pos[1] > state.clipValue) continue;
        if (state.clipAxis === "z" && pos[2] > state.clipValue) continue;
        if (!isGhost) visCount += 1;

        const pts3 = boxCorners(comp, pos, ang);
        const camPts = pts3.map(p => worldToCam(p[0], p[1], p[2]));

        let baseRgb = MAT_COLORS[comp.material_hint] || MAT_COLORS.neutral_silver;
        if (isGhost) baseRgb = [100, 116, 139];
        else if (state.selectedId === comp.component_id) baseRgb = [56, 142, 255];
        else if (state.highlightChangedIds.has(comp.component_id)) baseRgb = [245, 118, 22];
        else if (state.trace && state.trace.decision === "BLOCKED" && state.trace.obstacle_id === comp.component_id) baseRgb = [235, 52, 72];
        else if (comp.role === "target") baseRgb = [37, 112, 245];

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
          const boost = isHovered ? 1.14 : 1.0;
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
      if (!isGhost) state.perf.visibleObjects = visCount;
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

    function isDarkStage() {
      if (state.stageMode === "blueprint") return true;
      if (state.stageMode === "studio") return false;
      const theme = document.documentElement.getAttribute("data-theme") || "white";
      return theme === "gold" || theme === "classic" || theme === "rgb";
    }

    function drawStudioBackdrop(w, h) {
      const isDark = isDarkStage();
      const grad = ctx.createRadialGradient(w * 0.5, h * 0.42, 24, w * 0.5, h * 0.5, Math.max(w, h) * 0.78);
      if (isDark) {
        grad.addColorStop(0, "#172542");
        grad.addColorStop(0.55, "#0F172A");
        grad.addColorStop(1, "#070B16");
      } else {
        grad.addColorStop(0, "#FFFFFF");
        grad.addColorStop(0.65, "#EFF4FB");
        grad.addColorStop(1, "#DCE6F4");
      }
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, w, h);
      return isDark;
    }

    function drawContactShadows(w, h, isDark, floorY) {
      if (!state.scene || floorY === null || state.wireframe || state.displayMode === "wireframe") return;
      const baseAlpha = isDark ? 0.42 : 0.14;
      for (const comp of state.scene.components) {
        if (state.hiddenIds.has(comp.component_id)) continue;
        const { pos, ang } = effectiveTransform(comp);
        const hy = Math.max(4, comp.height_interval_mm[1] - comp.height_interval_mm[0]);
        const elev = Math.max(0, (pos[1] - hy / 2) - floorY);
        if (elev > 80) continue;
        const fade = Math.max(0.18, 1 - elev / 80);
        const pts3 = boxCorners(comp, pos, ang);
        // Slightly expanded soft contact shadow offset toward key light opposite
        const shadowY = floorY + 0.12;
        const baseCam = [pts3[0], pts3[1], pts3[5], pts3[4]].map(p => worldToCam(p[0] - 2.5, shadowY, p[2] - 2.5));
        const clipped = clipPolyNearPlane(baseCam);
        if (clipped.length < 3) continue;
        const poly2 = clipped.map(cp => projectCam(cp, w, h));
        ctx.fillStyle = isDark
          ? `rgba(0, 0, 0, ${(baseAlpha * fade).toFixed(3)})`
          : `rgba(15, 23, 42, ${(baseAlpha * fade).toFixed(3)})`;
        ctx.beginPath();
        ctx.moveTo(poly2[0].sx, poly2[0].sy);
        for (let i = 1; i < poly2.length; i++) ctx.lineTo(poly2[i].sx, poly2[i].sy);
        ctx.closePath();
        ctx.fill();
      }
    }

    function drawGoalGhostAndMotionCorridor(w, h, isDark) {
      if (!state.trace || !state.trace.keyframes || state.trace.keyframes.length < 2 || !state.scene) return;
      const kfs = state.trace.keyframes;
      const isFeas = state.trace.decision === "FEASIBLE";
      const mainCol = isFeas ? "#10B981" : "#F43F5E";
      const glowCol = isFeas ? "rgba(16, 185, 129, 0.22)" : "rgba(244, 63, 94, 0.24)";
      const kpts = kfs.map(k => projectPoint(k.position_mm[0], k.position_mm[1], k.position_mm[2], w, h)).filter(p => !p.clipped);

      if (kpts.length > 1) {
        // Soft luminous corridor ribbon
        ctx.save();
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        ctx.moveTo(kpts[0].sx, kpts[0].sy);
        for (let i = 1; i < kpts.length; i++) ctx.lineTo(kpts[i].sx, kpts[i].sy);
        ctx.strokeStyle = glowCol;
        ctx.lineWidth = 12;
        ctx.stroke();

        // Crisp dashed trajectory centerline
        ctx.strokeStyle = mainCol;
        ctx.lineWidth = 2.6;
        ctx.setLineDash([7, 5]);
        ctx.stroke();
        ctx.setLineDash([]);

        // Directional arrowhead at midpoint and endpoint
        const last = kpts[kpts.length - 1];
        const prev = kpts[kpts.length - 2];
        const ang = Math.atan2(last.sy - prev.sy, last.sx - prev.sx);
        ctx.fillStyle = mainCol;
        ctx.beginPath();
        ctx.moveTo(last.sx, last.sy);
        ctx.lineTo(last.sx - 11 * Math.cos(ang - 0.42), last.sy - 11 * Math.sin(ang - 0.42));
        ctx.lineTo(last.sx - 11 * Math.cos(ang + 0.42), last.sy - 11 * Math.sin(ang + 0.42));
        ctx.closePath();
        ctx.fill();

        // Start & end beacons
        ctx.beginPath();
        ctx.arc(kpts[0].sx, kpts[0].sy, 4.5, 0, Math.PI * 2);
        ctx.fillStyle = "#38BDF8";
        ctx.fill();
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 1.4;
        ctx.stroke();

        if (!isFeas) {
          // Concentric collision witness beacon rings
          ctx.beginPath();
          ctx.arc(last.sx, last.sy, 15, 0, Math.PI * 2);
          ctx.strokeStyle = "rgba(244, 63, 94, 0.42)";
          ctx.lineWidth = 1.6;
          ctx.stroke();
          ctx.beginPath();
          ctx.arc(last.sx, last.sy, 9.5, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(244, 63, 94, 0.18)";
          ctx.fill();
          ctx.strokeStyle = "#F43F5E";
          ctx.lineWidth = 2.2;
          ctx.stroke();
        }
        ctx.restore();
      }

      // Goal pose translucent wireframe ghost of the moving component
      if (state.showGoalGhost && state.playT < 0.92) {
        const comp = state.scene.components.find(c => c.component_id === state.trace.component_id);
        if (comp && !state.hiddenIds.has(comp.component_id)) {
          const endKf = kfs[kfs.length - 1];
          const corners = boxCorners(comp, endKf.position_mm, endKf.orientation_deg || 0);
          const proj = corners.map(p => projectPoint(p[0], p[1], p[2], w, h));
          if (proj.every(p => !p.clipped)) {
            const edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
            ctx.save();
            ctx.strokeStyle = isFeas ? "rgba(16, 185, 129, 0.72)" : "rgba(244, 63, 94, 0.78)";
            ctx.lineWidth = 1.4;
            ctx.setLineDash([4, 3]);
            for (const [a, b] of edges) {
              ctx.beginPath();
              ctx.moveTo(proj[a].sx, proj[a].sy);
              ctx.lineTo(proj[b].sx, proj[b].sy);
              ctx.stroke();
            }
            ctx.setLineDash([]);
            // Ghost label
            const topCenter = projectPoint(endKf.position_mm[0], endKf.position_mm[1] + compDims(comp).hy / 2 + 6, endKf.position_mm[2], w, h);
            if (!topCenter.clipped) {
              ctx.font = "700 9.5px ui-monospace, Menlo, monospace";
              const gtxt = isFeas ? "GOAL POSE ✓" : "COLLISION WITNESS ×";
              const gtw = ctx.measureText(gtxt).width + 10;
              ctx.fillStyle = isFeas ? "rgba(16,185,129,0.22)" : "rgba(244,63,94,0.25)";
              ctx.strokeStyle = mainCol;
              ctx.lineWidth = 1;
              ctx.beginPath();
              if (ctx.roundRect) ctx.roundRect(topCenter.sx - gtw / 2, topCenter.sy - 14, gtw, 16, 4);
              else ctx.rect(topCenter.sx - gtw / 2, topCenter.sy - 14, gtw, 16);
              ctx.fill();
              ctx.stroke();
              ctx.fillStyle = isDark ? "#F8FAFC" : "#0F172A";
              ctx.fillText(gtxt, topCenter.sx - gtw / 2 + 5, topCenter.sy - 3);
            }
            ctx.restore();
          }
        }
      }
    }

    function drawDimensionCalipers(w, h, isDark) {
      if (!state.showDimensions || !state.scene) return;
      const comp = state.scene.components.find(c => c.component_id === state.selectedId)
        || state.scene.components.find(c => c.role === "target")
        || state.scene.components[0];
      if (!comp || state.hiddenIds.has(comp.component_id)) return;
      const { pos, ang } = effectiveTransform(comp);
      const { wx, hy, dz } = compDims(comp);
      const corners = boxCorners(comp, pos, ang);
      // Bottom front edge (0->1) for Width (W), bottom side edge (1->5) for Depth (D)
      const p0 = projectPoint(corners[0][0], corners[0][1] - 2, corners[0][2] - 8, w, h);
      const p1 = projectPoint(corners[1][0], corners[1][1] - 2, corners[1][2] - 8, w, h);
      const p5 = projectPoint(corners[5][0] + 8, corners[5][1] - 2, corners[5][2], w, h);
      const p1s = projectPoint(corners[1][0] + 8, corners[1][1] - 2, corners[1][2], w, h);

      ctx.save();
      const dimCol = isDark ? "#38BDF8" : "#0284C7";
      ctx.strokeStyle = dimCol;
      ctx.fillStyle = dimCol;
      ctx.lineWidth = 1.25;
      ctx.font = "700 9.5px ui-monospace, Menlo, monospace";

      if (!p0.clipped && !p1.clipped && Math.hypot(p1.sx - p0.sx, p1.sy - p0.sy) > 26) {
        ctx.beginPath(); ctx.moveTo(p0.sx, p0.sy); ctx.lineTo(p1.sx, p1.sy); ctx.stroke();
        const mx = (p0.sx + p1.sx) / 2, my = (p0.sy + p1.sy) / 2;
        const lbl = `W ${Math.round(wx)} mm`;
        const lw = ctx.measureText(lbl).width + 8;
        ctx.fillStyle = isDark ? "rgba(15,23,42,0.85)" : "rgba(255,255,255,0.92)";
        ctx.fillRect(mx - lw / 2, my - 7, lw, 14);
        ctx.fillStyle = dimCol;
        ctx.fillText(lbl, mx - lw / 2 + 4, my + 3);
      }
      if (!p1s.clipped && !p5.clipped && Math.hypot(p5.sx - p1s.sx, p5.sy - p1s.sy) > 24) {
        ctx.beginPath(); ctx.moveTo(p1s.sx, p1s.sy); ctx.lineTo(p5.sx, p5.sy); ctx.stroke();
        const mx = (p1s.sx + p5.sx) / 2, my = (p1s.sy + p5.sy) / 2;
        const lbl = `D ${Math.round(dz)} mm · H ${Math.round(hy)} mm`;
        const lw = ctx.measureText(lbl).width + 8;
        ctx.fillStyle = isDark ? "rgba(15,23,42,0.85)" : "rgba(255,255,255,0.92)";
        ctx.fillRect(mx - lw / 2, my - 7, lw, 14);
        ctx.fillStyle = dimCol;
        ctx.fillText(lbl, mx - lw / 2 + 4, my + 3);
      }
      ctx.restore();
    }

    function drawComponentCalloutLabels(w, h, isDark, occupiedBoxes = []) {
      if (!state.showLabels || !state.scene) return;
      ctx.save();
      ctx.font = "600 10px -apple-system, BlinkMacSystemFont, Inter, sans-serif";
      const placed = occupiedBoxes.map(b => ({ x: b.x, y: b.y, w: b.w, h: b.h }));
      const overlaps = (rx, ry, rw, rh) => placed.some(b =>
        rx < b.x + b.w + 4 && rx + rw + 4 > b.x && ry < b.y + b.h + 3 && ry + rh + 3 > b.y
      );
      for (const comp of state.scene.components) {
        if (state.hiddenIds.has(comp.component_id)) continue;
        const { pos } = effectiveTransform(comp);
        const { wx, hy, dz } = compDims(comp);
        const isFloorLike = /floor|base|plate|deck/i.test(comp.label || comp.component_id || "") || (wx > 140 && dz > 100 && hy <= 12);
        const ax = isFloorLike ? pos[0] - wx * 0.36 : pos[0];
        const az = isFloorLike ? pos[2] + dz * 0.34 : pos[2];
        const anchor = projectPoint(ax, pos[1] + hy / 2, az, w, h);
        if (anchor.clipped || anchor.sx < 20 || anchor.sx > w - 20 || anchor.sy < 44 || anchor.sy > h - 36) continue;
        const isSel = state.selectedId === comp.component_id || state.hoveredId === comp.component_id;
        const txt = sanitizeLabel(comp.label).slice(0, 22);
        const tw = ctx.measureText(txt).width + 12;
        const th = 17;
        const lx = Math.max(10, Math.min(w - tw - 10, anchor.sx - tw / 2));
        let ly = anchor.sy - 26;
        if (!isSel && overlaps(lx, ly, tw, th)) {
          // Try nudging upward or downward once before skipping
          if (ly - 20 > 38 && !overlaps(lx, ly - 20, tw, th)) ly -= 20;
          else if (ly + 42 < h - 38 && !overlaps(lx, ly + 42, tw, th)) ly += 42;
          else continue;
        }
        placed.push({ x: lx, y: ly, w: tw, h: th });

        // Leader pin
        ctx.strokeStyle = isSel ? "#38BDF8" : (isDark ? "rgba(148,163,184,0.55)" : "rgba(71,85,105,0.45)");
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(anchor.sx, anchor.sy);
        ctx.lineTo(anchor.sx, ly > anchor.sy ? ly : ly + th - 1);
        ctx.stroke();

        // Tag pill
        ctx.fillStyle = isSel
          ? "rgba(37, 99, 235, 0.92)"
          : (isDark ? "rgba(15, 23, 42, 0.84)" : "rgba(255, 255, 255, 0.90)");
        ctx.strokeStyle = isSel ? "#93C5FD" : (isDark ? "rgba(148, 163, 184, 0.34)" : "rgba(15, 23, 42, 0.16)");
        ctx.beginPath();
        if (ctx.roundRect) ctx.roundRect(lx, ly, tw, th, 5);
        else ctx.rect(lx, ly, tw, th);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = isSel ? "#FFFFFF" : (isDark ? "#E2E8F0" : "#0F172A");
        ctx.fillText(txt, lx + 6, ly + 12);
      }
      ctx.restore();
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

    function recordPerf(tStart, tEnd, faceCount) {
      const p = state.perf;
      if (p.lastFrameStartMs > 0) {
        const dt = tStart - p.lastFrameStartMs;
        if (dt > 0 && dt < 2000) {
          p.frameIntervalsMs.push(dt);
          if (p.frameIntervalsMs.length > MAX_PERF_SAMPLES) p.frameIntervalsMs.shift();
        }
      }
      p.lastFrameStartMs = tStart;
      p.drawDurationsMs.push(Math.max(0, tEnd - tStart));
      if (p.drawDurationsMs.length > MAX_PERF_SAMPLES) p.drawDurationsMs.shift();
      p.renderCount += 1;
      p.renderedFaces = faceCount;
      try { window.__AG_VIEWER_PERF__ = getPerfStats(); } catch (_) {}
    }

    function getPerfStats() {
      const p = state.perf;
      const intervals = [...p.frameIntervalsMs].sort((a, b) => a - b);
      const draws = [...p.drawDurationsMs].sort((a, b) => a - b);
      return {
        render_count: p.renderCount,
        interval_samples: intervals.length,
        p50_interval_ms: percentile(intervals, 50),
        p95_interval_ms: percentile(intervals, 95),
        max_interval_ms: intervals.length ? Number(intervals[intervals.length - 1].toFixed(2)) : 0,
        frames_over_16_7ms: intervals.filter(v => v > 16.7).length,
        frames_over_33_3ms: intervals.filter(v => v > 33.3).length,
        p50_draw_ms: percentile(draws, 50),
        p95_draw_ms: percentile(draws, 95),
        max_draw_ms: draws.length ? Number(draws[draws.length - 1].toFixed(2)) : 0,
        visible_objects: p.visibleObjects,
        rendered_faces: p.renderedFaces,
        viewport: { ...p.viewport },
        motion_contract: state.motionContract.mode,
      };
    }

    function resetPerfStats() {
      state.perf.lastFrameStartMs = 0;
      state.perf.frameIntervalsMs = [];
      state.perf.drawDurationsMs = [];
      state.perf.renderCount = 0;
    }

    function drawCbfSafetyEnvelope(w, h, isDark, floorY) {
      if (!state.showCbfEnvelope || !state.scene) return;
      const tgt = state.scene.components.find(c => c.role === "target" || c.movable) || state.scene.components[0];
      if (!tgt || state.hiddenIds.has(tgt.component_id)) return;
      const { pos } = effectiveTransform(tgt);
      const { wx, dz } = compDims(tgt);
      const rx = wx * 0.5 + 16;
      const rz = dz * 0.5 + 16;
      const yPlane = floorY !== null ? floorY + 0.6 : pos[1];
      const isFeas = state.scene?.verification_summary?.independent_decision !== "BLOCKED";
      const ringCol = isFeas ? "#06B6D4" : "#F43F5E";
      const pts = [];
      const segs = 40;
      for (let i = 0; i <= segs; i++) {
        const a = (Math.PI * 2 * i) / segs;
        const p = projectPoint(pos[0] + Math.cos(a) * rx, yPlane, pos[2] + Math.sin(a) * rz, w, h);
        if (!p.clipped) pts.push(p);
      }
      if (pts.length < 6) return;
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(pts[0].sx, pts[0].sy);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].sx, pts[i].sy);
      ctx.closePath();
      ctx.fillStyle = isFeas ? "rgba(6, 182, 212, 0.08)" : "rgba(244, 63, 94, 0.10)";
      ctx.fill();
      ctx.strokeStyle = ringCol;
      ctx.lineWidth = 1.6;
      ctx.setLineDash([6, 4]);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }

    function drawClearanceLasers(w, h, isDark) {
      const laserBoxes = [];
      if (!state.showClearanceLasers || !state.scene) return laserBoxes;
      const tgt = state.scene.components.find(c => c.role === "target" || c.movable) || state.scene.components[0];
      if (!tgt || state.hiddenIds.has(tgt.component_id)) return laserBoxes;
      const tTf = effectiveTransform(tgt);
      const tD = compDims(tgt);
      const allFixed = state.scene.components.filter(c => c.component_id !== tgt.component_id && !state.hiddenIds.has(c.component_id));
      if (!allFixed.length) return laserBoxes;
      // Prefer lateral obstacles overlapping target in vertical Y (excludes Floor/base slabs underneath target)
      const lateralFixed = allFixed.filter(obs => {
        const oTf = effectiveTransform(obs);
        const oD = compDims(obs);
        const isFloorLike = /floor|base|plate|deck/i.test(obs.label || obs.component_id || "");
        const yOverlap = Math.abs(oTf.pos[1] - tTf.pos[1]) < (tD.hy / 2 + oD.hy / 2) - 0.1;
        return !isFloorLike && yOverlap;
      });
      const fixed = lateralFixed.length ? lateralFixed : allFixed;

      const candidates = fixed.map(obs => {
        const oTf = effectiveTransform(obs);
        const oD = compDims(obs);
        const dx = oTf.pos[0] - tTf.pos[0];
        const dz = oTf.pos[2] - tTf.pos[2];
        const gapX = Math.abs(dx) - (tD.wx / 2 + oD.wx / 2);
        const gapZ = Math.abs(dz) - (tD.dz / 2 + oD.dz / 2);
        const signedGap = Math.max(gapX, gapZ);
        const centerDist = Math.hypot(dx, dz);
        return { obs, oTf, oD, dx, dz, gapX, gapZ, signedGap, centerDist };
      }).sort((a, b) => a.signedGap - b.signedGap).slice(0, 2);

      ctx.save();
      ctx.font = "700 9.5px ui-monospace, Menlo, monospace";
      for (const item of candidates) {
        const useX = item.gapX >= item.gapZ;
        const signX = item.dx >= 0 ? 1 : -1;
        const signZ = item.dz >= 0 ? 1 : -1;
        const yMid = tTf.pos[1] + 2;
        const pA3 = useX
          ? [tTf.pos[0] + signX * (tD.wx / 2), yMid, tTf.pos[2]]
          : [tTf.pos[0], yMid, tTf.pos[2] + signZ * (tD.dz / 2)];
        const pB3 = useX
          ? [item.oTf.pos[0] - signX * (item.oD.wx / 2), yMid, tTf.pos[2]]
          : [tTf.pos[0], yMid, item.oTf.pos[2] - signZ * (item.oD.dz / 2)];
        const pA = projectPoint(pA3[0], pA3[1], pA3[2], w, h);
        const pB = projectPoint(pB3[0], pB3[1], pB3[2], w, h);
        if (pA.clipped || pB.clipped) continue;
        const isClear = item.signedGap > 0.05;
        const col = isClear ? "#10B981" : "#F43F5E";
        ctx.strokeStyle = col;
        ctx.lineWidth = 2.0;
        ctx.beginPath(); ctx.moveTo(pA.sx, pA.sy); ctx.lineTo(pB.sx, pB.sy); ctx.stroke();
        ctx.fillStyle = col;
        ctx.beginPath(); ctx.arc(pA.sx, pA.sy, 3, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(pB.sx, pB.sy, 3, 0, Math.PI * 2); ctx.fill();
        const mx = (pA.sx + pB.sx) / 2, my = (pA.sy + pB.sy) / 2 - 8;
        const lbl = `${item.signedGap >= 0 ? "+" : ""}${item.signedGap.toFixed(1)} mm`;
        const lw = ctx.measureText(lbl).width + 10;
        const bx = mx - lw / 2, by = my - 8;
        laserBoxes.push({ x: bx, y: by, w: lw, h: 15 });
        ctx.fillStyle = isDark ? "rgba(15,23,42,0.88)" : "rgba(255,255,255,0.94)";
        ctx.strokeStyle = col;
        ctx.lineWidth = 1;
        ctx.beginPath();
        if (ctx.roundRect) ctx.roundRect(bx, by, lw, 15, 4);
        else ctx.rect(bx, by, lw, 15);
        ctx.fill(); ctx.stroke();
        ctx.fillStyle = isClear ? (isDark ? "#6EE7B7" : "#047857") : (isDark ? "#FDA4AF" : "#BE123C");
        ctx.fillText(lbl, bx + 5, my + 3);
      }
      ctx.restore();
      return laserBoxes;
    }

    function render() {
      if (state.disposed || !ctx) return;
      const tStart = performance.now();
      const dims = syncDpi() || { w: canvas.width, h: canvas.height };
      const w = dims.w, h = dims.h;
      ctx.clearRect(0, 0, w, h);
      const isDark = drawStudioBackdrop(w, h);
      state.hitRegions = [];

      const floorY = computeSceneFloorY();
      const gridY = floorY !== null ? floorY : 0;

      if (state.showGrid && state.scene) {
        const cx = state.target[0], cz = state.target[2];
        ctx.font = "600 9px ui-monospace, Menlo, monospace";
        for (let g = -180; g <= 180; g += 20) {
          const isAxis = g === 0;
          const isMajor = g % 60 === 0;
          ctx.strokeStyle = isAxis
            ? (isDark ? "rgba(56,189,248,0.52)" : "rgba(37,99,235,0.36)")
            : (isDark
              ? (isMajor ? "rgba(148,163,184,0.24)" : "rgba(148,163,184,0.08)")
              : (isMajor ? "rgba(71,85,105,0.24)" : "rgba(71,85,105,0.08)"));
          ctx.lineWidth = isAxis ? 1.5 : (isMajor ? 1.0 : 0.65);
          const p1 = projectPoint(cx + g, gridY, cz - 180, w, h), p2 = projectPoint(cx + g, gridY, cz + 180, w, h);
          if (!p1.clipped && !p2.clipped) { ctx.beginPath(); ctx.moveTo(p1.sx, p1.sy); ctx.lineTo(p2.sx, p2.sy); ctx.stroke(); }
          const q1 = projectPoint(cx - 180, gridY, cz + g, w, h), q2 = projectPoint(cx + 180, gridY, cz + g, w, h);
          if (!q1.clipped && !q2.clipped) { ctx.beginPath(); ctx.moveTo(q1.sx, q1.sy); ctx.lineTo(q2.sx, q2.sy); ctx.stroke(); }
          if (isMajor && g !== 0 && !p2.clipped && p2.sx > 30 && p2.sx < w - 30 && p2.sy > 30 && p2.sy < h - 30) {
            ctx.fillStyle = isDark ? "rgba(148,163,184,0.55)" : "rgba(71,85,105,0.55)";
            ctx.fillText(`${g > 0 ? "+" : ""}${g}`, p2.sx - 10, p2.sy + 10);
          }
        }
      }

      if (!state.scene) {
        recordPerf(tStart, performance.now(), 0);
        return;
      }
      drawContactShadows(w, h, isDark, floorY);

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
          const alpha = f.isEnvelope ? 0.16 : (f.isGhost ? 0.22 : (isXray ? 0.34 : 0.97));
          ctx.fillStyle = `rgba(${f.rgb[0]},${f.rgb[1]},${f.rgb[2]},${alpha})`;
          ctx.fill();
        }
        ctx.strokeStyle = f.isEnvelope
          ? "rgba(245,158,11,0.82)"
          : (f.isGhost
            ? "rgba(100,116,139,0.5)"
            : (state.selectedId === f.compId
              ? "#60A5FA"
              : (f.isHovered
                ? "#38BDF8"
                : (isTech ? (isDark ? "rgba(226,232,240,0.88)" : "rgba(15,23,42,0.92)") : (isDark ? "rgba(226,232,240,0.34)" : "rgba(15,23,42,0.36)")))));
        ctx.lineWidth = state.selectedId === f.compId ? 2.3 : (f.isHovered ? 1.9 : (isTech ? 1.5 : 1.05));
        if (f.isEnvelope) ctx.setLineDash([4, 3]);
        ctx.stroke();
        ctx.setLineDash([]);
        if (!f.isGhost && !f.isEnvelope) {
          state.hitRegions.push({ compId: f.compId, poly: f.poly, depth: f.depth });
        }
      }

      if (state.clearanceSlice && state.clearanceSlice.samples) {
        for (const s of state.clearanceSlice.samples) {
          const [bx, by, bz] = s.pos_mm;
          const pt = projectPoint(bx, bz, -by, w, h);
          if (pt.clipped) continue;
          ctx.fillStyle = s.status === "FEASIBLE" ? "rgba(16,185,129,0.78)" : "rgba(244,63,94,0.68)";
          ctx.beginPath(); ctx.arc(pt.sx, pt.sy, 2.8, 0, Math.PI * 2); ctx.fill();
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
      drawPath(state.altPathCert, "#F59E0B", true, w, h);
      drawCbfSafetyEnvelope(w, h, isDark, floorY);
      drawGoalGhostAndMotionCorridor(w, h, isDark);
      const laserBoxes = drawClearanceLasers(w, h, isDark);
      drawDimensionCalipers(w, h, isDark);
      drawComponentCalloutLabels(w, h, isDark, laserBoxes);

      // Top-Left Rich Selected/Hovered Part HUD Pill
      const hudId = state.hoveredId || state.selectedId;
      if (hudId && state.scene) {
        const hc = state.scene.components.find(c => c.component_id === hudId);
        if (hc) {
          const { wx, hy, dz } = compDims(hc);
          const txt = `${sanitizeLabel(hc.label)} · ${sanitizeLabel(hc.role)} · ${Math.round(wx)}×${Math.round(dz)}×${Math.round(hy)} mm`;
          ctx.font = "600 11px -apple-system, BlinkMacSystemFont, Inter, sans-serif";
          const tw = Math.min(w - 24, ctx.measureText(txt).width + 22);
          ctx.fillStyle = isDark ? "rgba(15, 23, 42, 0.84)" : "rgba(255, 255, 255, 0.92)";
          ctx.strokeStyle = isDark ? "rgba(56, 189, 248, 0.42)" : "rgba(37, 99, 235, 0.28)";
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          if (ctx.roundRect) ctx.roundRect(12, 12, tw, 26, 7);
          else ctx.rect(12, 12, tw, 26);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = isDark ? "#F1F5F9" : "#0F172A";
          ctx.fillText(txt, 22, 29);
        }
      }

      // Top-Right Verdict & Certified Status Badge
      const dec = state.scene?.verification_summary?.independent_decision || "";
      if (dec) {
        const isFeas = dec === "FEASIBLE";
        const bTxt = isFeas ? "✓ DUAL-ENGINE FEASIBLE" : "× DUAL-ENGINE BLOCKED";
        ctx.font = "700 10.5px ui-monospace, Menlo, monospace";
        const bw = ctx.measureText(bTxt).width + 18;
        ctx.fillStyle = isFeas ? "rgba(16, 185, 129, 0.20)" : "rgba(244, 63, 94, 0.22)";
        ctx.strokeStyle = isFeas ? "#10B981" : "#F43F5E";
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        if (ctx.roundRect) ctx.roundRect(w - bw - 12, 12, bw, 24, 999);
        else ctx.rect(w - bw - 12, 12, bw, 24);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = isFeas ? (isDark ? "#6EE7B7" : "#047857") : (isDark ? "#FDA4AF" : "#BE123C");
        ctx.fillText(bTxt, w - bw - 3, 28);
      }

      // Bottom-Right Live Camera Telemetry Pill
      const yawDeg = Math.round(((state.yaw * 180 / Math.PI) % 360 + 360) % 360);
      const pitchDeg = Math.round(state.pitch * 180 / Math.PI);
      const camTxt = `Yaw ${yawDeg}° · Pitch ${pitchDeg}° · Dist ${Math.round(state.distance)} mm · ${state.projection === "orthographic" ? "ORTHO" : "PERSP"}`;
      ctx.font = "600 10px ui-monospace, Menlo, monospace";
      const cw = ctx.measureText(camTxt).width + 16;
      ctx.fillStyle = isDark ? "rgba(15, 23, 42, 0.78)" : "rgba(255, 255, 255, 0.86)";
      ctx.strokeStyle = isDark ? "rgba(148, 163, 184, 0.25)" : "rgba(15, 23, 42, 0.14)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      if (ctx.roundRect) ctx.roundRect(w - cw - 12, h - 32, cw, 22, 6);
      else ctx.rect(w - cw - 12, h - 32, cw, 22);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = isDark ? "#CBD5E1" : "#334155";
      ctx.fillText(camTxt, w - cw - 4, h - 18);

      // Orientation Triad (bottom-left)
      const ox = 44, oy = h - 40;
      const axes = [["X", [26, 0, 0], "#F87171"], ["Y", [0, 26, 0], "#34D399"], ["Z", [0, 0, 26], "#60A5FA"]];
      for (const [lbl, vec, col] of axes) {
        const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
        const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
        const x1 = vec[0] * cy - vec[2] * sy;
        const z1 = vec[0] * sy + vec[2] * cy;
        const y2 = vec[1] * cp - z1 * sp;
        ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ox + x1, oy - y2);
        ctx.strokeStyle = col; ctx.lineWidth = 2.2; ctx.stroke();
        ctx.fillStyle = col; ctx.font = "bold 11px monospace";
        ctx.fillText(lbl, ox + x1 * 1.22 - 3, oy - y2 * 1.22 + 3);
      }

      recordPerf(tStart, performance.now(), faces.length);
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
      stopAutoOrbit();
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
      if (state.hoveredId !== null) { state.hoveredId = null; scheduleRender(); }
    }
    function onClick(e) {
      if (state.didDrag) return;
      const hit = hitTest(e.clientX, e.clientY);
      if (hit) { state.selectedId = hit; scheduleRender(); onSelect(state.selectedId); }
    }
    function onDblClick(e) {
      const hit = hitTest(e.clientX, e.clientY);
      if (hit && state.scene) {
        state.selectedId = hit;
        const comp = state.scene.components.find(c => c.component_id === hit);
        if (comp) animateCameraTo({ yaw: state.yaw, pitch: state.pitch, distance: 185, target: [...comp.position_mm] });
        onSelect(hit);
      }
    }
    function onContextMenu(e) { e.preventDefault(); }
    function onWheel(e) {
      e.preventDefault();
      cancelCameraTween();
      state.distance = Math.max(90, Math.min(900, state.distance + e.deltaY * 0.32));
      scheduleRender();
      emitCamera();
    }
    function onTouchStart(e) {
      if (!e.touches || e.touches.length !== 1) return;
      cancelCameraTween();
      stopAutoOrbit();
      const t = e.touches[0];
      state.dragging = true; state.didDrag = false; state.dragMode = "orbit";
      state.lastMouse = [t.clientX, t.clientY];
    }
    function onTouchMove(e) {
      if (!state.dragging || !e.touches || e.touches.length !== 1) return;
      const t = e.touches[0];
      const dx = t.clientX - state.lastMouse[0], dy = t.clientY - state.lastMouse[1];
      if (Math.hypot(dx, dy) > 2) { state.didDrag = true; e.preventDefault(); }
      state.lastMouse = [t.clientX, t.clientY];
      state.yaw += dx * 0.012;
      state.pitch = Math.max(-1.48, Math.min(1.52, state.pitch + dy * 0.012));
      scheduleRender();
      emitCamera();
    }
    function onTouchEnd(e) {
      if (state.dragging && !state.didDrag && e.changedTouches && e.changedTouches.length === 1) {
        const t = e.changedTouches[0];
        const hit = hitTest(t.clientX, t.clientY);
        if (hit) { state.selectedId = hit; scheduleRender(); onSelect(state.selectedId); }
      }
      state.dragging = false;
    }
    function onKeyDown(e) {
      if (e.target !== canvas) return;
      const step = 0.12;
      if (e.key === "ArrowLeft") { e.preventDefault(); cancelCameraTween(); state.yaw -= step; scheduleRender(); emitCamera(); }
      else if (e.key === "ArrowRight") { e.preventDefault(); cancelCameraTween(); state.yaw += step; scheduleRender(); emitCamera(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); cancelCameraTween(); state.pitch = Math.max(-1.48, state.pitch - step); scheduleRender(); emitCamera(); }
      else if (e.key === "ArrowDown") { e.preventDefault(); cancelCameraTween(); state.pitch = Math.min(1.52, state.pitch + step); scheduleRender(); emitCamera(); }
      else if (e.key === "+" || e.key === "=") { e.preventDefault(); cancelCameraTween(); state.distance = Math.max(90, state.distance - 24); scheduleRender(); emitCamera(); }
      else if (e.key === "-" || e.key === "_") { e.preventDefault(); cancelCameraTween(); state.distance = Math.min(900, state.distance + 24); scheduleRender(); emitCamera(); }
      else if (e.key === "[" || e.key === "]") {
        if (!state.scene || !state.scene.components.length) return;
        e.preventDefault();
        const ids = state.scene.components.filter(c => !state.hiddenIds.has(c.component_id)).map(c => c.component_id);
        if (!ids.length) return;
        const cur = ids.indexOf(state.selectedId);
        const next = e.key === "]" ? (cur + 1) % ids.length : (cur <= 0 ? ids.length - 1 : cur - 1);
        state.selectedId = ids[next]; scheduleRender(); onSelect(state.selectedId);
      } else if (e.key === "r" || e.key === "R") {
        e.preventDefault();
        if (state.scene && state.scene.camera_presets && state.scene.camera_presets[0]) {
          const p = state.scene.camera_presets[0];
          animateCameraTo({ yaw: p.yaw_deg * Math.PI / 180, pitch: p.pitch_deg * Math.PI / 180, distance: p.distance_mm, target: [...p.target_mm], projection: p.projection });
        }
      } else if (e.key === " ") {
        e.preventDefault();
        if (state.playing) { state.playing = false; if (state.rafId) cancelAnimationFrame(state.rafId); state.rafId = null; }
        else { state.playing = true; state.lastTs = 0; state.rafId = requestAnimationFrame(playTick); }
      }
    }
    function onVisibilityChange() {
      if (document.hidden) {
        if (state.playing) { state.playing = false; if (state.rafId) cancelAnimationFrame(state.rafId); state.rafId = null; }
        stopAutoOrbit();
        cancelCameraTween();
      }
    }

    let ro = null;
    if (canvas && canvas.addEventListener) {
      canvas.addEventListener("mousedown", onMouseDown);
      canvas.addEventListener("mouseleave", onMouseLeave);
      window.addEventListener("mousemove", onMouseMove);
      window.addEventListener("mouseup", onMouseUp);
      canvas.addEventListener("click", onClick);
      canvas.addEventListener("dblclick", onDblClick);
      canvas.addEventListener("contextmenu", onContextMenu);
      canvas.addEventListener("wheel", onWheel, { passive: false });
      canvas.addEventListener("touchstart", onTouchStart, { passive: true });
      canvas.addEventListener("touchmove", onTouchMove, { passive: false });
      canvas.addEventListener("touchend", onTouchEnd, { passive: true });
      canvas.addEventListener("keydown", onKeyDown);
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
        state.scene = scene;
        state.trace = trace;
        state.motionContract = classifyMotionTrace(trace);
        state.playT = 0.0;
        onMotionContractChange(state.motionContract);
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
      setStageMode(mode) { state.stageMode = mode; scheduleRender(); },
      setShowLabels(v) { state.showLabels = Boolean(v); scheduleRender(); },
      setShowDimensions(v) { state.showDimensions = Boolean(v); scheduleRender(); },
      setShowGoalGhost(v) { state.showGoalGhost = Boolean(v); scheduleRender(); },
      setShowClearanceLasers(v) { state.showClearanceLasers = Boolean(v); scheduleRender(); },
      setShowCbfEnvelope(v) { state.showCbfEnvelope = Boolean(v); scheduleRender(); },
      zoomBy(deltaMm) { cancelCameraTween(); state.distance = Math.max(90, Math.min(900, state.distance + Number(deltaMm || 0))); scheduleRender(); emitCamera(); },
      setAutoOrbit(v) {
        if (v && !prefersReducedMotion()) {
          state.autoOrbit = true;
          state.orbitLastTs = 0;
          if (!state.orbitRafId) state.orbitRafId = requestAnimationFrame(orbitTick);
        } else {
          stopAutoOrbit();
        }
      },
      captureSnapshotDataUrl() { render(); return canvas.toDataURL("image/png"); },
      setCameraPreset(name) {
        if (!state.scene) return;
        const p = (state.scene.camera_presets || []).find(x => x.name === name);
        if (!p) return;
        animateCameraTo({ yaw: p.yaw_deg * Math.PI / 180, pitch: p.pitch_deg * Math.PI / 180, distance: p.distance_mm, target: [...p.target_mm], projection: p.projection });
      },
      resetCamera() {
        if (state.scene && state.scene.camera_presets && state.scene.camera_presets[0]) {
          const p = state.scene.camera_presets[0];
          animateCameraTo({ yaw: p.yaw_deg * Math.PI / 180, pitch: p.pitch_deg * Math.PI / 180, distance: p.distance_mm, target: [...p.target_mm], projection: p.projection });
        }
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
      getMotionContract() { return { ...state.motionContract }; },
      getPerfStats,
      resetPerfStats,
      render,
      dispose() {
        state.disposed = true; state.playing = false;
        stopAutoOrbit();
        cancelCameraTween();
        if (state.rafId) { cancelAnimationFrame(state.rafId); state.rafId = null; }
        if (state.renderRafId) { cancelAnimationFrame(state.renderRafId); state.renderRafId = null; }
        state.renderQueued = false;
        if (ro) { ro.disconnect(); ro = null; }
        if (canvas && canvas.removeEventListener) {
          canvas.removeEventListener("mousedown", onMouseDown);
          canvas.removeEventListener("mouseleave", onMouseLeave);
          window.removeEventListener("mousemove", onMouseMove);
          window.removeEventListener("mouseup", onMouseUp);
          canvas.removeEventListener("click", onClick);
          canvas.removeEventListener("dblclick", onDblClick);
          canvas.removeEventListener("contextmenu", onContextMenu);
          canvas.removeEventListener("wheel", onWheel);
          canvas.removeEventListener("touchstart", onTouchStart);
          canvas.removeEventListener("touchmove", onTouchMove);
          canvas.removeEventListener("touchend", onTouchEnd);
          canvas.removeEventListener("keydown", onKeyDown);
          document.removeEventListener("visibilitychange", onVisibilityChange);
        }
      },
    };
  }
  return { createViewer, classifyMotionTrace, lerpAngleDeg };
})();
