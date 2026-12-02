"""Primary continuous rotation solver using adaptive angular interval subdivision."""

from __future__ import annotations

import math
from typing import FrozenSet, List, Tuple

from actuglyph.domain import (
    ActionPrimitive,
    CapsuleShape,
    ClearInterval,
    PhysicalWitness,
    Pose,
    RectShape,
    SolverDecision,
    ValidationResult,
    World,
)
from actuglyph.geometry.shapes import (
    aabb_min_distance,
    bounding_radius_around_pivot,
    component_aabb,
    is_contact_allowed,
    shape_to_polygon,
    z_layers_overlap,
)


def _pose_at_angle(component, pivot_x: float, pivot_y: float, angle_deg: float) -> Pose:
    delta_rad = math.radians(angle_deg - component.pose.angle_deg)
    dx = component.pose.x - pivot_x
    dy = component.pose.y - pivot_y
    cos_a = math.cos(delta_rad)
    sin_a = math.sin(delta_rad)
    return Pose(x=pivot_x + dx * cos_a - dy * sin_a, y=pivot_y + dx * sin_a + dy * cos_a, angle_deg=angle_deg)


def _signed_distance(geom_a, geom_b) -> float:
    if geom_a.intersects(geom_b):
        inter = geom_a.intersection(geom_b)
        if inter.area > 1e-9:
            return -max(1e-6, (inter.area ** 0.5) * 0.5)
        return 0.0
    return float(geom_a.distance(geom_b))


def solve_rotation(
    world: World,
    action: ActionPrimitive,
    removed_component_ids: FrozenSet[str] = frozenset(),
    min_interval_deg: float = 0.05,
    max_subdivisions: int = 4096,
) -> ValidationResult:
    """Certify continuous rotation around a fixed pivot with conservative 2*r*sin(h/4) bounds."""
    comp_map = world.component_map()
    if action.component_id is None or action.component_id not in comp_map:
        return ValidationResult(
            checker_name="primary_rotation_solver",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Unknown component_id '{action.component_id}' in rotation action '{action.id}'",
        )

    mover = comp_map[action.component_id]
    if not isinstance(mover.shape, (CapsuleShape, RectShape)):
        return ValidationResult(
            checker_name="primary_rotation_solver",
            decision=SolverDecision.UNSUPPORTED,
            passed=False,
            reason=f"Rotation solver supports capsule/rect only, got '{mover.shape.kind}'",
        )

    if abs(action.sweep_angle_deg) < 1e-9:
        return ValidationResult(
            checker_name="primary_rotation_solver",
            decision=SolverDecision.INVALID,
            passed=False,
            reason="Zero angular sweep is invalid",
        )

    pivot_x = action.pivot_x_mm if action.pivot_x_mm is not None else mover.pose.x
    pivot_y = action.pivot_y_mm if action.pivot_y_mm is not None else mover.pose.y
    r_bound = bounding_radius_around_pivot(mover, pivot_x, pivot_y)
    rot_box = (pivot_x - r_bound, pivot_y - r_bound, pivot_x + r_bound, pivot_y + r_bound)

    clearance = world.constraints.clearance_mm
    tol = world.constraints.tolerance_mm

    # Check initial pose at start_angle_deg for invalid starting interpenetration
    start_pose = _pose_at_angle(mover, pivot_x, pivot_y, action.start_angle_deg)
    start_poly, err = shape_to_polygon(mover, pose_override=start_pose)
    if start_poly is None:
        return ValidationResult(checker_name="primary_rotation_solver", decision=SolverDecision.INVALID, passed=False, reason=err)

    checked_ids: List[str] = []
    active_obstacles: List[Tuple[str, object]] = []
    far_min_dist: float | None = None

    for comp in world.components:
        if comp.id == mover.id or comp.id in removed_component_ids:
            continue
        if not z_layers_overlap(mover, comp):
            continue
        if is_contact_allowed(mover.id, comp.id, world.constraints):
            continue
        obs_poly, err = shape_to_polygon(comp)
        if obs_poly is None:
            return ValidationResult(checker_name="primary_rotation_solver", decision=SolverDecision.INVALID, passed=False, reason=err)
        checked_ids.append(comp.id)

        # Initial interpenetration check
        if _signed_distance(start_poly, obs_poly) < -tol:
            return ValidationResult(
                checker_name="primary_rotation_solver",
                decision=SolverDecision.INVALID,
                passed=False,
                reason=f"Invalid initial overlap between '{mover.id}' and '{comp.id}' at start_angle_deg",
            )

        # Conservative broad-phase radial bounding-box pruning
        lb = aabb_min_distance(rot_box, component_aabb(comp))
        if lb > clearance + tol:
            if far_min_dist is None or lb < far_min_dist:
                far_min_dist = lb
            continue
        active_obstacles.append((comp.id, obs_poly))

    # Clamp sweep to at most one full 360 deg revolution for interval covering
    eff_sweep = max(-360.0, min(360.0, action.sweep_angle_deg))
    start_deg = action.start_angle_deg
    end_deg = start_deg + eff_sweep
    lo_deg, hi_deg = (start_deg, end_deg) if start_deg <= end_deg else (end_deg, start_deg)

    n_init = max(1, int(math.ceil((hi_deg - lo_deg) / 30.0)))
    step_init = (hi_deg - lo_deg) / n_init
    stack: List[Tuple[float, float]] = [
        (lo_deg + i * step_init, lo_deg + (i + 1) * step_init) for i in range(n_init - 1, -1, -1)
    ]

    clear_intervals: List[ClearInterval] = []
    min_overall_margin: float | None = (far_min_dist - clearance) if far_min_dist is not None else None
    subdivisions = 0
    unresolved_info = None

    while stack:
        a, b = stack.pop()
        width_deg = b - a
        mid_deg = 0.5 * (a + b)
        h_rad = math.radians(width_deg)
        disp_bound = 2.0 * r_bound * math.sin(min(h_rad, 2.0 * math.pi) / 4.0)

        mid_pose = _pose_at_angle(mover, pivot_x, pivot_y, mid_deg)
        mid_poly, err = shape_to_polygon(mover, pose_override=mid_pose)
        if mid_poly is None:
            return ValidationResult(checker_name="primary_rotation_solver", decision=SolverDecision.INVALID, passed=False, reason=err)

        min_dist_here = float("inf")
        worst_obs_id: str | None = None
        for obs_id, obs_poly in active_obstacles:
            d = _signed_distance(mid_poly, obs_poly)
            if d < min_dist_here:
                min_dist_here = d
                worst_obs_id = obs_id

        if not active_obstacles:
            min_dist_here = far_min_dist if far_min_dist is not None else 999.0

        margin_mid = min_dist_here - clearance
        if min_overall_margin is None or margin_mid < min_overall_margin:
            min_overall_margin = margin_mid

        if min_dist_here < clearance - tol:
            witness = PhysicalWitness(
                witness_type="blocked_rotation",
                action_id=action.id,
                decision=SolverDecision.BLOCKED,
                obstacle_id=worst_obs_id,
                collision_parameter=round(mid_deg, 6),
                witness_pose=Pose(x=round(mid_pose.x, 6), y=round(mid_pose.y, 6), angle_deg=round(mid_deg % 360.0, 6)),
                min_clearance_mm=round(min_dist_here, 6),
                signed_margin_mm=round(margin_mid, 6),
                contact_rule_applied=world.constraints.contact_policy.value,
                checked_obstacles=tuple(checked_ids),
                notes=f"Rotation blocked by '{worst_obs_id}' at angle {mid_deg:.2f} deg (margin {margin_mid:.3f} mm)",
            )
            return ValidationResult(
                checker_name="primary_rotation_solver",
                decision=SolverDecision.BLOCKED,
                passed=True,
                witness=witness,
                reason=witness.notes,
                details={"collision_angle_deg": round(mid_deg, 6), "obstacle_id": worst_obs_id},
            )

        if min_dist_here > disp_bound + clearance + tol:
            clear_intervals.append(
                ClearInterval(
                    start=round(a, 6),
                    end=round(b, 6),
                    min_distance_mm=round(min_dist_here, 6),
                    displacement_bound_mm=round(disp_bound, 6),
                    certified_clearance_mm=round(min_dist_here - disp_bound - clearance, 6),
                )
            )
            continue

        if width_deg <= min_interval_deg or subdivisions >= max_subdivisions:
            if unresolved_info is None:
                unresolved_info = (a, b, mid_deg, margin_mid, worst_obs_id)
            continue

        subdivisions += 1
        stack.append((mid_deg, b))
        stack.append((a, mid_deg))

    if unresolved_info is not None:
        ua, ub, umid, umargin, uobs = unresolved_info
        witness = PhysicalWitness(
            witness_type="unknown",
            action_id=action.id,
            decision=SolverDecision.UNKNOWN,
            obstacle_id=uobs,
            collision_parameter=round(umid, 6),
            signed_margin_mm=round(umargin, 6),
            contact_rule_applied=world.constraints.contact_policy.value,
            checked_obstacles=tuple(checked_ids),
            notes=f"Unresolved angular interval [{ua:.3f}, {ub:.3f}] deg near clearance boundary",
        )
        return ValidationResult(
            checker_name="primary_rotation_solver",
            decision=SolverDecision.UNKNOWN,
            passed=False,
            witness=witness,
            reason=witness.notes,
        )

    clear_intervals.sort(key=lambda iv: iv.start)
    effective_margin = min_overall_margin if min_overall_margin is not None else 999.0
    witness = PhysicalWitness(
        witness_type="clear_rotation",
        action_id=action.id,
        decision=SolverDecision.FEASIBLE,
        min_clearance_mm=round(effective_margin + clearance, 6),
        signed_margin_mm=round(effective_margin, 6),
        contact_rule_applied=world.constraints.contact_policy.value,
        clear_intervals=tuple(clear_intervals),
        checked_obstacles=tuple(checked_ids),
        notes=f"Rotation sweep [{lo_deg:.1f}, {hi_deg:.1f}] deg certified clear across {len(clear_intervals)} intervals",
    )
    return ValidationResult(
        checker_name="primary_rotation_solver",
        decision=SolverDecision.FEASIBLE,
        passed=True,
        witness=witness,
        reason=witness.notes,
        details={"intervals": len(clear_intervals), "signed_margin_mm": round(effective_margin, 6)},
    )
