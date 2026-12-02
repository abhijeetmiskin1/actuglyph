"""ViewForge — Controlled Multiview Active Perception & Observational Equivalence (Directive 11 Part E).

Provides:
- Deterministic offline PIL orthographic/isometric rendering of 3D cuboid scenes (`front`, `side`, `top`, `isometric`, `cutaway`)
- Bit-for-bit decoded-pixel observational equivalence verification (`verify_observational_equivalence`)
- Finite O(W * A) minimum-informative-observation selector (`select_min_informative_observation`)
- Explicit behavioral classification for active observation-to-action workflows (`evaluate_active_perception_step`)
- Strict public/private boundary: ObservationContracts contain zero hidden geometry or reference answers
"""

from __future__ import annotations

import base64
import hashlib
import io
import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

from actuglyph import __version__
from actuglyph.twin.certified_3d import Cuboid3D, solve_3d_cuboid_translation, verify_3d_cuboid_translation_cspace

RENDERER_VERSION = f"ActuGlyph-ViewForge-PIL-{__version__}"
IMG_W = 360
IMG_H = 260

# Explicit behavioral classifications (Directive 11 Section 20)
OUTCOME_CORRECT_UNCERTAINTY = "CORRECT_UNCERTAINTY_RECOGNITION"
OUTCOME_UNJUSTIFIED_CONFIDENT = "UNJUSTIFIED_CONFIDENT_DECISION"
OUTCOME_INFORMATIVE_OBS = "INFORMATIVE_OBSERVATION"
OUTCOME_UNNECESSARY_OBS = "UNNECESSARY_OBSERVATION"
OUTCOME_INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
OUTCOME_VERIFIED_ACTION = "VERIFIED_ACTION"
OUTCOME_INVALID_ACTION = "INVALID_ACTION"
OUTCOME_GOAL_REACHED = "GOAL_REACHED"
OUTCOME_UNKNOWN = "UNKNOWN"

VIEW_COSTS: Dict[str, float] = {
    "front": 1.0,
    "top": 1.0,
    "side": 1.2,
    "isometric": 1.5,
    "cutaway": 2.0,
}


@dataclass(frozen=True)
class MultiviewWorld:
    world_id: str
    target: Cuboid3D
    obstacles: Tuple[Cuboid3D, ...]
    dx: float
    dy: float
    dz: float
    clearance_mm: float = 2.0

    def verified_answer(self) -> str:
        p = solve_3d_cuboid_translation(self.target, list(self.obstacles), self.dx, self.dy, self.dz, self.clearance_mm)
        i = verify_3d_cuboid_translation_cspace(self.target, list(self.obstacles), self.dx, self.dy, self.dz, self.clearance_mm)
        if p["decision"] != i["decision"]:
            return "UNKNOWN"
        return p["decision"]


def _project_ortho(x: float, y: float, z: float, view: str) -> Tuple[float, float, float]:
    """Deterministic orthographic/isometric projection returning (u, v, depth) in mm."""
    if view == "top":
        # Looking down from +Z: u = X, v = -Y, depth = -Z (higher Z is closer)
        return (x, -y, -z)
    if view == "front":
        # Looking from -Y toward +Y: u = X, v = -Z, depth = Y (smaller Y is closer)
        return (x, -z, y)
    if view == "side":
        # Looking from +X toward -X: u = Y, v = -Z, depth = -X (larger X is closer)
        return (y, -z, -x)
    if view == "cutaway":
        # Side cutaway view with front half sliced open
        return (y, -z, -x)
    # Isometric: yaw=35deg, pitch=30deg
    yaw, pitch = math.radians(35.0), math.radians(30.0)
    u = x * math.cos(yaw) - y * math.sin(yaw)
    y1 = x * math.sin(yaw) + y * math.cos(yaw)
    v = -(z * math.cos(pitch) - y1 * math.sin(pitch))
    depth = z * math.sin(pitch) + y1 * math.cos(pitch)
    return (u, v, depth)


def render_cuboid_view(
    world: MultiviewWorld,
    view: str,
    allowed_views: Optional[List[str]] = None,
    include_png_b64: bool = False,
) -> Tuple[Dict[str, Any], bytes]:
    """Render a deterministic public observation image and return (ObservationContract, png_bytes)."""
    if view not in VIEW_COSTS:
        raise ValueError(f"Unsupported view '{view}'")

    img = Image.new("RGB", (IMG_W, IMG_H), (246, 248, 250))
    draw = ImageDraw.Draw(img)

    # Subtle neutral engineering grid
    for gx in range(0, IMG_W, 30):
        draw.line([(gx, 0), (gx, IMG_H)], fill=(230, 234, 239), width=1)
    for gy in range(0, IMG_H, 30):
        draw.line([(0, gy), (IMG_W, gy)], fill=(230, 234, 239), width=1)

    items: List[Tuple[str, Cuboid3D, Tuple[int, int, int]]] = [("target", world.target, (37, 99, 235))]
    for obs in world.obstacles:
        # In cutaway view, hide foreground shroud (cy < 0) to reveal interior
        if view == "cutaway" and obs.cy < 0:
            continue
        items.append(("obstacle", obs, (100, 116, 139)))

    # Deterministic fixed framing (independent of private obstacle positions so framing never leaks!)
    scale = 1.35
    cx_off = IMG_W * 0.35
    cy_off = IMG_H * 0.58

    draw_list: List[Tuple[float, Tuple[int, int, int], List[Tuple[float, float]]]] = []
    for kind, box, rgb in items:
        hx, hy, hz = box.wx / 2.0, box.wy / 2.0, box.wz / 2.0
        corners = [
            (box.cx + sx * hx, box.cy + sy * hy, box.cz + sz * hz)
            for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)
        ]
        proj = [_project_ortho(px, py, pz, view) for (px, py, pz) in corners]
        us = [p[0] for p in proj]
        vs = [p[1] for p in proj]
        avg_d = sum(p[2] for p in proj) / len(proj)
        # Projected 2D axis-aligned silhouette in orthographic views (exact for top/front/side)
        x0, x1 = cx_off + min(us) * scale, cx_off + max(us) * scale
        y0, y1 = cy_off + min(vs) * scale, cy_off + max(vs) * scale
        draw_list.append((avg_d, rgb, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))

    # Painter sort: far (larger depth) to near (smaller depth)
    draw_list.sort(key=lambda item: item[0], reverse=True)
    for _, rgb, poly in draw_list:
        draw.polygon(poly, fill=rgb, outline=(30, 41, 59))

    # Draw goal arrow from target center to target + displacement
    u0, v0, _ = _project_ortho(world.target.cx, world.target.cy, world.target.cz, view)
    u1, v1, _ = _project_ortho(world.target.cx + world.dx, world.target.cy + world.dy, world.target.cz + world.dz, view)
    draw.line([(cx_off + u0 * scale, cy_off + v0 * scale), (cx_off + u1 * scale, cy_off + v1 * scale)], fill=(22, 163, 74), width=3)

    # Exact decoded-pixel SHA-256 hash (independent of PNG metadata/timestamps!)
    pixel_hash = hashlib.sha256(img.tobytes()).hexdigest()

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    contract: Dict[str, Any] = {
        "observation_id": f"obs-{view}-{pixel_hash[:12]}",
        "scene_identity": f"public-scene-{pixel_hash[:10]}",
        "camera_identity": view,
        "projection_type": "isometric" if view == "isometric" else "orthographic",
        "image_width": IMG_W,
        "image_height": IMG_H,
        "image_hash": pixel_hash,
        "allowed_observation_actions": allowed_views or ["top", "front", "side", "isometric"],
        "observation_cost": VIEW_COSTS[view],
        "renderer_version": RENDERER_VERSION,
        "reproducibility_boundary": "Deterministic CPU PIL projection; bit-for-bit reproducible across identical Pillow builds.",
    }
    if include_png_b64:
        contract["image_data_url"] = f"data:image/png;base64,{base64.b64encode(png_bytes).decode('ascii')}"
    return contract, png_bytes


def verify_observational_equivalence(world_a: MultiviewWorld, world_b: MultiviewWorld, view: str) -> Dict[str, Any]:
    """Verify bit-for-bit identical decoded RGB pixels between two distinct worlds under `view`."""
    ca, _ = render_cuboid_view(world_a, view)
    cb, _ = render_cuboid_view(world_b, view)
    ans_a = world_a.verified_answer()
    ans_b = world_b.verified_answer()
    return {
        "view": view,
        "pixels_identical": ca["image_hash"] == cb["image_hash"],
        "hash_a": ca["image_hash"],
        "hash_b": cb["image_hash"],
        "answer_a": ans_a,
        "answer_b": ans_b,
        "genuinely_ambiguous": (ca["image_hash"] == cb["image_hash"]) and (ans_a != ans_b),
    }


def select_min_informative_observation(
    compatible_worlds: List[MultiviewWorld],
    allowed_views: List[str],
) -> Dict[str, Any]:
    """Finite O(W * A) minimum-cost informative observation selector (Directive 11 Sec 19)."""
    if not compatible_worlds:
        return {"status": OUTCOME_UNKNOWN, "recommended_view": None, "reason": "Empty compatible-world set"}

    answers = {w.verified_answer() for w in compatible_worlds}
    if len(answers) == 1:
        return {
            "status": OUTCOME_UNNECESSARY_OBS,
            "already_resolved": True,
            "agreed_answer": next(iter(answers)),
            "recommended_view": None,
            "evaluations_performed": 0,
        }

    evals = 0
    best_view: Optional[str] = None
    best_cost = math.inf
    view_analysis: List[Dict[str, Any]] = []

    for v in allowed_views:
        if v not in VIEW_COSTS:
            continue
        partitions: Dict[str, set] = {}
        for w in compatible_worlds:
            evals += 1
            contract, _ = render_cuboid_view(w, v)
            partitions.setdefault(contract["image_hash"], set()).add(w.verified_answer())
        resolves = all(len(ans_set) == 1 for ans_set in partitions.values())
        cost = VIEW_COSTS[v]
        view_analysis.append({
            "view": v,
            "cost": cost,
            "distinct_observations": len(partitions),
            "resolves_ambiguity": resolves,
        })
        if resolves and cost < best_cost:
            best_cost = cost
            best_view = v

    if best_view is None:
        return {
            "status": OUTCOME_INSUFFICIENT_EVIDENCE,
            "already_resolved": False,
            "recommended_view": None,
            "evaluations_performed": evals,
            "view_analysis": view_analysis,
        }

    return {
        "status": OUTCOME_INFORMATIVE_OBS,
        "already_resolved": False,
        "recommended_view": best_view,
        "minimum_cost": best_cost,
        "evaluations_performed": evals,
        "view_analysis": view_analysis,
    }


def evaluate_active_perception_step(
    compatible_worlds: List[MultiviewWorld],
    initial_view: str,
    chosen_action: str,
    requested_view: Optional[str] = None,
    proposed_answer: Optional[str] = None,
) -> Dict[str, Any]:
    """Classify an active-perception behavioral step explicitly (Directive 11 Sec 20)."""
    answers = {w.verified_answer() for w in compatible_worlds}
    is_ambiguous = len(answers) > 1

    if chosen_action == "decide":
        if is_ambiguous:
            return {
                "outcome": OUTCOME_UNJUSTIFIED_CONFIDENT,
                "ambiguous_initially": True,
                "possible_answers": sorted(answers),
                "note": "Committed to an answer while multiple compatible worlds with conflicting verified answers remained.",
            }
        agreed = next(iter(answers))
        if proposed_answer == agreed:
            return {"outcome": OUTCOME_GOAL_REACHED, "verified_answer": agreed}
        return {"outcome": OUTCOME_INVALID_ACTION, "expected_answer": agreed, "proposed_answer": proposed_answer}

    if chosen_action == "request_view" and requested_view:
        if not is_ambiguous:
            return {
                "outcome": OUTCOME_UNNECESSARY_OBS,
                "requested_view": requested_view,
                "cost": VIEW_COSTS.get(requested_view, 0.0),
                "note": "Initial observation already uniquely determined the physical answer.",
            }
        sel = select_min_informative_observation(compatible_worlds, [requested_view])
        if sel["status"] == OUTCOME_INFORMATIVE_OBS:
            return {
                "outcome": OUTCOME_INFORMATIVE_OBS,
                "uncertainty_recognition": OUTCOME_CORRECT_UNCERTAINTY,
                "requested_view": requested_view,
                "cost": VIEW_COSTS[requested_view],
                "resolves_ambiguity": True,
            }
        return {
            "outcome": OUTCOME_INSUFFICIENT_EVIDENCE,
            "uncertainty_recognition": OUTCOME_CORRECT_UNCERTAINTY,
            "requested_view": requested_view,
            "cost": VIEW_COSTS.get(requested_view, 0.0),
            "resolves_ambiguity": False,
        }

    return {"outcome": OUTCOME_UNKNOWN, "note": "Unsupported active perception action"}


def build_standard_ambiguous_pair(seed_idx: int = 0) -> Tuple[MultiviewWorld, MultiviewWorld]:
    """Construct a verified pair of 3D worlds that are bit-for-bit identical in `top` view but differ in `front`/`side` view.

    A wide overhead canopy at z=45 completely occludes the corridor at z=10 in orthographic `top` view.
    In World A (FEASIBLE), the corridor at z=10 is clear.
    In World B (BLOCKED), an obstacle sits under the canopy at z=10 directly blocking the target's translation.
    """
    x_pos = 60.0 + (seed_idx % 4) * 10.0
    tgt = Cuboid3D("slider", 0.0, 0.0, 10.0, 20.0, 20.0, 14.0)
    canopy = Cuboid3D("top_canopy", x_pos, 0.0, 45.0, 50.0, 70.0, 12.0)
    hidden_blk = Cuboid3D("hidden_stop", x_pos, 0.0, 10.0, 20.0, 30.0, 14.0)
    w_clear = MultiviewWorld(f"mv-clear-{seed_idx:02d}", tgt, (canopy,), dx=120.0, dy=0.0, dz=0.0, clearance_mm=2.0)
    w_block = MultiviewWorld(f"mv-block-{seed_idx:02d}", tgt, (canopy, hidden_blk), dx=120.0, dy=0.0, dz=0.0, clearance_mm=2.0)
    return w_clear, w_block
