"""Independent structured ActionReplay verifier (never executes arbitrary code)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple, Union

from actuglyph.actions import AssemblyState, MotionChecker, step_action
from actuglyph.domain import PlanReplayStatus, World


@dataclass(frozen=True)
class ReplayReport:
    status: PlanReplayStatus
    valid: bool
    goal_reached: bool
    steps_executed: int
    first_failing_step: Optional[int]
    first_failing_action_id: Optional[str]
    failure_reason: str
    total_cost: float
    final_state: Optional[AssemblyState]


def parse_structured_plan(raw: Union[str, dict, list], max_steps: int = 32) -> Tuple[Optional[List[str]], str]:
    data: Any = raw
    if isinstance(raw, str):
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if len(lines) >= 2:
                text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:]).strip()
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            return (None, f"Malformed JSON plan: {exc}")

    if isinstance(data, dict):
        if set(data.keys()) - {"actions"}:
            return (None, f"Unexpected top-level fields: {sorted(set(data.keys()) - {'actions'})}")
        if "actions" not in data or not isinstance(data["actions"], list):
            return (None, "Plan object must contain an 'actions' list")
        items = data["actions"]
    elif isinstance(data, list):
        items = data
    else:
        return (None, "Plan must be a JSON object with 'actions' or a list of actions")

    if len(items) > max_steps:
        return (None, f"Plan length {len(items)} exceeds maximum allowed steps ({max_steps})")

    action_ids: List[str] = []
    for idx, item in enumerate(items):
        if isinstance(item, str) and item.strip():
            action_ids.append(item.strip())
        elif isinstance(item, dict):
            if set(item.keys()) != {"action_id"} or not isinstance(item.get("action_id"), str) or not item["action_id"].strip():
                return (None, f"Step {idx} must be an object with solely a non-empty string 'action_id'")
            action_ids.append(item["action_id"].strip())
        else:
            return (None, f"Step {idx} has invalid action entry type")
    return (action_ids, "")


def replay_plan(
    world: World,
    plan_input: Union[str, dict, list],
    motion_checker: Optional[MotionChecker] = None,
    goal_action_id: Optional[str] = None,
    max_steps: int = 32,
) -> ReplayReport:
    action_ids, parse_err = parse_structured_plan(plan_input, max_steps=max_steps)
    if action_ids is None:
        return ReplayReport(PlanReplayStatus.MALFORMED_RESPONSE, False, False, 0, 0, None, parse_err, 0.0, None)

    state = AssemblyState.from_world(world)
    total_cost = 0.0
    target_action = goal_action_id or world.goal_action_id

    for idx, aid in enumerate(action_ids):
        res = step_action(world, state, aid, motion_checker=motion_checker)
        if res.status != PlanReplayStatus.VALID_PLAN or res.next_state is None:
            return ReplayReport(res.status, False, False, idx, idx, aid, res.reason, round(total_cost, 6), state)
        state = res.next_state
        total_cost += res.cost

    reached = bool(
        (target_action and target_action in state.executed_actions)
        or (world.goal_component_id and world.goal_component_id in state.removed_components)
    )
    if not reached:
        return ReplayReport(
            PlanReplayStatus.GOAL_NOT_REACHED, False, False, len(action_ids), None, None,
            "All actions were valid, but the declared goal was not reached", round(total_cost, 6), state
        )

    return ReplayReport(PlanReplayStatus.VALID_PLAN, True, True, len(action_ids), None, None, "", round(total_cost, 6), state)
