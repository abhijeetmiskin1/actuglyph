"""Clearance Field — 2D Configuration-Space Feasibility Slices (Directive 10 Section 18).

Avoids expensive full-volume voxel meshes by combining:
1. Exact expanded C-space obstacle outlines on the requested slice plane (z, y, or x).
2. Bounded 2D grid sampling (hard-capped at 40x40 = 1600 samples) labeled with exact resolution & coverage.
3. On-demand single-point exact L-infinity clearance inspection.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Dict, List, Tuple

from actuglyph.twin.certified_3d import (
    Cuboid3D,
    POLICY_PENETRATION_FORBIDDEN,
    check_3d_cuboid_point_clear,
)
from actuglyph.twin.pathforge import MovingBodyExtents, expand_obstacle_cspace

MAX_SLICE_SAMPLES_PER_AXIS = 40


def compute_clearance_slice(
    moving_id: str,
    moving_extents: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    slice_axis: str = "z",
    slice_value_mm: float = 0.0,
    resolution: int = 16,
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
) -> Dict[str, Any]:
    """Compute exact C-space obstacle outlines and bounded grid samples on a 2D slice."""
    if slice_axis not in ("x", "y", "z"):
        raise ValueError("slice_axis must be 'x', 'y', or 'z'")
    res = max(4, min(int(resolution), MAX_SLICE_SAMPLES_PER_AXIS))

    axis_map = {"z": (0, 1, 2), "y": (0, 2, 1), "x": (1, 2, 0)}
    u_idx, v_idx, fixed_idx = axis_map[slice_axis]
    axis_names = ["x", "y", "z"]
    u_name, v_name = axis_names[u_idx], axis_names[v_idx]

    f_slice = Fraction(str(round(float(slice_value_mm), 6)))
    closed = contact_policy == "touching_forbidden"

    # 1. Exact expanded C-space obstacle outlines intersecting the slice plane
    forbidden_regions: List[Dict[str, Any]] = []
    for obs in obstacles:
        lo, hi = expand_obstacle_cspace(obs, moving_extents, clearance_mm)
        intersects = (lo[fixed_idx] <= f_slice <= hi[fixed_idx]) if closed else (lo[fixed_idx] < f_slice < hi[fixed_idx])
        if intersects:
            forbidden_regions.append({
                "obstacle_id": obs.id,
                f"{u_name}_min_mm": round(float(lo[u_idx]), 4),
                f"{u_name}_max_mm": round(float(hi[u_idx]), 4),
                f"{v_name}_min_mm": round(float(lo[v_idx]), 4),
                f"{v_name}_max_mm": round(float(hi[v_idx]), 4),
                "exact_cspace_outline": True,
            })

    # 2. Bounded 2D grid sampling
    u_lo, u_hi = workspace_bounds[u_idx]
    v_lo, v_hi = workspace_bounds[v_idx]
    u_step = (u_hi - u_lo) / max(1, res - 1)
    v_step = (v_hi - v_lo) / max(1, res - 1)

    samples: List[Dict[str, Any]] = []
    feasible_count = 0
    blocked_count = 0
    for i in range(res):
        u_val = round(u_lo + i * u_step, 4)
        for j in range(res):
            v_val = round(v_lo + j * v_step, 4)
            pt = [0.0, 0.0, 0.0]
            pt[u_idx] = u_val
            pt[v_idx] = v_val
            pt[fixed_idx] = float(slice_value_mm)
            chk = check_3d_cuboid_point_clear(
                moving_extents.to_cuboid(moving_id, (pt[0], pt[1], pt[2])),
                obstacles,
                clearance_mm=clearance_mm,
                contact_policy=contact_policy,
            )
            status = "FEASIBLE" if chk["clear"] else "BLOCKED"
            if chk["clear"]:
                feasible_count += 1
            else:
                blocked_count += 1
            samples.append({
                "pos_mm": pt,
                "status": status,
                "l_infinity_margin_mm": round(chk["l_infinity_signed_margin_mm"], 4) if chk["l_infinity_signed_margin_mm"] is not None else None,
                "blocking_obstacle_id": chk["blocking_obstacle_id"],
            })

    return {
        "slice_axis": slice_axis,
        "slice_value_mm": float(slice_value_mm),
        "u_axis": u_name,
        "v_axis": v_name,
        "resolution": res,
        "total_samples": len(samples),
        "feasible_samples": feasible_count,
        "blocked_samples": blocked_count,
        "clearance_metric": "L_infinity_axis_aligned",
        "clearance_mm": clearance_mm,
        "contact_policy": contact_policy,
        "sampling_note": "Grid samples are discrete point evaluations; forbidden_regions are exact C-space obstacle outlines. Do not interpolate sampled points into continuous guarantees.",
        "forbidden_regions": forbidden_regions,
        "samples": samples,
    }
