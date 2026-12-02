"""Primary continuous translation solver using Shapely swept volumes with broad-phase AABB pruning."""

from __future__ import annotations

from typing import FrozenSet, Tuple

from shapely.ops import unary_union

from actuglyph.domain import (
    ActionPrimitive,
    ClearInterval,
    PhysicalWitness,
    Pose,
    SolverDecision,
    ValidationResult,
    World,
)
from actuglyph.geometry.shapes import (
    aabb_min_distance,
    component_aabb,
    is_contact_allowed,
    shape_to_polygon,
    z_layers_overlap,
)


def _build_swept_volume(start_poly, end_poly):
    if start_poly.equals(start_poly.convex_hull):
        return unary_union([start_poly, end_poly]).convex_hull
    return None


def _signed_distance(geom_a, geom_b) -> float:
    if geom_a.intersects(geom_b):
        inter = geom_a.intersection(geom_b)
        if inter.area > 1e-9:
            return -max(1e-6, (inter.area ** 0.5) * 0.5)
        return 0.0
    return float(geom_a.distance(geom_b))


def _find_first_collision_t(mover_comp, obs_poly, dx: float, dy: float, clearance_mm: float, steps: int = 64) -> float:
    def violates(t: float) -> bool:
        p = Pose(
            x=mover_comp.pose.x + t * dx,
            y=mover_comp.pose.y + t * dy,
            angle_deg=mover_comp.pose.angle_deg,
        )
        poly, _ = shape_to_polygon(mover_comp, pose_override=p)
        return _signed_distance(poly, obs_poly) < clearance_mm

    if violates(0.0):
        return 0.0
    if abs(dx) < 1e-12 and abs(dy) < 1e-12:
        return 0.0

    prev_t = 0.0
    for i in range(1, steps + 1):
        curr_t = i / steps
        if violates(curr_t):
            lo, hi = prev_t, curr_t
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                if violates(mid):
                    hi = mid
                else:
                    lo = mid
            return round(hi, 6)
        prev_t = curr_t
    return 1.0


def solve_translation(
    world: World,
    action: ActionPrimitive,
    removed_component_ids: FrozenSet[str] = frozenset(),
) -> ValidationResult:
    """Check continuous straight-line translation using Euclidean clearance semantics."""
    comp_map = world.component_map()
    if action.component_id is None or action.component_id not in comp_map:
        return ValidationResult(
            checker_name="primary_translation_solver",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Unknown component_id '{action.component_id}' in action '{action.id}'",
        )
    if action.component_id in removed_component_ids:
        return ValidationResult(
            checker_name="primary_translation_solver",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Component '{action.component_id}' is already removed",
        )

    mover = comp_map[action.component_id]
    start_poly, err = shape_to_polygon(mover)
    if start_poly is None:
        return ValidationResult(
            checker_name="primary_translation_solver",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=err,
        )

    end_pose = Pose(
        x=mover.pose.x + action.dx_mm,
        y=mover.pose.y + action.dy_mm,
        angle_deg=mover.pose.angle_deg,
    )
    end_poly, err = shape_to_polygon(mover, pose_override=end_pose)
    if end_poly is None:
        return ValidationResult(
            checker_name="primary_translation_solver",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=err,
        )

    swept = _build_swept_volume(start_poly, end_poly)
    if swept is None:
        return ValidationResult(
            checker_name="primary_translation_solver",
            decision=SolverDecision.UNSUPPORTED,
            passed=False,
            reason="Non-convex moving polygon is not supported for swept-hull translation",
        )

    # Conservative broad-phase swept AABB
    a0 = component_aabb(mover)
    a1 = component_aabb(mover, pose_override=end_pose)
    swept_box = (min(a0[0], a1[0]), min(a0[1], a1[1]), max(a0[2], a1[2]), max(a0[3], a1[3]))

    clearance = world.constraints.clearance_mm
    tol = world.constraints.tolerance_mm

    checked_obstacles: list[str] = []
    min_signed_margin: float | None = None
    worst_obstacle_id: str | None = None
    blocking_obstacles: list[Tuple[float, str, object]] = []

    for comp in world.components:
        if comp.id == mover.id or comp.id in removed_component_ids:
            continue
        if not z_layers_overlap(mover, comp):
            continue

        # Validate obstacle geometry (cached)
        obs_poly, obs_err = shape_to_polygon(comp)
        if obs_poly is None:
            return ValidationResult(
                checker_name="primary_translation_solver",
                decision=SolverDecision.INVALID,
                passed=False,
                reason=obs_err,
            )

        if is_contact_allowed(mover.id, comp.id, world.constraints):
            if start_poly.intersection(obs_poly).area > (tol * tol + 1e-6):
                return ValidationResult(
                    checker_name="primary_translation_solver",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Initial interpenetration with '{comp.id}' exceeds tolerance",
                )
            continue

        checked_obstacles.append(comp.id)

        # Conservative O(1) broad-phase AABB distance lower bound
        obs_box = component_aabb(comp)
        lb_dist = aabb_min_distance(swept_box, obs_box)
        if lb_dist > clearance + tol and (min_signed_margin is not None and (lb_dist - clearance) > min_signed_margin):
            # Safely clear and cannot be the minimum-margin obstacle
            continue

        # Initial overlap check
        init_dist = _signed_distance(start_poly, obs_poly)
        if init_dist < -tol:
            return ValidationResult(
                checker_name="primary_translation_solver",
                decision=SolverDecision.INVALID,
                passed=False,
                reason=f"Invalid initial overlap between '{mover.id}' and '{comp.id}'",
            )

        dist = _signed_distance(swept, obs_poly)
        margin = dist - clearance
        if min_signed_margin is None or margin < min_signed_margin:
            min_signed_margin = margin
            worst_obstacle_id = comp.id

        if margin < -tol:
            blocking_obstacles.append((margin, comp.id, obs_poly))

    if blocking_obstacles:
        blocking_obstacles.sort(key=lambda item: item[0])
        worst_margin, obs_id, obs_poly = blocking_obstacles[0]
        t_col = _find_first_collision_t(mover, obs_poly, action.dx_mm, action.dy_mm, clearance)
        witness_pose = Pose(
            x=round(mover.pose.x + t_col * action.dx_mm, 6),
            y=round(mover.pose.y + t_col * action.dy_mm, 6),
            angle_deg=mover.pose.angle_deg,
        )
        witness = PhysicalWitness(
            witness_type="blocked_translation",
            action_id=action.id,
            decision=SolverDecision.BLOCKED,
            obstacle_id=obs_id,
            collision_parameter=t_col,
            witness_pose=witness_pose,
            min_clearance_mm=round(worst_margin + clearance, 6),
            signed_margin_mm=round(worst_margin, 6),
            contact_rule_applied=world.constraints.contact_policy.value,
            checked_obstacles=tuple(checked_obstacles),
            notes=f"Swept volume violates {clearance} mm clearance against '{obs_id}' at t={t_col}",
        )
        return ValidationResult(
            checker_name="primary_translation_solver",
            decision=SolverDecision.BLOCKED,
            passed=True,
            witness=witness,
            reason=witness.notes,
            details={"signed_margin_mm": round(worst_margin, 6), "obstacle_id": obs_id},
        )

    if min_signed_margin is not None and abs(min_signed_margin) <= tol:
        witness = PhysicalWitness(
            witness_type="unknown",
            action_id=action.id,
            decision=SolverDecision.UNKNOWN,
            obstacle_id=worst_obstacle_id,
            signed_margin_mm=round(min_signed_margin, 6),
            contact_rule_applied=world.constraints.contact_policy.value,
            checked_obstacles=tuple(checked_obstacles),
            notes=f"Signed margin {min_signed_margin:.4f} mm within tolerance band +/-{tol} mm",
        )
        return ValidationResult(
            checker_name="primary_translation_solver",
            decision=SolverDecision.UNKNOWN,
            passed=False,
            witness=witness,
            reason=witness.notes,
        )

    effective_margin = min_signed_margin if min_signed_margin is not None else 999.0
    clear_interval = ClearInterval(
        start=0.0,
        end=1.0,
        min_distance_mm=round(effective_margin + clearance, 6),
        displacement_bound_mm=0.0,
        certified_clearance_mm=round(effective_margin, 6),
    )
    witness = PhysicalWitness(
        witness_type="clear_translation",
        action_id=action.id,
        decision=SolverDecision.FEASIBLE,
        min_clearance_mm=round(effective_margin + clearance, 6),
        signed_margin_mm=round(effective_margin, 6),
        contact_rule_applied=world.constraints.contact_policy.value,
        clear_intervals=(clear_interval,),
        checked_obstacles=tuple(checked_obstacles),
        notes=f"Swept translation certified clear with signed margin +{effective_margin:.3f} mm",
    )
    return ValidationResult(
        checker_name="primary_translation_solver",
        decision=SolverDecision.FEASIBLE,
        passed=True,
        witness=witness,
        reason=witness.notes,
        details={"signed_margin_mm": round(effective_margin, 6)},
    )
