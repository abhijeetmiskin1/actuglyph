"""Independent continuous rotation verifier using analytic radial projection.

STRICT INDEPENDENCE: This module MUST NOT import `actuglyph.geometry` or `shapely`.
"""

from __future__ import annotations

import math
from typing import FrozenSet, List, Optional, Tuple

from actuglyph.domain import (
    ActionPrimitive,
    CapsuleShape,
    CircleShape,
    ClearInterval,
    Component,
    Constraints,
    ContactPolicy,
    PhysicalWitness,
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


def _nearest_angle_in_sweep(phi_rad: float, start_rad: float, sweep_rad: float) -> Tuple[float, float]:
    if abs(sweep_rad) >= 2.0 * math.pi - 1e-12:
        return (phi_rad, 0.0)
    lo = start_rad if sweep_rad >= 0 else start_rad + sweep_rad
    span = abs(sweep_rad)
    delta = (phi_rad - lo) % (2.0 * math.pi)
    if delta <= span + 1e-12:
        return (lo + delta, 0.0)
    dist_to_lo = 2.0 * math.pi - delta
    dist_to_hi = delta - span
    return (lo, dist_to_lo) if dist_to_lo <= dist_to_hi else (lo + span, dist_to_hi)


def analytic_capsule_circle_min_distance(
    pivot_x: float,
    pivot_y: float,
    capsule_length: float,
    capsule_radius: float,
    start_angle_deg: float,
    sweep_angle_deg: float,
    circle_x: float,
    circle_y: float,
    circle_radius: float,
) -> Tuple[float, float]:
    """Exact analytic minimum distance between rotating radial capsule and circular obstacle."""
    vx = circle_x - pivot_x
    vy = circle_y - pivot_y
    d_pivot = math.hypot(vx, vy)
    if d_pivot < 1e-12:
        return (-(capsule_radius + circle_radius), start_angle_deg)

    phi = math.atan2(vy, vx)
    theta_star, delta_theta = _nearest_angle_in_sweep(phi, math.radians(start_angle_deg), math.radians(sweep_angle_deg))
    s_star = max(0.0, min(capsule_length, d_pivot * math.cos(delta_theta)))
    px = pivot_x + s_star * math.cos(theta_star)
    py = pivot_y + s_star * math.sin(theta_star)
    return (math.hypot(circle_x - px, circle_y - py) - (capsule_radius + circle_radius), math.degrees(theta_star))


def _segment_to_aabb_distance(ax: float, ay: float, bx: float, by: float, rx0: float, rx1: float, ry0: float, ry1: float) -> float:
    def pt_rect(px: float, py: float) -> float:
        return math.hypot(max(0.0, rx0 - px, px - rx1), max(0.0, ry0 - py, py - ry1))

    def pt_seg(px: float, py: float) -> float:
        vx, vy = bx - ax, by - ay
        denom = vx * vx + vy * vy
        if denom < 1e-12:
            return math.hypot(px - ax, py - ay)
        t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / denom))
        return math.hypot(px - (ax + t * vx), py - (ay + t * vy))

    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    intersects = True
    for p, q in ((-dx, ax - rx0), (dx, rx1 - ax), (-dy, ay - ry0), (dy, ry1 - ay)):
        if abs(p) < 1e-12:
            if q < 0:
                intersects = False
                break
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                intersects = False
                break
    if intersects:
        return 0.0

    d = min(pt_rect(ax, ay), pt_rect(bx, by))
    for cx in (rx0, rx1):
        for cy in (ry0, ry1):
            d = min(d, pt_seg(cx, cy))
    return d


def _analytic_capsule_rect_sweep(
    pivot_x: float,
    pivot_y: float,
    capsule_length: float,
    capsule_radius: float,
    start_angle_deg: float,
    sweep_angle_deg: float,
    rect_comp: Component,
    clearance_mm: float,
    tol_mm: float,
) -> Tuple[SolverDecision, float, float]:
    assert isinstance(rect_comp.shape, RectShape)
    rot_90 = int(round(rect_comp.pose.angle_deg / 90.0)) % 2 != 0
    hw = (rect_comp.shape.height_mm if rot_90 else rect_comp.shape.width_mm) / 2.0
    hh = (rect_comp.shape.width_mm if rot_90 else rect_comp.shape.height_mm) / 2.0
    rx0, rx1 = rect_comp.pose.x - hw, rect_comp.pose.x + hw
    ry0, ry1 = rect_comp.pose.y - hh, rect_comp.pose.y + hh

    # Check initial pose interpenetration
    s_rad = math.radians(start_angle_deg)
    init_d = _segment_to_aabb_distance(
        pivot_x, pivot_y, pivot_x + capsule_length * math.cos(s_rad), pivot_y + capsule_length * math.sin(s_rad), rx0, rx1, ry0, ry1
    ) - capsule_radius
    if init_d < -tol_mm:
        return (SolverDecision.INVALID, init_d - clearance_mm, start_angle_deg)

    eff_sweep = max(-360.0, min(360.0, sweep_angle_deg))
    lo = min(start_angle_deg, start_angle_deg + eff_sweep)
    hi = max(start_angle_deg, start_angle_deg + eff_sweep)
    r_max = capsule_length + capsule_radius
    stack = [(lo, hi)]
    min_margin = float("inf")
    best_angle = lo
    iters = 0
    had_unknown = False

    while stack:
        a, b = stack.pop()
        mid = 0.5 * (a + b)
        rad = math.radians(mid)
        bx = pivot_x + capsule_length * math.cos(rad)
        by = pivot_y + capsule_length * math.sin(rad)
        surf_dist = _segment_to_aabb_distance(pivot_x, pivot_y, bx, by, rx0, rx1, ry0, ry1) - capsule_radius
        margin = surf_dist - clearance_mm
        if margin < min_margin:
            min_margin = margin
            best_angle = mid
        if margin < -tol_mm:
            return (SolverDecision.BLOCKED, margin, mid)
        bound = r_max * math.radians(b - a) * 0.5
        if surf_dist > bound + clearance_mm + tol_mm:
            continue
        if (b - a) <= 0.05 or iters >= 4096:
            had_unknown = True
            continue
        iters += 1
        stack.append((mid, b))
        stack.append((a, mid))

    if had_unknown:
        return (SolverDecision.UNKNOWN, min_margin, best_angle)
    return (SolverDecision.FEASIBLE, min_margin, best_angle)


def verify_rotation(
    world: World,
    action: ActionPrimitive,
    removed_component_ids: FrozenSet[str] = frozenset(),
) -> ValidationResult:
    comp_map = world.component_map()
    if action.component_id is None or action.component_id not in comp_map:
        return ValidationResult(
            checker_name="independent_rotation_verifier",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Unknown component_id '{action.component_id}'",
        )

    mover = comp_map[action.component_id]
    if not isinstance(mover.shape, CapsuleShape):
        return ValidationResult(
            checker_name="independent_rotation_verifier",
            decision=SolverDecision.UNSUPPORTED,
            passed=False,
            reason=f"Independent rotation verifier supports CapsuleShape only, got '{mover.shape.kind}'",
        )

    pivot_x = action.pivot_x_mm if action.pivot_x_mm is not None else mover.pose.x
    pivot_y = action.pivot_y_mm if action.pivot_y_mm is not None else mover.pose.y
    if math.hypot(mover.pose.x - pivot_x, mover.pose.y - pivot_y) > 1e-6:
        return ValidationResult(
            checker_name="independent_rotation_verifier",
            decision=SolverDecision.UNSUPPORTED,
            passed=False,
            reason="Capsule pose must coincide with rotation pivot for analytic radial verification",
        )

    if abs(action.sweep_angle_deg) < 1e-9:
        return ValidationResult(
            checker_name="independent_rotation_verifier",
            decision=SolverDecision.INVALID,
            passed=False,
            reason="Zero angular sweep is invalid",
        )

    clearance = world.constraints.clearance_mm
    tol = world.constraints.tolerance_mm
    checked: List[str] = []
    min_margin: Optional[float] = None
    worst_obs: Optional[str] = None
    worst_angle: float = action.start_angle_deg

    for comp in world.components:
        if comp.id == mover.id or comp.id in removed_component_ids:
            continue
        if not _z_overlap(mover, comp):
            continue
        if _contact_permitted(mover.id, comp.id, world.constraints):
            continue

        if isinstance(comp.shape, CircleShape):
            # Initial pose interpenetration check (sweep=0 at start_angle_deg)
            init_surf, _ = analytic_capsule_circle_min_distance(
                pivot_x, pivot_y, mover.shape.length_mm, mover.shape.radius_mm,
                action.start_angle_deg, 0.0, comp.pose.x, comp.pose.y, comp.shape.radius_mm,
            )
            if init_surf < -tol:
                return ValidationResult(
                    checker_name="independent_rotation_verifier",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Invalid initial overlap between '{mover.id}' and '{comp.id}' at start_angle_deg",
                )
            surf_dist, crit_angle = analytic_capsule_circle_min_distance(
                pivot_x, pivot_y, mover.shape.length_mm, mover.shape.radius_mm,
                action.start_angle_deg, action.sweep_angle_deg, comp.pose.x, comp.pose.y, comp.shape.radius_mm,
            )
            margin = surf_dist - clearance
            checked.append(comp.id)
            if min_margin is None or margin < min_margin:
                min_margin = margin
                worst_obs = comp.id
                worst_angle = crit_angle
        elif isinstance(comp.shape, RectShape) and (
            abs(comp.pose.angle_deg) % 90.0 < 1e-6 or abs((abs(comp.pose.angle_deg) % 90.0) - 90.0) < 1e-6
        ):
            dec, margin, crit_angle = _analytic_capsule_rect_sweep(
                pivot_x, pivot_y, mover.shape.length_mm, mover.shape.radius_mm,
                action.start_angle_deg, action.sweep_angle_deg, comp, clearance, tol,
            )
            checked.append(comp.id)
            if dec == SolverDecision.INVALID:
                return ValidationResult(
                    checker_name="independent_rotation_verifier",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Invalid initial overlap with rect '{comp.id}' at start_angle_deg",
                )
            if dec == SolverDecision.UNKNOWN:
                return ValidationResult(
                    checker_name="independent_rotation_verifier",
                    decision=SolverDecision.UNKNOWN,
                    passed=False,
                    reason=f"Unresolved capsule-vs-rect rotation clearance against '{comp.id}'",
                )
            if min_margin is None or margin < min_margin:
                min_margin = margin
                worst_obs = comp.id
                worst_angle = crit_angle
        else:
            return ValidationResult(
                checker_name="independent_rotation_verifier",
                decision=SolverDecision.UNSUPPORTED,
                passed=False,
                reason=f"Unsupported obstacle primitive '{comp.shape.kind}' for independent rotation verifier",
            )

    if min_margin is not None and min_margin < -tol:
        witness = PhysicalWitness(
            witness_type="blocked_rotation",
            action_id=action.id,
            decision=SolverDecision.BLOCKED,
            obstacle_id=worst_obs,
            collision_parameter=round(worst_angle, 6),
            witness_pose=Pose(x=pivot_x, y=pivot_y, angle_deg=round(worst_angle % 360.0, 6)),
            min_clearance_mm=round(min_margin + clearance, 6),
            signed_margin_mm=round(min_margin, 6),
            contact_rule_applied=world.constraints.contact_policy.value,
            checked_obstacles=tuple(checked),
            notes=f"Independent analytic rotation check blocked by '{worst_obs}' at {worst_angle:.2f} deg",
        )
        return ValidationResult(
            checker_name="independent_rotation_verifier",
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
            collision_parameter=round(worst_angle, 6),
            signed_margin_mm=round(min_margin, 6),
            contact_rule_applied=world.constraints.contact_policy.value,
            checked_obstacles=tuple(checked),
            notes=f"Independent rotation margin {min_margin:.4f} mm within tolerance +/-{tol} mm",
        )
        return ValidationResult(
            checker_name="independent_rotation_verifier",
            decision=SolverDecision.UNKNOWN,
            passed=False,
            witness=witness,
            reason=witness.notes,
        )

    eff = min_margin if min_margin is not None else 999.0
    eff_sweep = max(-360.0, min(360.0, action.sweep_angle_deg))
    lo = min(action.start_angle_deg, action.start_angle_deg + eff_sweep)
    hi = max(action.start_angle_deg, action.start_angle_deg + eff_sweep)
    witness = PhysicalWitness(
        witness_type="clear_rotation",
        action_id=action.id,
        decision=SolverDecision.FEASIBLE,
        min_clearance_mm=round(eff + clearance, 6),
        signed_margin_mm=round(eff, 6),
        contact_rule_applied=world.constraints.contact_policy.value,
        clear_intervals=(
            ClearInterval(
                start=round(lo, 6),
                end=round(hi, 6),
                min_distance_mm=round(eff + clearance, 6),
                certified_clearance_mm=round(eff, 6),
            ),
        ),
        checked_obstacles=tuple(checked),
        notes=f"Independent analytic rotation sweep [{lo:.1f}, {hi:.1f}] deg certified clear (+{eff:.3f} mm)",
    )
    return ValidationResult(
        checker_name="independent_rotation_verifier",
        decision=SolverDecision.FEASIBLE,
        passed=True,
        witness=witness,
        reason=witness.notes,
    )
