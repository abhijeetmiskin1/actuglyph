"""Restricted Certified 3D Translation (Directive 09 ADV3D-01 + Directive 10 Sections 9-10).

Strictly restricted to:
- Axis-aligned 3D cuboids (fixed orientation, zero rotation; unsupported rotation -> UNKNOWN)
- Finite straight-line 3D translation p(t) = p0 + t * d, t in [0, 1]
- Static axis-aligned cuboid obstacles
- Explicit L-infinity (axis-aligned) clearance inflation `c_mm` (explicitly distinguished from Euclidean clearance)
- Explicit contact policies:
  * `penetration_forbidden_touching_allowed` (open overlap: touching boundary permitted; infimum of penetration is a touching configuration)
  * `touching_forbidden` (closed overlap: touching forbidden; earliest contact is attained)

Two mathematically distinct exact-rational engines:
1. Primary (`solve_3d_cuboid_translation`): continuous per-axis overlap intervals I_x ∩ I_y ∩ I_z ∩ [0, 1] in exact `Fraction`.
2. Independent (`verify_3d_cuboid_translation_cspace`): 3D configuration-space (Minkowski difference) Kay-Kajiya ray-slab intersection in exact `Fraction`.

Both engines scan ALL obstacles to find the earliest blocking event (minimum `t_enter`, tie-broken deterministically by `obstacle_id`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple


EVENT_INITIAL_STATE = "INITIAL_STATE"
EVENT_CLEAR_PREFIX_VERIFIED = "CLEAR_PREFIX_VERIFIED"
EVENT_FIRST_CONTACT_CERTIFIED = "FIRST_CONTACT_CERTIFIED"
EVENT_COLLISION_WITNESS = "COLLISION_WITNESS"
EVENT_COLLISION_INTERVAL = "COLLISION_INTERVAL"
EVENT_MOTION_COMPLETE = "MOTION_COMPLETE"
EVENT_UNKNOWN = "UNKNOWN"

POLICY_PENETRATION_FORBIDDEN = "penetration_forbidden_touching_allowed"
POLICY_TOUCHING_FORBIDDEN = "touching_forbidden"


@dataclass(frozen=True)
class Cuboid3D:
    id: str
    cx: float
    cy: float
    cz: float
    wx: float
    wy: float
    wz: float


def _ensure_finite(name: str, v: float) -> float:
    fv = float(v)
    if not math.isfinite(fv):
        raise ValueError(f"{name} must be finite, got {v!r}")
    return fv


def validate_cuboid(c: Cuboid3D) -> None:
    for field_name in ("cx", "cy", "cz", "wx", "wy", "wz"):
        _ensure_finite(f"{c.id}.{field_name}", getattr(c, field_name))
    if c.wx <= 0 or c.wy <= 0 or c.wz <= 0:
        raise ValueError(f"Cuboid '{c.id}' dimensions must be strictly positive (wx={c.wx}, wy={c.wy}, wz={c.wz})")


def _f(v: float) -> Fraction:
    fv = _ensure_finite("value", v)
    return Fraction(str(round(fv, 6)))


def _axis_overlap_interval(
    p0: Fraction,
    d: Fraction,
    lo: Fraction,
    hi: Fraction,
    closed: bool,
) -> Optional[Tuple[Fraction, Fraction]]:
    """Return exact interval of t in [0, 1] where p0 + t*d lies in (lo, hi) [open] or [lo, hi] [closed]."""
    if d == 0:
        ok = (lo <= p0 <= hi) if closed else (lo < p0 < hi)
        return (Fraction(0), Fraction(1)) if ok else None
    t1 = (lo - p0) / d
    t2 = (hi - p0) / d
    t_lo, t_hi = (t1, t2) if t1 <= t2 else (t2, t1)
    a = max(Fraction(0), t_lo)
    b = min(Fraction(1), t_hi)
    if closed:
        return (a, b) if a <= b else None
    return (a, b) if a < b else None


def check_3d_cuboid_point_clear(
    target: Cuboid3D,
    obstacles: List[Cuboid3D],
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
) -> Dict[str, Any]:
    """Exact static configuration check for a fixed-orientation axis-aligned cuboid."""
    validate_cuboid(target)
    c = _f(clearance_mm)
    if c < 0:
        raise ValueError("clearance_mm must be non-negative")
    closed = contact_policy == POLICY_TOUCHING_FORBIDDEN
    p = (_f(target.cx), _f(target.cy), _f(target.cz))
    ht = (_f(target.wx) / 2, _f(target.wy) / 2, _f(target.wz) / 2)

    min_margin: Optional[Fraction] = None
    blocking_id: Optional[str] = None
    for obs in obstacles:
        validate_cuboid(obs)
        ho = (_f(obs.wx) / 2, _f(obs.wy) / 2, _f(obs.wz) / 2)
        oc = (_f(obs.cx), _f(obs.cy), _f(obs.cz))
        gaps = [
            abs(p[k] - oc[k]) - (ht[k] + ho[k] + c)
            for k in range(3)
        ]
        # L-infinity separation: positive if separated on at least one axis
        sep = max(gaps)
        if min_margin is None or sep < min_margin:
            min_margin = sep
        blocked = (sep <= 0) if closed else (sep < 0)
        if blocked and blocking_id is None:
            blocking_id = obs.id

    return {
        "clear": blocking_id is None,
        "blocking_obstacle_id": blocking_id,
        "l_infinity_signed_margin_mm": float(min_margin) if min_margin is not None else None,
        "clearance_metric": "L_infinity_axis_aligned",
        "contact_policy": contact_policy,
    }


def _build_blocked_result(
    engine: str,
    obs_id: str,
    t_enter: Fraction,
    t_exit: Fraction,
    contact_policy: str,
    dx: float,
    dy: float,
    dz: float,
) -> Dict[str, Any]:
    closed = contact_policy == POLICY_TOUCHING_FORBIDDEN
    is_zero_disp = (dx == 0.0 and dy == 0.0 and dz == 0.0)
    t_wit = t_enter if (closed or is_zero_disp) else (t_enter + t_exit) / 2

    events: List[Dict[str, Any]] = [{"event_type": EVENT_INITIAL_STATE, "t": 0.0}]
    if t_enter > 0:
        events.append({
            "event_type": EVENT_CLEAR_PREFIX_VERIFIED,
            "t_start": 0.0,
            "t_end": float(t_enter),
            "interval_closed_end": not closed,
        })
    if closed:
        primary_event = EVENT_FIRST_CONTACT_CERTIFIED
        events.append({
            "event_type": EVENT_FIRST_CONTACT_CERTIFIED,
            "t": float(t_enter),
            "obstacle_id": obs_id,
            "attained": True,
        })
    else:
        primary_event = EVENT_COLLISION_INTERVAL
        events.append({
            "event_type": EVENT_COLLISION_INTERVAL,
            "t_infimum": float(t_enter),
            "t_supremum": float(t_exit),
            "infimum_is_touching_boundary": t_enter > 0,
            "obstacle_id": obs_id,
        })
        events.append({
            "event_type": EVENT_COLLISION_WITNESS,
            "t": float(t_wit),
            "obstacle_id": obs_id,
        })

    return {
        "engine": engine,
        "decision": "BLOCKED",
        "event_type": primary_event,
        "contact_policy": contact_policy,
        "clearance_metric": "L_infinity_axis_aligned",
        "obstacle_id": obs_id,
        "first_contact_t": float(t_enter),
        "first_contact_attained": closed or (t_enter == 0),
        "infimum_is_touching_boundary": (not closed) and (t_enter > 0),
        "witness_t": float(t_wit),
        "collision_interval": [float(t_enter), float(t_exit)],
        "events": events,
    }


def solve_3d_cuboid_translation(
    target: Cuboid3D,
    obstacles: List[Cuboid3D],
    dx: float,
    dy: float,
    dz: float,
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
    rotation_deg: float = 0.0,
) -> Dict[str, Any]:
    """Primary exact-rational 3-axis overlap-interval intersection solver (O(N) obstacles)."""
    validate_cuboid(target)
    dx = _ensure_finite("dx", dx)
    dy = _ensure_finite("dy", dy)
    dz = _ensure_finite("dz", dz)
    rot = _ensure_finite("rotation_deg", rotation_deg)
    if abs(rot) > 1e-9:
        return {
            "engine": "primary_3d_axis_intervals_exact",
            "decision": "UNKNOWN",
            "event_type": EVENT_UNKNOWN,
            "reason": "Orientation changes are outside the restricted fixed-orientation cuboid domain.",
            "clearance_metric": "L_infinity_axis_aligned",
            "contact_policy": contact_policy,
        }
    if contact_policy not in (POLICY_PENETRATION_FORBIDDEN, POLICY_TOUCHING_FORBIDDEN):
        raise ValueError(f"Unsupported contact_policy: {contact_policy}")
    c = _f(clearance_mm)
    if c < 0:
        raise ValueError("clearance_mm must be non-negative")
    closed = contact_policy == POLICY_TOUCHING_FORBIDDEN

    p0 = (_f(target.cx), _f(target.cy), _f(target.cz))
    dv = (_f(dx), _f(dy), _f(dz))
    ht = (_f(target.wx) / 2, _f(target.wy) / 2, _f(target.wz) / 2)

    earliest: Optional[Tuple[Fraction, str, Fraction]] = None  # (t_enter, obs_id, t_exit)

    for obs in obstacles:
        validate_cuboid(obs)
        ho = (_f(obs.wx) / 2, _f(obs.wy) / 2, _f(obs.wz) / 2)
        oc = (_f(obs.cx), _f(obs.cy), _f(obs.cz))
        iv_x = _axis_overlap_interval(p0[0], dv[0], oc[0] - ho[0] - ht[0] - c, oc[0] + ho[0] + ht[0] + c, closed)
        if iv_x is None:
            continue
        iv_y = _axis_overlap_interval(p0[1], dv[1], oc[1] - ho[1] - ht[1] - c, oc[1] + ho[1] + ht[1] + c, closed)
        if iv_y is None:
            continue
        iv_z = _axis_overlap_interval(p0[2], dv[2], oc[2] - ho[2] - ht[2] - c, oc[2] + ho[2] + ht[2] + c, closed)
        if iv_z is None:
            continue
        t_enter = max(iv_x[0], iv_y[0], iv_z[0])
        t_exit = min(iv_x[1], iv_y[1], iv_z[1])
        hit = (t_enter <= t_exit) if closed else (t_enter < t_exit)
        if hit:
            cand = (t_enter, obs.id, t_exit)
            if earliest is None or (cand[0], cand[1]) < (earliest[0], earliest[1]):
                earliest = cand

    if earliest is not None:
        return _build_blocked_result(
            "primary_3d_axis_intervals_exact",
            earliest[1],
            earliest[0],
            earliest[2],
            contact_policy,
            dx,
            dy,
            dz,
        )

    return {
        "engine": "primary_3d_axis_intervals_exact",
        "decision": "FEASIBLE",
        "event_type": EVENT_MOTION_COMPLETE,
        "contact_policy": contact_policy,
        "clearance_metric": "L_infinity_axis_aligned",
        "checked_obstacles": [o.id for o in obstacles],
        "events": [
            {"event_type": EVENT_INITIAL_STATE, "t": 0.0},
            {"event_type": EVENT_CLEAR_PREFIX_VERIFIED, "t_start": 0.0, "t_end": 1.0, "interval_closed_end": True},
            {"event_type": EVENT_MOTION_COMPLETE, "t": 1.0},
        ],
    }


def verify_3d_cuboid_translation_cspace(
    target: Cuboid3D,
    obstacles: List[Cuboid3D],
    dx: float,
    dy: float,
    dz: float,
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
    rotation_deg: float = 0.0,
) -> Dict[str, Any]:
    """Independent C-space Minkowski-difference slab-test verifier in exact `Fraction`."""
    validate_cuboid(target)
    dx = _ensure_finite("dx", dx)
    dy = _ensure_finite("dy", dy)
    dz = _ensure_finite("dz", dz)
    rot = _ensure_finite("rotation_deg", rotation_deg)
    if abs(rot) > 1e-9:
        return {
            "engine": "independent_3d_cspace_slab_exact",
            "decision": "UNKNOWN",
            "event_type": EVENT_UNKNOWN,
            "reason": "Orientation changes are outside the restricted fixed-orientation cuboid domain.",
            "clearance_metric": "L_infinity_axis_aligned",
            "contact_policy": contact_policy,
        }
    if contact_policy not in (POLICY_PENETRATION_FORBIDDEN, POLICY_TOUCHING_FORBIDDEN):
        raise ValueError(f"Unsupported contact_policy: {contact_policy}")
    c = _f(clearance_mm)
    if c < 0:
        raise ValueError("clearance_mm must be non-negative")
    closed = contact_policy == POLICY_TOUCHING_FORBIDDEN

    origin = (_f(target.cx), _f(target.cy), _f(target.cz))
    seg = (_f(dx), _f(dy), _f(dz))
    ht = (_f(target.wx) / 2, _f(target.wy) / 2, _f(target.wz) / 2)

    earliest: Optional[Tuple[Fraction, str, Fraction]] = None

    for obs in obstacles:
        validate_cuboid(obs)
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
                inside = (c_lo[k] <= origin[k] <= c_hi[k]) if closed else (c_lo[k] < origin[k] < c_hi[k])
                if not inside:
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
                empty = (tmin > tmax) if closed else (tmin >= tmax)
                if empty:
                    hit = False
                    break
        valid_hit = hit and ((tmin <= tmax) if closed else (tmin < tmax))
        if valid_hit:
            cand = (tmin, obs.id, tmax)
            if earliest is None or (cand[0], cand[1]) < (earliest[0], earliest[1]):
                earliest = cand

    if earliest is not None:
        return _build_blocked_result(
            "independent_3d_cspace_slab_exact",
            earliest[1],
            earliest[0],
            earliest[2],
            contact_policy,
            dx,
            dy,
            dz,
        )

    return {
        "engine": "independent_3d_cspace_slab_exact",
        "decision": "FEASIBLE",
        "event_type": EVENT_MOTION_COMPLETE,
        "contact_policy": contact_policy,
        "clearance_metric": "L_infinity_axis_aligned",
        "checked_obstacles": [o.id for o in obstacles],
        "events": [
            {"event_type": EVENT_INITIAL_STATE, "t": 0.0},
            {"event_type": EVENT_CLEAR_PREFIX_VERIFIED, "t_start": 0.0, "t_end": 1.0, "interval_closed_end": True},
            {"event_type": EVENT_MOTION_COMPLETE, "t": 1.0},
        ],
    }
