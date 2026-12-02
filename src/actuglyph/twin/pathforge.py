"""PathForge — Certified 3D Spatial Path Planning in Restricted Axis-Aligned Domains (Directive 10 Sec 11-16).

Supported domain:
- Fixed-orientation axis-aligned movable cuboid (supports asymmetric reference-point extents)
- Static axis-aligned cuboid obstacles
- Bounded 3D workspace
- Finite 6-connected discrete candidate grid (lazy neighbor generation)
- Declared L-infinity axis-aligned clearance and contact policy
- Continuous segment verification by BOTH primary and independent exact-rational engines
- Bounded A* (admissible Manhattan heuristic) or Dijkstra fallback
- Deterministic bounded greedy path shortcutting (`SP-ADV03`) with honest optimality reclassification
"""

from __future__ import annotations

import hashlib
import heapq
import json
import math
import time
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple

from actuglyph.twin.certified_3d import (
    Cuboid3D,
    POLICY_PENETRATION_FORBIDDEN,
    POLICY_TOUCHING_FORBIDDEN,
    check_3d_cuboid_point_clear,
    solve_3d_cuboid_translation,
    validate_cuboid,
    verify_3d_cuboid_translation_cspace,
)

STATUS_OPTIMAL_IN_GRAPH = "OPTIMAL_IN_DECLARED_FINITE_GRAPH"
STATUS_VERIFIED_FEASIBLE = "VERIFIED_FEASIBLE_PATH"
STATUS_NO_PATH_GRAPH = "NO_PATH_IN_DECLARED_GRAPH"
STATUS_NO_PATH_VERIFIED_SUBGRAPH = "NO_PATH_IN_VERIFIED_SUBGRAPH"
STATUS_SEARCH_LIMIT = "SEARCH_LIMIT_REACHED"
STATUS_UNKNOWN = "UNKNOWN"

MAX_EXPANSIONS_HARD_CAP = 20000
MAX_TIME_BUDGET_S = 10.0
MAX_EDGE_CACHE_SIZE = 50000
MAX_PATH_WAYPOINTS = 500


@dataclass(frozen=True)
class MovingBodyExtents:
    """Asymmetric extents [min_offset, max_offset] relative to the moving body's reference point."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float
    z_min: float
    z_max: float

    @classmethod
    def centered(cls, wx: float, wy: float, wz: float) -> "MovingBodyExtents":
        if wx <= 0 or wy <= 0 or wz <= 0:
            raise ValueError("Moving body dimensions must be strictly positive")
        return cls(-wx / 2.0, wx / 2.0, -wy / 2.0, wy / 2.0, -wz / 2.0, wz / 2.0)

    def to_cuboid(self, comp_id: str, ref_pos: Tuple[float, float, float]) -> Cuboid3D:
        cx = ref_pos[0] + 0.5 * (self.x_min + self.x_max)
        cy = ref_pos[1] + 0.5 * (self.y_min + self.y_max)
        cz = ref_pos[2] + 0.5 * (self.z_min + self.z_max)
        return Cuboid3D(
            id=comp_id,
            cx=cx,
            cy=cy,
            cz=cz,
            wx=self.x_max - self.x_min,
            wy=self.y_max - self.y_min,
            wz=self.z_max - self.z_min,
        )


def expand_obstacle_cspace(
    obs: Cuboid3D,
    ext: MovingBodyExtents,
    clearance_mm: float,
) -> Tuple[Tuple[Fraction, Fraction, Fraction], Tuple[Fraction, Fraction, Fraction]]:
    """Exact Minkowski-difference forbidden box for reference point `r` so `r + body` avoids `obs` + clearance.

    For `r_k + [ext_k_min, ext_k_max]` to intersect `[obs_k_min - c, obs_k_max + c]`,
    `r_k` must lie in `[obs_k_min - ext_k_max - c, obs_k_max - ext_k_min + c]`.
    """
    validate_cuboid(obs)
    f = lambda v: Fraction(str(round(float(v), 6)))
    c = f(clearance_mm)
    lo = (
        f(obs.cx) - f(obs.wx) / 2 - f(ext.x_max) - c,
        f(obs.cy) - f(obs.wy) / 2 - f(ext.y_max) - c,
        f(obs.cz) - f(obs.wz) / 2 - f(ext.z_max) - c,
    )
    hi = (
        f(obs.cx) + f(obs.wx) / 2 - f(ext.x_min) + c,
        f(obs.cy) + f(obs.wy) / 2 - f(ext.y_min) + c,
        f(obs.cz) + f(obs.wz) / 2 - f(ext.z_min) + c,
    )
    return lo, hi


def _scene_geometry_hash(
    moving_id: str,
    ext: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    clearance_mm: float,
    contact_policy: str,
) -> str:
    payload = {
        "moving_id": moving_id,
        "ext": [ext.x_min, ext.x_max, ext.y_min, ext.y_max, ext.z_min, ext.z_max],
        "obstacles": [
            [o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz]
            for o in sorted(obstacles, key=lambda x: x.id)
        ],
        "bounds": [list(b) for b in bounds],
        "clearance_mm": clearance_mm,
        "contact_policy": contact_policy,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _manhattan_3d(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def _euclidean_3d(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _in_bounds(
    pos: Tuple[float, float, float],
    bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
) -> bool:
    return (
        bounds[0][0] <= pos[0] <= bounds[0][1]
        and bounds[1][0] <= pos[1] <= bounds[1][1]
        and bounds[2][0] <= pos[2] <= bounds[2][1]
    )


def plan_certified_3d_path(
    moving_id: str,
    moving_extents: MovingBodyExtents,
    start: Tuple[float, float, float],
    goal: Tuple[float, float, float],
    obstacles: List[Cuboid3D],
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    step_mm: float = 20.0,
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
    algorithm: str = "astar",
    max_expansions: int = 4000,
    time_budget_s: float = 2.0,
    simplify: bool = False,
) -> Dict[str, Any]:
    """Discover and independently verify a collision-free multi-segment 3D translation path."""
    t0 = time.perf_counter()
    if step_mm <= 0 or not math.isfinite(step_mm):
        raise ValueError("step_mm must be finite and strictly positive")
    if clearance_mm < 0 or not math.isfinite(clearance_mm):
        raise ValueError("clearance_mm must be finite and non-negative")
    if contact_policy not in (POLICY_PENETRATION_FORBIDDEN, POLICY_TOUCHING_FORBIDDEN):
        raise ValueError(f"Unsupported contact_policy: {contact_policy}")
    if algorithm not in ("astar", "dijkstra"):
        raise ValueError("algorithm must be 'astar' or 'dijkstra'")

    max_expansions = max(1, min(int(max_expansions), MAX_EXPANSIONS_HARD_CAP))
    time_budget_s = max(0.05, min(float(time_budget_s), MAX_TIME_BUDGET_S))
    for o in obstacles:
        validate_cuboid(o)

    scene_hash = _scene_geometry_hash(
        moving_id, moving_extents, obstacles, workspace_bounds, clearance_mm, contact_policy
    )

    graph_def = {
        "connectivity": "6_connected_axis_aligned",
        "step_mm": step_mm,
        "workspace_bounds_mm": [list(b) for b in workspace_bounds],
        "algorithm": algorithm,
        "heuristic": "manhattan_L1_admissible" if algorithm == "astar" else "zero_dijkstra",
        "cost_metric": "L1_segment_length_mm",
        "clearance_metric": "L_infinity_axis_aligned",
        "clearance_mm": clearance_mm,
        "contact_policy": contact_policy,
    }

    # Validate start and goal bounds and static clearance
    if not _in_bounds(start, workspace_bounds):
        return _empty_certificate(scene_hash, moving_id, start, goal, graph_def, STATUS_NO_PATH_GRAPH, "START_OUT_OF_BOUNDS", 0, t0)
    if not _in_bounds(goal, workspace_bounds):
        return _empty_certificate(scene_hash, moving_id, start, goal, graph_def, STATUS_NO_PATH_GRAPH, "GOAL_OUT_OF_BOUNDS", 0, t0)

    start_chk = check_3d_cuboid_point_clear(moving_extents.to_cuboid(moving_id, start), obstacles, clearance_mm, contact_policy)
    if not start_chk["clear"]:
        return _empty_certificate(scene_hash, moving_id, start, goal, graph_def, STATUS_NO_PATH_GRAPH, f"START_BLOCKED_BY_{start_chk['blocking_obstacle_id']}", 0, t0)
    goal_chk = check_3d_cuboid_point_clear(moving_extents.to_cuboid(moving_id, goal), obstacles, clearance_mm, contact_policy)
    if not goal_chk["clear"]:
        return _empty_certificate(scene_hash, moving_id, start, goal, graph_def, STATUS_NO_PATH_GRAPH, f"GOAL_BLOCKED_BY_{goal_chk['blocking_obstacle_id']}", 0, t0)

    # Precompute exact C-space obstacle boxes for fast broad-phase point rejection
    cspace_boxes = [expand_obstacle_cspace(o, moving_extents, clearance_mm) for o in obstacles]
    closed = contact_policy == POLICY_TOUCHING_FORBIDDEN

    def point_in_cspace_obstacle(pt: Tuple[float, float, float]) -> bool:
        fp = (Fraction(str(round(pt[0], 6))), Fraction(str(round(pt[1], 6))), Fraction(str(round(pt[2], 6))))
        for lo, hi in cspace_boxes:
            if closed:
                if lo[0] <= fp[0] <= hi[0] and lo[1] <= fp[1] <= hi[1] and lo[2] <= fp[2] <= hi[2]:
                    return True
            else:
                if lo[0] < fp[0] < hi[0] and lo[1] < fp[1] < hi[1] and lo[2] < fp[2] < hi[2]:
                    return True
        return False

    edge_cache: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
    saw_unknown_edge = False

    def verify_segment(u: Tuple[float, float, float], v: Tuple[float, float, float]) -> Dict[str, Any]:
        nonlocal saw_unknown_edge
        key = (scene_hash, moving_id, u, v, clearance_mm, contact_policy, "pathforge-v1")
        if key in edge_cache:
            return edge_cache[key]
        body_u = moving_extents.to_cuboid(moving_id, u)
        dx, dy, dz = v[0] - u[0], v[1] - u[1], v[2] - u[2]
        p = solve_3d_cuboid_translation(body_u, obstacles, dx, dy, dz, clearance_mm=clearance_mm, contact_policy=contact_policy)
        i = verify_3d_cuboid_translation_cspace(body_u, obstacles, dx, dy, dz, clearance_mm=clearance_mm, contact_policy=contact_policy)
        agreed = (p["decision"] == i["decision"])
        if not agreed or p["decision"] == "UNKNOWN":
            saw_unknown_edge = True
            res = {"decision": "UNKNOWN", "agreed": agreed, "primary": p, "independent": i}
        else:
            res = {"decision": p["decision"], "agreed": True, "primary": p, "independent": i}
        if len(edge_cache) < MAX_EDGE_CACHE_SIZE:
            edge_cache[key] = res
        return res

    # Fast check: if start == goal
    if _manhattan_3d(start, goal) < 1e-9:
        cert = {
            "scene_hash": scene_hash,
            "moving_component_id": moving_id,
            "moving_extents": [moving_extents.x_min, moving_extents.x_max, moving_extents.y_min, moving_extents.y_max, moving_extents.z_min, moving_extents.z_max],
            "supported_geometry_classification": "RESTRICTED_AXIS_ALIGNED_CUBOID_3D_TRANSLATION",
            "allowed_movement_model": "6_connected_axis_aligned_translation",
            "start": list(start),
            "goal": list(goal),
            "path_positions": [list(start)],
            "segment_certificates": [],
            "total_declared_cost_mm": 0.0,
            "search_graph_definition": graph_def,
            "expanded_nodes": 0,
            "explored_sample": [list(start)],
            "termination_reason": "START_EQUALS_GOAL",
            "optimality_classification": STATUS_OPTIMAL_IN_GRAPH,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
        return cert

    # Integer grid coordinates anchored at `start`
    def grid_to_pos(g: Tuple[int, int, int]) -> Tuple[float, float, float]:
        return (
            round(start[0] + g[0] * step_mm, 6),
            round(start[1] + g[1] * step_mm, 6),
            round(start[2] + g[2] * step_mm, 6),
        )

    # Check if goal lies exactly on the lattice; if not, allow final snap-to-goal step when within step_mm
    goal_grid: Optional[Tuple[int, int, int]] = None
    gx_r = (goal[0] - start[0]) / step_mm
    gy_r = (goal[1] - start[1]) / step_mm
    gz_r = (goal[2] - start[2]) / step_mm
    if abs(gx_r - round(gx_r)) < 1e-6 and abs(gy_r - round(gy_r)) < 1e-6 and abs(gz_r - round(gz_r)) < 1e-6:
        goal_grid = (int(round(gx_r)), int(round(gy_r)), int(round(gz_r)))

    # A* / Dijkstra over lazy 6-connected grid
    start_node = ("G", 0, 0, 0)
    goal_node = ("G", goal_grid[0], goal_grid[1], goal_grid[2]) if goal_grid is not None else ("GOAL", 0, 0, 0)

    def node_pos(node: Tuple[Any, ...]) -> Tuple[float, float, float]:
        if node[0] == "GOAL":
            return goal
        return grid_to_pos((node[1], node[2], node[3]))

    def heuristic(pos: Tuple[float, float, float]) -> float:
        return _manhattan_3d(pos, goal) if algorithm == "astar" else 0.0

    g_score: Dict[Tuple[Any, ...], float] = {start_node: 0.0}
    parent: Dict[Tuple[Any, ...], Tuple[Any, ...]] = {}
    pq: List[Tuple[float, float, int, Tuple[Any, ...]]] = []
    push_seq = 0
    heapq.heappush(pq, (heuristic(start), 0.0, push_seq, start_node))

    expanded = 0
    explored_sample: List[List[float]] = []
    found = False
    termination_reason = "OPEN_SET_EXHAUSTED"

    dirs = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))

    while pq:
        if expanded >= max_expansions:
            termination_reason = "MAX_EXPANSIONS_REACHED"
            break
        if (time.perf_counter() - t0) >= time_budget_s:
            termination_reason = "TIME_BUDGET_REACHED"
            break

        f_cur, g_cur, _, cur = heapq.heappop(pq)
        # Stale queue-entry rejection
        if g_cur > g_score.get(cur, math.inf) + 1e-9:
            continue

        cur_pos = node_pos(cur)
        expanded += 1
        if len(explored_sample) < 120:
            explored_sample.append(list(cur_pos))

        if cur == goal_node:
            found = True
            termination_reason = "GOAL_REACHED"
            break

        neighbors: List[Tuple[Tuple[Any, ...], Tuple[float, float, float], float]] = []
        if cur[0] == "G":
            _, ix, iy, iz = cur
            for dx_i, dy_i, dz_i in dirs:
                nb = ("G", ix + dx_i, iy + dy_i, iz + dz_i)
                nb_pos = grid_to_pos((ix + dx_i, iy + dy_i, iz + dz_i))
                if not _in_bounds(nb_pos, workspace_bounds):
                    continue
                if point_in_cspace_obstacle(nb_pos):
                    continue
                neighbors.append((nb, nb_pos, step_mm))

            # If goal is off-grid and within 1.05 * step_mm in L-infinity, try connecting directly to goal
            if goal_grid is None and max(abs(cur_pos[0] - goal[0]), abs(cur_pos[1] - goal[1]), abs(cur_pos[2] - goal[2])) <= step_mm * 1.05:
                neighbors.append((goal_node, goal, _euclidean_3d(cur_pos, goal)))

        for nb, nb_pos, edge_cost in neighbors:
            tentative_g = g_cur + edge_cost
            if tentative_g >= g_score.get(nb, math.inf) - 1e-9:
                continue
            seg_ver = verify_segment(cur_pos, nb_pos)
            if seg_ver["decision"] != "FEASIBLE":
                continue
            g_score[nb] = tentative_g
            parent[nb] = cur
            push_seq += 1
            heapq.heappush(pq, (tentative_g + heuristic(nb_pos), tentative_g, push_seq, nb))

    if not found:
        if termination_reason in ("MAX_EXPANSIONS_REACHED", "TIME_BUDGET_REACHED"):
            status = STATUS_SEARCH_LIMIT
        elif saw_unknown_edge:
            status = STATUS_NO_PATH_VERIFIED_SUBGRAPH
        else:
            status = STATUS_NO_PATH_GRAPH
        return _empty_certificate(
            scene_hash, moving_id, start, goal, graph_def, status, termination_reason, expanded, t0, explored_sample
        )

    # Reconstruct path
    chain: List[Tuple[float, float, float]] = []
    node_cur = goal_node
    while node_cur in parent:
        chain.append(node_pos(node_cur))
        node_cur = parent[node_cur]
    chain.append(start)
    chain.reverse()

    if len(chain) > MAX_PATH_WAYPOINTS:
        return _empty_certificate(scene_hash, moving_id, start, goal, graph_def, STATUS_SEARCH_LIMIT, "PATH_LENGTH_CAP_EXCEEDED", expanded, t0, explored_sample)

    seg_certs: List[Dict[str, Any]] = []
    total_cost = 0.0
    for idx in range(len(chain) - 1):
        u, v = chain[idx], chain[idx + 1]
        sv = verify_segment(u, v)
        seg_cost = _euclidean_3d(u, v)
        total_cost += seg_cost
        seg_certs.append({
            "segment_index": idx,
            "start": list(u),
            "end": list(v),
            "cost_mm": round(seg_cost, 6),
            "decision": sv["decision"],
            "independent_agreed": sv["agreed"],
        })

    opt_class = (
        STATUS_OPTIMAL_IN_GRAPH
        if (goal_grid is not None and not saw_unknown_edge)
        else STATUS_VERIFIED_FEASIBLE
    )

    cert: Dict[str, Any] = {
        "scene_hash": scene_hash,
        "moving_component_id": moving_id,
        "moving_extents": [moving_extents.x_min, moving_extents.x_max, moving_extents.y_min, moving_extents.y_max, moving_extents.z_min, moving_extents.z_max],
        "supported_geometry_classification": "RESTRICTED_AXIS_ALIGNED_CUBOID_3D_TRANSLATION",
        "allowed_movement_model": "6_connected_axis_aligned_translation",
        "start": list(start),
        "goal": list(goal),
        "path_positions": [list(p) for p in chain],
        "segment_certificates": seg_certs,
        "total_declared_cost_mm": round(total_cost, 6),
        "search_graph_definition": graph_def,
        "expanded_nodes": expanded,
        "explored_sample": explored_sample,
        "termination_reason": termination_reason,
        "optimality_classification": opt_class,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }

    if simplify and len(chain) > 2:
        cert = simplify_path_certificate(cert, moving_extents, obstacles, clearance_mm=clearance_mm, contact_policy=contact_policy)

    return cert


def simplify_path_certificate(
    cert: Dict[str, Any],
    moving_extents: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
    max_attempts: int = 80,
) -> Dict[str, Any]:
    """Bounded deterministic greedy shortcutting (SP-ADV03).

    Accepts a direct shortcut only after BOTH primary and independent continuous segment checks pass
    and cost strictly decreases. Drops `OPTIMAL_IN_DECLARED_FINITE_GRAPH` when off-grid shortcuts occur.
    """
    pts = [tuple(p) for p in cert.get("path_positions", [])]
    if len(pts) <= 2:
        return cert

    moving_id = cert["moving_component_id"]
    simplified = [pts[0]]
    i = 0
    attempts = 0
    shortcuts_applied = 0

    while i < len(pts) - 1:
        chosen_j = i + 1
        # Greedy farthest valid shortcut from i
        for j in range(len(pts) - 1, i + 1, -1):
            if attempts >= max_attempts:
                break
            attempts += 1
            u, v = pts[i], pts[j]
            direct_cost = _euclidean_3d(u, v)
            chain_cost = sum(_euclidean_3d(pts[k], pts[k + 1]) for k in range(i, j))
            if direct_cost >= chain_cost - 1e-6:
                continue
            body_u = moving_extents.to_cuboid(moving_id, u)
            dx, dy, dz = v[0] - u[0], v[1] - u[1], v[2] - u[2]
            p = solve_3d_cuboid_translation(body_u, obstacles, dx, dy, dz, clearance_mm=clearance_mm, contact_policy=contact_policy)
            ind = verify_3d_cuboid_translation_cspace(body_u, obstacles, dx, dy, dz, clearance_mm=clearance_mm, contact_policy=contact_policy)
            if p["decision"] == "FEASIBLE" and ind["decision"] == "FEASIBLE":
                chosen_j = j
                shortcuts_applied += 1
                break
        simplified.append(pts[chosen_j])
        i = chosen_j

    if shortcuts_applied == 0:
        out = dict(cert)
        out["simplification"] = {"applied": False, "shortcuts_applied": 0, "original_cost_mm": cert["total_declared_cost_mm"]}
        return out

    new_segs: List[Dict[str, Any]] = []
    new_cost = 0.0
    for idx in range(len(simplified) - 1):
        u, v = simplified[idx], simplified[idx + 1]
        c_seg = _euclidean_3d(u, v)
        new_cost += c_seg
        new_segs.append({
            "segment_index": idx,
            "start": list(u),
            "end": list(v),
            "cost_mm": round(c_seg, 6),
            "decision": "FEASIBLE",
            "independent_agreed": True,
        })

    out = dict(cert)
    out["path_positions"] = [list(p) for p in simplified]
    out["segment_certificates"] = new_segs
    out["total_declared_cost_mm"] = round(new_cost, 6)
    out["allowed_movement_model"] = "piecewise_linear_axis_aligned_cuboid_translation"
    # Honest reclassification: off-grid shortcuts are no longer grid-optimal certificates
    out["optimality_classification"] = STATUS_VERIFIED_FEASIBLE
    out["simplification"] = {
        "applied": True,
        "shortcuts_applied": shortcuts_applied,
        "original_waypoints": len(pts),
        "simplified_waypoints": len(simplified),
        "original_cost_mm": cert["total_declared_cost_mm"],
        "simplified_cost_mm": round(new_cost, 6),
    }
    return out


def verify_path_certificate(
    cert: Dict[str, Any],
    moving_extents: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
) -> Dict[str, Any]:
    """Independent auditor for a PathForge certificate: rejects corrupted hash, gaps, collisions, or bad cost."""
    errors: List[str] = []
    graph = cert.get("search_graph_definition", {})
    clearance = float(graph.get("clearance_mm", 2.0))
    policy = str(graph.get("contact_policy", POLICY_PENETRATION_FORBIDDEN))
    moving_id = str(cert.get("moving_component_id", ""))

    expected_hash = _scene_geometry_hash(moving_id, moving_extents, obstacles, workspace_bounds, clearance, policy)
    if cert.get("scene_hash") != expected_hash:
        errors.append("Scene geometry hash mismatch")

    positions = [tuple(p) for p in cert.get("path_positions", [])]
    if not positions:
        return {"verified": False, "errors": errors + ["Certificate contains no path_positions"]}

    start = tuple(cert.get("start", ()))
    goal = tuple(cert.get("goal", ()))
    if _euclidean_3d(positions[0], start) > 1e-6:
        errors.append("First waypoint does not match declared start")
    if _euclidean_3d(positions[-1], goal) > 1e-6:
        errors.append("Last waypoint does not match declared goal")

    computed_cost = 0.0
    for idx in range(len(positions) - 1):
        u, v = positions[idx], positions[idx + 1]
        if not _in_bounds(u, workspace_bounds) or not _in_bounds(v, workspace_bounds):
            errors.append(f"Segment {idx} exits workspace bounds")
        body_u = moving_extents.to_cuboid(moving_id, u)
        dx, dy, dz = v[0] - u[0], v[1] - u[1], v[2] - u[2]
        ind = verify_3d_cuboid_translation_cspace(body_u, obstacles, dx, dy, dz, clearance_mm=clearance, contact_policy=policy)
        if ind["decision"] != "FEASIBLE":
            errors.append(f"Segment {idx} failed independent continuous verification ({ind['decision']})")
        computed_cost += _euclidean_3d(u, v)

    declared_cost = float(cert.get("total_declared_cost_mm", -1.0))
    if abs(computed_cost - declared_cost) > 1e-3:
        errors.append(f"Declared cost {declared_cost} does not match recomputed cost {round(computed_cost, 6)}")

    return {
        "verified": len(errors) == 0,
        "errors": errors,
        "checked_segments": max(0, len(positions) - 1),
        "recomputed_cost_mm": round(computed_cost, 6),
    }


def _empty_certificate(
    scene_hash: str,
    moving_id: str,
    start: Tuple[float, float, float],
    goal: Tuple[float, float, float],
    graph_def: Dict[str, Any],
    status: str,
    reason: str,
    expanded: int,
    t0: float,
    explored_sample: Optional[List[List[float]]] = None,
) -> Dict[str, Any]:
    return {
        "scene_hash": scene_hash,
        "moving_component_id": moving_id,
        "supported_geometry_classification": "RESTRICTED_AXIS_ALIGNED_CUBOID_3D_TRANSLATION",
        "allowed_movement_model": "6_connected_axis_aligned_translation",
        "start": list(start),
        "goal": list(goal),
        "path_positions": [],
        "segment_certificates": [],
        "total_declared_cost_mm": None,
        "search_graph_definition": graph_def,
        "expanded_nodes": expanded,
        "explored_sample": explored_sample or [],
        "termination_reason": reason,
        "optimality_classification": status,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
