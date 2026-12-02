"""Unified primary geometry solver dispatch."""

from __future__ import annotations

from typing import FrozenSet

from actuglyph.domain import ActionType, SolverDecision, ValidationResult, World
from actuglyph.geometry.rotation import solve_rotation
from actuglyph.geometry.translation import solve_translation


def solve_action(
    world: World,
    action_id: str,
    removed_component_ids: FrozenSet[str] = frozenset(),
) -> ValidationResult:
    amap = world.action_map()
    if action_id not in amap:
        return ValidationResult(
            checker_name="primary_solver",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Action '{action_id}' not found in world '{world.world_id}'",
        )
    action = amap[action_id]
    if action.type == ActionType.TRANSLATE:
        return solve_translation(world, action, removed_component_ids=removed_component_ids)
    if action.type == ActionType.ROTATE:
        return solve_rotation(world, action, removed_component_ids=removed_component_ids)
    if action.type == ActionType.REMOVE_COMPONENT:
        if abs(action.dx_mm) > 1e-9 or abs(action.dy_mm) > 1e-9:
            return solve_translation(world, action, removed_component_ids=removed_component_ids)
        return ValidationResult(
            checker_name="primary_solver",
            decision=SolverDecision.FEASIBLE,
            passed=True,
            reason=f"Direct removal of '{action.component_id}' has no swept translation",
        )
    if action.type == ActionType.RELEASE_FASTENER:
        return ValidationResult(
            checker_name="primary_solver",
            decision=SolverDecision.FEASIBLE,
            passed=True,
            reason=f"Fastener release '{action.fastener_id}' is non-geometric",
        )
    return ValidationResult(
        checker_name="primary_solver",
        decision=SolverDecision.UNSUPPORTED,
        passed=False,
        reason=f"Unsupported action type '{action.type}'",
    )
