"""MotionSpace 2.0 — Position + Discrete Orientation (SE(2)xZ) Planning & ProofMotion Certificates (Directive 23 Sec 15 & 17).

Extends certified 3D cuboid motion to explicit `(x, y, z, yaw_deg)` configurations where `yaw_deg in {0, 90}`
(rotating a rectangular cuboid by 90 degrees swaps its X/Y footprint, enabling orientation-dependent passage
through narrow openings). Every translation step AND every 90-degree rotation step is independently verified
using exact swept-cuboid / swept-bounding-box collision checks.

Scope discipline: `FINITE_GRAPH_NO_PATH` applies strictly to the declared finite `(grid, {0, 90})` action graph
and NEVER claims global continuous-space impossibility.
"""

from __future__ import annotations

import heapq
import math
from typing import Any, Dict, List, Optional, Tuple

from actuglyph.twin.certified_3d import (
    Cuboid3D,
    POLICY_PENETRATION_FORBIDDEN,
    check_3d_cuboid_point_clear,
    solve_3d_cuboid_translation,
    verify_3d_cuboid_translation_cspace,
)

Pose4D = Tuple[float, float, float, int]  # (x, y, z, yaw_deg in {0, 90})


def _extents_for_yaw(wx: float, wy: float, wz: float, yaw_deg: int) -> Tuple[float, float, float]:
    if yaw_deg % 180 == 0:
        return (wx, wy, wz)
    if yaw_deg % 180 == 90:
        return (wy, wx, wz)
    raise ValueError(f"Unsupported discrete yaw_deg={yaw_deg}; allowed values are 0 or 90")


def _in_bounds(pose: Pose4D, wx: float, wy: float, wz: float, bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]) -> bool:
    ewx, ewy, ewz = _extents_for_yaw(wx, wy, wz, pose[3])
    x, y, z, _ = pose
    (x0, x1), (y0, y1), (z0, z1) = bounds
    return (
        x - ewx / 2.0 >= x0 and x + ewx / 2.0 <= x1
        and y - ewy / 2.0 >= y0 and y + ewy / 2.0 <= y1
        and z - ewz / 2.0 >= z0 and z + ewz / 2.0 <= z1
    )


def _rotation_step_clear(
    x: float,
    y: float,
    z: float,
    wx: float,
    wy: float,
    wz: float,
    obstacles: List[Cuboid3D],
    clearance_mm: float,
    contact_policy: str,
) -> bool:
    """Conservative swept-envelope check for an in-place 90-deg yaw rotation (diameter = hypot(wx, wy))."""
    diag = math.hypot(wx, wy)
    swept = Cuboid3D("rot_envelope", x, y, z, diag, diag, wz)
    chk = check_3d_cuboid_point_clear(swept, obstacles, clearance_mm=clearance_mm, contact_policy=contact_policy)
    return bool(chk["clear"])


def _transition_verified(
    p_from: Pose4D,
    p_to: Pose4D,
    wx: float,
    wy: float,
    wz: float,
    obstacles: List[Cuboid3D],
    bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    clearance_mm: float,
    contact_policy: str,
) -> Tuple[bool, str]:
    if not (_in_bounds(p_from, wx, wy, wz, bounds) and _in_bounds(p_to, wx, wy, wz, bounds)):
        return (False, "OUT_OF_WORKSPACE_BOUNDS")
    if p_from[3] != p_to[3]:
        # Pure discrete 90-deg rotation in place
        if (p_from[0], p_from[1], p_from[2]) != (p_to[0], p_to[1], p_to[2]):
            return (False, "COMBINED_TRANSLATE_ROTATE_NOT_ALLOWED_IN_SINGLE_STEP")
        ok = _rotation_step_clear(p_from[0], p_from[1], p_from[2], wx, wy, wz, obstacles, clearance_mm, contact_policy)
        return (ok, "ROTATION_CLEAR" if ok else "ROTATION_SWEPT_COLLISION")
    # Pure axis-aligned translation at fixed discrete yaw
    ewx, ewy, ewz = _extents_for_yaw(wx, wy, wz, p_from[3])
    body = Cuboid3D("moving_body", p_from[0], p_from[1], p_from[2], ewx, ewy, ewz)
    dx, dy, dz = p_to[0] - p_from[0], p_to[1] - p_from[1], p_to[2] - p_from[2]
    pr = solve_3d_cuboid_translation(body, obstacles, dx, dy, dz, clearance_mm=clearance_mm, contact_policy=contact_policy)
    ir = verify_3d_cuboid_translation_cspace(body, obstacles, dx, dy, dz, clearance_mm=clearance_mm, contact_policy=contact_policy)
    ok = (pr["decision"] == "FEASIBLE" and ir["decision"] == "FEASIBLE")
    return (ok, "TRANSLATION_DUAL_VERIFIED" if ok else f"TRANSLATION_BLOCKED:{pr['decision']}")


def plan_motionspace_pose_path(
    *,
    wx: float,
    wy: float,
    wz: float,
    start: Pose4D,
    goal: Pose4D,
    obstacles: List[Cuboid3D],
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    step_mm: float = 20.0,
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
    max_expansions: int = 2500,
) -> Dict[str, Any]:
    """Plan a certified `(x, y, z, yaw_deg)` trajectory supporting rotation-before-extraction (Sec 15 & 17)."""
    if step_mm <= 0 or not math.isfinite(step_mm):
        raise ValueError("step_mm must be finite and > 0")
    if start[3] not in (0, 90) or goal[3] not in (0, 90):
        raise ValueError("Discrete yaw_deg must be 0 or 90")

    def _h(p: Pose4D) -> float:
        return abs(p[0] - goal[0]) + abs(p[1] - goal[1]) + abs(p[2] - goal[2]) + (step_mm if p[3] != goal[3] else 0.0)

    # Verify start & goal static clearance first
    for lbl, pose in (("start", start), ("goal", goal)):
        if not _in_bounds(pose, wx, wy, wz, workspace_bounds):
            return {
                "status": "ENDPOINT_OUT_OF_BOUNDS",
                "scope_note": "Declared finite (grid, {0, 90}) action graph.",
                "path_poses": [],
                "expanded_nodes": 0,
            }
        ewx, ewy, ewz = _extents_for_yaw(wx, wy, wz, pose[3])
        chk = check_3d_cuboid_point_clear(Cuboid3D(lbl, pose[0], pose[1], pose[2], ewx, ewy, ewz), obstacles, clearance_mm=clearance_mm, contact_policy=contact_policy)
        if not chk["clear"]:
            return {
                "status": f"{lbl.upper()}_POSE_BLOCKED",
                "scope_note": "Declared finite (grid, {0, 90}) action graph.",
                "path_poses": [],
                "expanded_nodes": 0,
            }

    pq: List[Tuple[float, float, Pose4D]] = [(_h(start), 0.0, start)]
    came_from: Dict[Pose4D, Optional[Pose4D]] = {start: None}
    g_score: Dict[Pose4D, float] = {start: 0.0}
    expanded = 0

    while pq and expanded < max_expansions:
        _, g, cur = heapq.heappop(pq)
        if cur == goal:
            path: List[Pose4D] = []
            node: Optional[Pose4D] = cur
            while node is not None:
                path.append(node)
                node = came_from[node]
            path.reverse()
            rot_steps = sum(1 for a, b in zip(path, path[1:]) if a[3] != b[3])
            return {
                "status": "VERIFIED_FEASIBLE_MOTION",
                "scope_note": "Certified on declared finite (grid, {0, 90}) action graph with conservative swept-rotation envelope.",
                "contact_policy": contact_policy,
                "clearance_mm": clearance_mm,
                "step_mm": step_mm,
                "moving_extents_mm": [wx, wy, wz],
                "path_poses": [list(p) for p in path],
                "rotation_steps": rot_steps,
                "total_cost_mm": round(g, 3),
                "expanded_nodes": expanded,
            }
        expanded += 1
        x, y, z, yaw = cur
        neighbors: List[Tuple[Pose4D, float]] = [
            ((x + step_mm, y, z, yaw), step_mm),
            ((x - step_mm, y, z, yaw), step_mm),
            ((x, y + step_mm, z, yaw), step_mm),
            ((x, y - step_mm, z, yaw), step_mm),
            ((x, y, z + step_mm, yaw), step_mm),
            ((x, y, z - step_mm, yaw), step_mm),
            ((x, y, z, 90 if yaw == 0 else 0), step_mm),
        ]
        for nxt, cost in neighbors:
            tentative = g + cost
            if tentative >= g_score.get(nxt, float("inf")):
                continue
            ok, _ = _transition_verified(cur, nxt, wx, wy, wz, obstacles, workspace_bounds, clearance_mm, contact_policy)
            if not ok:
                continue
            g_score[nxt] = tentative
            came_from[nxt] = cur
            heapq.heappush(pq, (tentative + _h(nxt), tentative, nxt))

    status = "COMPUTATIONALLY_UNRESOLVED_SEARCH_LIMIT" if expanded >= max_expansions else "FINITE_GRAPH_NO_PATH"
    return {
        "status": status,
        "scope_note": "Applies strictly to declared finite (grid, {0, 90}) action graph; does NOT claim global continuous impossibility.",
        "contact_policy": contact_policy,
        "clearance_mm": clearance_mm,
        "step_mm": step_mm,
        "moving_extents_mm": [wx, wy, wz],
        "path_poses": [],
        "rotation_steps": 0,
        "total_cost_mm": None,
        "expanded_nodes": expanded,
    }


def verify_motionspace_certificate(
    cert: Dict[str, Any],
    *,
    obstacles: List[Cuboid3D],
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
) -> Dict[str, Any]:
    """Standalone ProofMotion verifier rejecting altered trajectories, intermediate collisions, or invalid labels (Sec 17)."""
    errors: List[str] = []
    poses_raw = cert.get("path_poses") or []
    ext = cert.get("moving_extents_mm")
    if not ext or len(ext) != 3:
        return {"verified": False, "errors": ["Missing moving_extents_mm"]}
    wx, wy, wz = float(ext[0]), float(ext[1]), float(ext[2])
    clr = float(cert.get("clearance_mm", 2.0))
    policy = str(cert.get("contact_policy", POLICY_PENETRATION_FORBIDDEN))

    if cert.get("status") == "VERIFIED_FEASIBLE_MOTION" and len(poses_raw) < 2:
        errors.append("VERIFIED_FEASIBLE_MOTION requires at least 2 poses")
    checked = 0
    for a_raw, b_raw in zip(poses_raw, poses_raw[1:]):
        a: Pose4D = (float(a_raw[0]), float(a_raw[1]), float(a_raw[2]), int(a_raw[3]))
        b: Pose4D = (float(b_raw[0]), float(b_raw[1]), float(b_raw[2]), int(b_raw[3]))
        ok, reason = _transition_verified(a, b, wx, wy, wz, obstacles, workspace_bounds, clr, policy)
        checked += 1
        if not ok:
            errors.append(f"Transition {a} -> {b} failed independent verification: {reason}")
    return {"verified": len(errors) == 0, "checked_transitions": checked, "errors": errors}
