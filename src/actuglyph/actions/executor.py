"""Typed action precondition checking and deterministic state transitions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, FrozenSet, Optional, Tuple

from actuglyph.actions.state import AssemblyState
from actuglyph.domain import (
    ActionPrimitive,
    ActionType,
    PlanReplayStatus,
    SolverDecision,
    ValidationResult,
    World,
)

MotionChecker = Callable[[World, str, FrozenSet[str]], ValidationResult]


@dataclass(frozen=True)
class StepResult:
    status: PlanReplayStatus
    next_state: Optional[AssemblyState]
    reason: str
    cost: float = 0.0
    motion_result: Optional[ValidationResult] = None


def check_preconditions(world: World, state: AssemblyState, action: ActionPrimitive) -> Tuple[bool, str]:
    for fid in action.precondition.required_released_fasteners:
        if fid not in state.released_fasteners:
            return (False, f"Fastener '{fid}' must be released before '{action.id}'")
    for cid in action.precondition.required_removed_components:
        if cid not in state.removed_components:
            return (False, f"Component '{cid}' must be removed before '{action.id}'")

    if action.type == ActionType.RELEASE_FASTENER:
        fmap = {f.id: f for f in world.fasteners}
        if not action.fastener_id or action.fastener_id not in fmap:
            return (False, f"Unknown fastener '{action.fastener_id}' in action '{action.id}'")
        if action.fastener_id in state.released_fasteners:
            return (False, f"Fastener '{action.fastener_id}' is already released")
        return (True, "")

    if action.component_id is None or action.component_id not in world.component_map():
        return (False, f"Unknown component '{action.component_id}' in action '{action.id}'")
    if action.component_id in state.removed_components:
        return (False, f"Component '{action.component_id}' has already been removed")

    for f in world.fasteners:
        if action.component_id in f.secures_component_ids and f.id not in state.released_fasteners:
            return (False, f"Component '{action.component_id}' is secured by unreleased fastener '{f.id}'")

    for att in world.attachments:
        if not att.active:
            continue
        if att.child_id == action.component_id:
            if att.fastener_id is not None and att.fastener_id not in state.released_fasteners:
                return (False, f"Component '{action.component_id}' is attached via unreleased fastener '{att.fastener_id}'")
            if att.fastener_id is None and att.parent_id not in state.removed_components:
                return (False, f"Component '{action.component_id}' is rigidly attached to '{att.parent_id}'")
    return (True, "")


def step_action(
    world: World,
    state: AssemblyState,
    action_id: str,
    motion_checker: Optional[MotionChecker] = None,
) -> StepResult:
    amap = world.action_map()
    if action_id not in amap:
        return StepResult(PlanReplayStatus.UNKNOWN_ACTION, None, f"Action '{action_id}' is not in world.allowed_actions")

    action = amap[action_id]
    ok, err = check_preconditions(world, state, action)
    if not ok:
        return StepResult(PlanReplayStatus.INVALID_PRECONDITION, None, err)

    motion_res: Optional[ValidationResult] = None
    needs_geometry = action.type in (ActionType.TRANSLATE, ActionType.ROTATE) or (
        action.type == ActionType.REMOVE_COMPONENT and (abs(action.dx_mm) > 1e-9 or abs(action.dy_mm) > 1e-9)
    )
    if needs_geometry and motion_checker is not None:
        motion_res = motion_checker(world, action.id, state.removed_components)
        if motion_res.decision == SolverDecision.BLOCKED:
            return StepResult(
                PlanReplayStatus.GEOMETRIC_COLLISION,
                None,
                motion_res.reason or f"Geometric collision on action '{action.id}'",
                motion_result=motion_res,
            )
        if motion_res.decision != SolverDecision.FEASIBLE:
            return StepResult(
                PlanReplayStatus.UNSUPPORTED_OPERATION,
                None,
                f"Motion check returned {motion_res.decision.value}: {motion_res.reason}",
                motion_result=motion_res,
            )

    if action.type == ActionType.RELEASE_FASTENER:
        assert action.fastener_id is not None
        nxt = state.with_released(action.fastener_id, action.id)
    elif action.type == ActionType.REMOVE_COMPONENT:
        assert action.component_id is not None
        nxt = state.with_removed(action.component_id, action.id)
    elif action.type == ActionType.TRANSLATE and action.id == world.goal_action_id and action.component_id:
        nxt = state.with_removed(action.component_id, action.id)
    else:
        nxt = state.with_action_only(action.id)

    return StepResult(PlanReplayStatus.VALID_PLAN, nxt, "ok", cost=action.cost, motion_result=motion_res)
