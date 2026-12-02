"""Restricted Certified 3D Translation (Directive 09 Section 29, ADV3D-01).

Strictly restricted to:
- Axis-aligned 3D cuboids (fixed orientation, zero rotation)
- Finite straight-line 3D translation p(t) = p0 + t * d, t in [0, 1]
- Static axis-aligned cuboid obstacles
- Explicit L-infinity (axis-aligned) clearance inflation `c_mm` (explicitly distinguished from Euclidean clearance)

Two mathematically distinct exact-rational engines:
1. Primary (`solve_3d_cuboid_translation`): continuous per-axis overlap intervals I_x ∩ I_y ∩ I_z ∩ [0, 1] in exact `Fraction`.
2. Independent (`verify_3d_cuboid_translation_cspace`): 3D configuration-space (Minkowski difference) Kay-Kajiya ray-slab intersection in exact `Fraction`.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Cuboid3D:
    id: str
    cx: float
    cy: float
    cz: float
    wx: float
    wy: float
    wz: float


def _f(v: float) -> Fraction:
    return Fraction(str(round(float(v), 6)))


def _axis_overlap_interval(p0: Fraction, d: Fraction, lo: Fraction, hi: Fraction) -> Optional[Tuple[Fraction, Fraction]]:
    """Return exact interval of t in [0, 1] where p0 + t*d lies strictly inside (lo, hi)."""
    if d == 0:
        return (Fraction(0), Fraction(1)) if (lo < p0 < hi) else None
    t1 = (lo - p0) / d
    t2 = (hi - p0) / d
    t_lo, t_hi = (t1, t2) if t1 <= t2 else (t2, t1)
    a = max(Fraction(0), t_lo)
    b = min(Fraction(1), t_hi)
    return (a, b) if a < b else None


def solve_3d_cuboid_translation(
    target: Cuboid3D,
    obstacles: List[Cuboid3D],
    dx: float,
    dy: float,
    dz: float,
    clearance_mm: float = 2.0,
) -> Dict[str, Any]:
    """Primary exact-rational 3-axis overlap-interval intersection solver (O(N) obstacles)."""
    c = _f(clearance_mm)
    p0 = (_f(target.cx), _f(target.cy), _f(target.cz))
    dv = (_f(dx), _f(dy), _f(dz))
    ht = (_f(target.wx) / 2, _f(target.wy) / 2, _f(target.wz) / 2)

    for obs in obstacles:
        ho = (_f(obs.wx) / 2, _f(obs.wy) / 2, _f(obs.wz) / 2)
        oc = (_f(obs.cx), _f(obs.cy), _f(obs.cz))
        iv_x = _axis_overlap_interval(p0[0], dv[0], oc[0] - ho[0] - ht[0] - c, oc[0] + ho[0] + ht[0] + c)
        if iv_x is None:
            continue
        iv_y = _axis_overlap_interval(p0[1], dv[1], oc[1] - ho[1] - ht[1] - c, oc[1] + ho[1] + ht[1] + c)
        if iv_y is None:
            continue
        iv_z = _axis_overlap_interval(p0[2], dv[2], oc[2] - ho[2] - ht[2] - c, oc[2] + ho[2] + ht[2] + c)
        if iv_z is None:
            continue
        t_enter = max(iv_x[0], iv_y[0], iv_z[0])
        t_exit = min(iv_x[1], iv_y[1], iv_z[1])
        if t_enter < t_exit:
            t_wit = (t_enter + t_exit) / 2
            return {
                "engine": "primary_3d_axis_intervals_exact",
                "decision": "BLOCKED",
                "clearance_metric": "L_infinity_axis_aligned",
                "obstacle_id": obs.id,
                "witness_t": float(t_wit),
                "collision_interval": [float(t_enter), float(t_exit)],
            }
    return {
        "engine": "primary_3d_axis_intervals_exact",
        "decision": "FEASIBLE",
        "clearance_metric": "L_infinity_axis_aligned",
        "checked_obstacles": [o.id for o in obstacles],
    }


def verify_3d_cuboid_translation_cspace(
    target: Cuboid3D,
    obstacles: List[Cuboid3D],
    dx: float,
    dy: float,
    dz: float,
    clearance_mm: float = 2.0,
) -> Dict[str, Any]:
    """Independent C-space Minkowski-difference slab-test verifier in exact `Fraction`."""
    c = _f(clearance_mm)
    origin = (_f(target.cx), _f(target.cy), _f(target.cz))
    seg = (_f(dx), _f(dy), _f(dz))
    ht = (_f(target.wx) / 2, _f(target.wy) / 2, _f(target.wz) / 2)

    for obs in obstacles:
        c_lo = (
            _f(obs.cx) - _f(obs.wx) / 2 - ht[0] - c,
            _f(obs.cy) - _f(obs.wy) / 2 - ht[1] - c,
            _f(obs.cz) - _f(obs.wz) / 2 - ht[2] - c,
        )
        c_hi = (
            _f(obs.cx) + _f(obs.wx) / 2 + ht[0] + c,
            _f(obs.cy) + _f(obs.wy) / 2 + ht[1] + c,
            _f(obs.cz) + _f(obs.wz) / 2 + ht[2] + c,
        )
        tmin, tmax = Fraction(0), Fraction(1)
        hit = True
        for k in range(3):
            if seg[k] == 0:
                if not (c_lo[k] < origin[k] < c_hi[k]):
                    hit = False
                    break
            else:
                ta = (c_lo[k] - origin[k]) / seg[k]
                tb = (c_hi[k] - origin[k]) / seg[k]
                if ta > tb:
                    ta, tb = tb, ta
                if ta > tmin:
                    tmin = ta
                if tb < tmax:
                    tmax = tb
                if tmin >= tmax:
                    hit = False
                    break
        if hit and tmin < tmax:
            return {
                "engine": "independent_3d_cspace_slab_exact",
                "decision": "BLOCKED",
                "clearance_metric": "L_infinity_axis_aligned",
                "obstacle_id": obs.id,
                "witness_t": float((tmin + tmax) / 2),
                "collision_interval": [float(tmin), float(tmax)],
            }
    return {
        "engine": "independent_3d_cspace_slab_exact",
        "decision": "FEASIBLE",
        "clearance_metric": "L_infinity_axis_aligned",
        "checked_obstacles": [o.id for o in obstacles],
    }
