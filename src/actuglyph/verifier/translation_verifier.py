"""Independent continuous translation verifier using exact rational arithmetic and SAT.

STRICT INDEPENDENCE: This module MUST NOT import `actuglyph.geometry` or `shapely`.
Clearance semantics: exact Euclidean surface-to-surface distance >= clearance_mm.
"""

from __future__ import annotations

import math
from fractions import Fraction
from typing import FrozenSet, List, Optional, Tuple

from actuglyph.domain import (
    ActionPrimitive,
    CircleShape,
    ClearInterval,
    Component,
    Constraints,
    ContactPolicy,
    PhysicalWitness,
    PolygonShape,
    Pose,
    RectShape,
    SolverDecision,
    ValidationResult,
    World,
)


def _z_overlap(a: Component, b: Component, eps: float = 1e-9) -> bool:
    return (a.layer_z_min_mm < b.layer_z_max_mm - eps) and (b.layer_z_min_mm < a.layer_z_max_mm - eps)


def _contact_permitted(a_id: str, b_id: str, constraints: Constraints) -> bool:
    if constraints.contact_policy == ContactPolicy.TOUCH_ALLOWED:
        return True
    if constraints.contact_policy == ContactPolicy.STRICT_EXCEPT_DECLARED:
        for rule in constraints.allowed_contacts:
            if rule.allowed_contact and {rule.component_a, rule.component_b} == {a_id, b_id}:
                return True
    return False


def _frac(x: float) -> Fraction:
    return Fraction(str(round(x, 6)))


def _is_axis_aligned_rect(comp: Component) -> bool:
    if not isinstance(comp.shape, RectShape):
        return False
    rem = abs(comp.pose.angle_deg) % 90.0
    return rem < 1e-6 or abs(rem - 90.0) < 1e-6


def _aabb_bounds_frac(comp: Component) -> Tuple[Fraction, Fraction, Fraction, Fraction]:
    assert isinstance(comp.shape, RectShape)
    rot_90 = int(round(comp.pose.angle_deg / 90.0)) % 2 != 0
    w = _frac(comp.shape.height_mm if rot_90 else comp.shape.width_mm)
    h = _frac(comp.shape.width_mm if rot_90 else comp.shape.height_mm)
    cx = _frac(comp.pose.x)
    cy = _frac(comp.pose.y)
    half = Fraction(1, 2)
    return (cx - w * half, cx + w * half, cy - h * half, cy + h * half)


def _exact_aabb_swept_margin(
    mover: Component,
    obs: Component,
    dx_mm: float,
    dy_mm: float,
    clearance_mm: float,
) -> Tuple[float, Optional[Tuple[float, float]]]:
    """Exact rational Euclidean minimum-distance check over t in [0, 1] for axis-aligned rects."""
    ax0, ax1, ay0, ay1 = _aabb_bounds_frac(mover)
    bx0, bx1, by0, by1 = _aabb_bounds_frac(obs)
    dx = _frac(dx_mm)
    dy = _frac(dy_mm)

    cand_ts: List[Fraction] = [Fraction(0), Fraction(1)]
    if dx != 0:
        for num in (bx0 - ax1, bx1 - ax0):
            t_val = num / dx
            if Fraction(0) <= t_val <= Fraction(1):
                cand_ts.append(t_val)
    if dy != 0:
        for num in (by0 - ay1, by1 - ay0):
            t_val = num / dy
            if Fraction(0) <= t_val <= Fraction(1):
                cand_ts.append(t_val)
    if dx != 0 and dy != 0:
        denom = dx * dx + dy * dy
        for gx0 in (bx0 - ax1, bx1 - ax0):
            for gy0 in (by0 - ay1, by1 - ay0):
                t_star = (gx0 * dx + gy0 * dy) / denom
                if Fraction(0) <= t_star <= Fraction(1):
                    cand_ts.append(t_star)

    min_dist = float("inf")
    best_t = Fraction(0)
    for t in cand_ts:
        mx0, mx1 = ax0 + t * dx, ax1 + t * dx
        my0, my1 = ay0 + t * dy, ay1 + t * dy
        gx = max(Fraction(0), bx0 - mx1, mx0 - bx1)
        gy = max(Fraction(0), by0 - my1, my0 - by1)
        if gx == 0 and gy == 0:
            ox = min(mx1, bx1) - max(mx0, bx0)
            oy = min(my1, by1) - max(my0, by0)
            dist = -float(min(ox, oy))
        else:
            dist = math.sqrt(float(gx * gx + gy * gy))
        if dist < min_dist:
            min_dist = dist
            best_t = t

    margin = min_dist - clearance_mm
    if margin < 0.0:
        return (margin, (round(float(best_t), 6), round(float(best_t), 6)))
    return (margin, None)


def _component_vertices(comp: Component) -> Optional[List[Tuple[float, float]]]:
    pose = comp.pose
    rad = math.radians(pose.angle_deg)
    c, s = math.cos(rad), math.sin(rad)

    def xform(lx: float, ly: float) -> Tuple[float, float]:
        return (pose.x + lx * c - ly * s, pose.y + lx * s + ly * c)

    if isinstance(comp.shape, RectShape):
        hw = comp.shape.width_mm / 2.0
        hh = comp.shape.height_mm / 2.0
        return [xform(-hw, -hh), xform(hw, -hh), xform(hw, hh), xform(-hw, hh)]

    if isinstance(comp.shape, PolygonShape):
        verts = [xform(p.x, p.y) for p in comp.shape.vertices_mm]
        n = len(verts)
        if n < 3:
            return None
        signs = []
        area2 = 0.0
        for i in range(n):
            x0, y0 = verts[i]
            x1, y1 = verts[(i + 1) % n]
            x2, y2 = verts[(i + 2) % n]
            area2 += x0 * y1 - x1 * y0
            cross = (x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1)
            if abs(cross) > 1e-9:
                signs.append(cross > 0)
        if abs(area2) <= 1e-9 or not signs or len(set(signs)) > 1:
            return None
        if area2 < 0:
            verts.reverse()
        return verts
    return None


def _sat_swept_convex_margin(
    verts_a: List[Tuple[float, float]],
    verts_b: List[Tuple[float, float]],
    dx: float,
    dy: float,
    clearance_mm: float,
) -> Tuple[float, Optional[Tuple[float, float]]]:
    axes: List[Tuple[float, float]] = []
    for verts in (verts_a, verts_b):
        n = len(verts)
        for i in range(n):
            x0, y0 = verts[i]
            x1, y1 = verts[(i + 1) % n]
            ex, ey = x1 - x0, y1 - y0
            length = math.hypot(ex, ey)
            if length > 1e-12:
                axes.append((-ey / length, ex / length))

    t_lo, t_hi = 0.0, 1.0
    max_sep = -float("inf")
    for nx, ny in axes:
        proj_a = [vx * nx + vy * ny for vx, vy in verts_a]
        proj_b = [vx * nx + vy * ny for vx, vy in verts_b]
        a_min, a_max = min(proj_a), max(proj_a)
        b_min, b_max = min(proj_b), max(proj_b)
        v = dx * nx + dy * ny
        sep = max(b_min - (a_max + v), a_min - b_max) if v >= 0 else max(b_min - a_max, (a_min + v) - b_max)
        if sep > max_sep:
            max_sep = sep
        if abs(v) < 1e-12:
            if a_max + clearance_mm <= b_min or a_min - clearance_mm >= b_max:
                t_lo, t_hi = 1.0, 0.0
        else:
            t1 = (b_min - clearance_mm - a_max) / v
            t2 = (b_max + clearance_mm - a_min) / v
            lo_i, hi_i = (t1, t2) if t1 <= t2 else (t2, t1)
            t_lo = max(t_lo, lo_i)
            t_hi = min(t_hi, hi_i)

    if t_lo <= t_hi:
        return (max_sep - clearance_mm, (round(t_lo, 6), round(t_hi, 6)))
    return (max_sep - clearance_mm, None)


def _aabb_vs_circle_swept_margin(
    mover: Component,
    obs: Component,
    dx: float,
    dy: float,
    clearance_mm: float,
) -> Tuple[float, Optional[Tuple[float, float]]]:
    assert isinstance(mover.shape, RectShape) and isinstance(obs.shape, CircleShape)
    rot_90 = int(round(mover.pose.angle_deg / 90.0)) % 2 != 0
    hw = (mover.shape.height_mm if rot_90 else mover.shape.width_mm) / 2.0
    hh = (mover.shape.width_mm if rot_90 else mover.shape.height_mm) / 2.0
    cx, cy, r = obs.pose.x, obs.pose.y, obs.shape.radius_mm

    ts = [0.0, 1.0]
    if abs(dx) > 1e-12:
        for tx in (cx - hw, cx, cx + hw):
            t = (tx - mover.pose.x) / dx
            if 0.0 <= t <= 1.0:
                ts.append(t)
    if abs(dy) > 1e-12:
        for ty in (cy - hh, cy, cy + hh):
            t = (ty - mover.pose.y) / dy
            if 0.0 <= t <= 1.0:
                ts.append(t)
    denom = dx * dx + dy * dy
    if denom > 1e-12:
        for sx in (-hw, hw):
            for sy in (-hh, hh):
                t = ((cx - (mover.pose.x + sx)) * dx + (cy - (mover.pose.y + sy)) * dy) / denom
                if 0.0 <= t <= 1.0:
                    ts.append(t)

    min_dist = float("inf")
    best_t = 0.0
    for t in ts:
        mx = mover.pose.x + t * dx
        my = mover.pose.y + t * dy
        gx = max(0.0, abs(cx - mx) - hw)
        gy = max(0.0, abs(cy - my) - hh)
        d = math.hypot(gx, gy) - r
        if d < min_dist:
            min_dist = d
            best_t = t

    margin = min_dist - clearance_mm
    if margin < 0.0:
        return (margin, (round(best_t, 6), round(best_t, 6)))
    return (margin, None)


def verify_translation(
    world: World,
    action: ActionPrimitive,
    removed_component_ids: FrozenSet[str] = frozenset(),
) -> ValidationResult:
    """Independently verify continuous translation using exact Euclidean clearance."""
    comp_map = world.component_map()
    if action.component_id is None or action.component_id not in comp_map:
        return ValidationResult(
            checker_name="independent_translation_verifier",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Unknown component_id '{action.component_id}'",
        )
    if action.component_id in removed_component_ids:
        return ValidationResult(
            checker_name="independent_translation_verifier",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Component '{action.component_id}' already removed",
        )

    mover = comp_map[action.component_id]
    mover_aabb = _is_axis_aligned_rect(mover)
    mover_verts = _component_vertices(mover)
    if mover_verts is None:
        return ValidationResult(
            checker_name="independent_translation_verifier",
            decision=SolverDecision.INVALID if isinstance(mover.shape, PolygonShape) else SolverDecision.UNSUPPORTED,
            passed=False,
            reason=f"Invalid or unsupported moving shape on '{mover.id}'",
        )

    clearance = world.constraints.clearance_mm
    tol = world.constraints.tolerance_mm
    checked_obstacles: List[str] = []
    min_margin: Optional[float] = None
    worst_obs: Optional[str] = None
    worst_interval: Optional[Tuple[float, float]] = None

    for comp in world.components:
        if comp.id == mover.id or comp.id in removed_component_ids:
            continue
        if not _z_overlap(mover, comp):
            continue
        if _contact_permitted(mover.id, comp.id, world.constraints):
            continue

        if mover_aabb and _is_axis_aligned_rect(comp):
            init_margin, _ = _exact_aabb_swept_margin(mover, comp, 0.0, 0.0, 0.0)
            if init_margin < -tol:
                return ValidationResult(
                    checker_name="independent_translation_verifier",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Initial overlap with '{comp.id}'",
                )
            margin, col_iv = _exact_aabb_swept_margin(mover, comp, action.dx_mm, action.dy_mm, clearance)
        elif mover_aabb and isinstance(comp.shape, CircleShape):
            init_margin, _ = _aabb_vs_circle_swept_margin(mover, comp, 0.0, 0.0, 0.0)
            if init_margin < -tol:
                return ValidationResult(
                    checker_name="independent_translation_verifier",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Initial overlap with circle '{comp.id}'",
                )
            margin, col_iv = _aabb_vs_circle_swept_margin(mover, comp, action.dx_mm, action.dy_mm, clearance)
        else:
            obs_verts = _component_vertices(comp)
            if obs_verts is None:
                return ValidationResult(
                    checker_name="independent_translation_verifier",
                    decision=SolverDecision.INVALID if isinstance(comp.shape, PolygonShape) else SolverDecision.UNSUPPORTED,
                    passed=False,
                    reason=f"Invalid or unsupported obstacle shape on '{comp.id}'",
                )
            init_margin, _ = _sat_swept_convex_margin(mover_verts, obs_verts, 0.0, 0.0, 0.0)
            if init_margin < -tol:
                return ValidationResult(
                    checker_name="independent_translation_verifier",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Initial overlap with polygon '{comp.id}'",
                )
            margin, col_iv = _sat_swept_convex_margin(mover_verts, obs_verts, action.dx_mm, action.dy_mm, clearance)

        checked_obstacles.append(comp.id)
        if min_margin is None or margin < min_margin:
            min_margin = margin
            worst_obs = comp.id
            worst_interval = col_iv

    if min_margin is not None and min_margin < -tol:
        t_col = worst_interval[0] if worst_interval else 0.0
        witness_pose = Pose(
            x=round(mover.pose.x + t_col * action.dx_mm, 6),
            y=round(mover.pose.y + t_col * action.dy_mm, 6),
            angle_deg=mover.pose.angle_deg,
        )
        witness = PhysicalWitness(
            witness_type="blocked_translation",
            action_id=action.id,
            decision=SolverDecision.BLOCKED,
            obstacle_id=worst_obs,
            collision_parameter=t_col,
            collision_interval=worst_interval,
            witness_pose=witness_pose,
            min_clearance_mm=round(min_margin + clearance, 6),
            signed_margin_mm=round(min_margin, 6),
            contact_rule_applied=world.constraints.contact_policy.value,
            checked_obstacles=tuple(checked_obstacles),
            notes=f"Independent verifier detected collision with '{worst_obs}' (margin {min_margin:.3f} mm)",
        )
        return ValidationResult(
            checker_name="independent_translation_verifier",
            decision=SolverDecision.BLOCKED,
            passed=True,
            witness=witness,
            reason=witness.notes,
        )

    if min_margin is not None and abs(min_margin) <= tol:
        witness = PhysicalWitness(
            witness_type="unknown",
            action_id=action.id,
            decision=SolverDecision.UNKNOWN,
            obstacle_id=worst_obs,
            signed_margin_mm=round(min_margin, 6),
            contact_rule_applied=world.constraints.contact_policy.value,
            checked_obstacles=tuple(checked_obstacles),
            notes=f"Independent verifier margin {min_margin:.4f} mm within tolerance +/-{tol} mm",
        )
        return ValidationResult(
            checker_name="independent_translation_verifier",
            decision=SolverDecision.UNKNOWN,
            passed=False,
            witness=witness,
            reason=witness.notes,
        )

    eff = min_margin if min_margin is not None else 999.0
    witness = PhysicalWitness(
        witness_type="clear_translation",
        action_id=action.id,
        decision=SolverDecision.FEASIBLE,
        min_clearance_mm=round(eff + clearance, 6),
        signed_margin_mm=round(eff, 6),
        contact_rule_applied=world.constraints.contact_policy.value,
        clear_intervals=(
            ClearInterval(
                start=0.0,
                end=1.0,
                min_distance_mm=round(eff + clearance, 6),
                certified_clearance_mm=round(eff, 6),
            ),
        ),
        checked_obstacles=tuple(checked_obstacles),
        notes=f"Independent exact/SAT translation check certified clear (margin +{eff:.3f} mm)",
    )
    return ValidationResult(
        checker_name="independent_translation_verifier",
        decision=SolverDecision.FEASIBLE,
        passed=True,
        witness=witness,
        reason=witness.notes,
    )
