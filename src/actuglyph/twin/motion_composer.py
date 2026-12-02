"""Motion Composer — Typed Sequential Action Validator & Event Stream (Directive 10 Sections 23-25).

Evaluates each typed action against the actual cumulative world state produced by preceding steps.
Stops successful-plan execution immediately on the first invalid/blocked step, marks remaining
steps UNEXECUTED, and emits only evidence-backed physical events.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from actuglyph.domain import MutationOperator, SolverDecision, World, to_jsonable
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.verifier import check_agreement, verify_action

MAX_SEQUENCE_STEPS = 24


def _world_hash(world: World) -> str:
    return hashlib.sha256(json.dumps(to_jsonable(world), sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _step_state_hash(world: World, step_spec: Dict[str, Any]) -> str:
    payload = {"world_hash": _world_hash(world), "step": step_spec}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def validate_action_sequence(
    initial_world: World,
    steps: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Validate and simulate a typed sequence of supported physical operations on `initial_world`."""
    if len(steps) > MAX_SEQUENCE_STEPS:
        raise ValueError(f"Action sequence exceeds maximum allowed {MAX_SEQUENCE_STEPS} steps")

    cur_world = initial_world
    step_results: List[Dict[str, Any]] = []
    events: List[Dict[str, Any]] = []
    halted = False
    goal_reached = False

    for idx, step in enumerate(steps):
        stype = str(step.get("type", ""))
        params = dict(step.get("parameters", {}))
        step_hash = _step_state_hash(cur_world, step)

        if halted:
            step_results.append({
                "step_index": idx,
                "type": stype,
                "status": "UNEXECUTED",
                "state_hash": step_hash,
                "reason": "Halted after earlier invalid or blocked step.",
            })
            continue

        events.append({"t_step": idx, "event": "Action started", "type": stype})

        if stype in ("execute_world_action", "translate", "rotate"):
            aid = str(params.get("action_id") or cur_world.goal_action_id or (cur_world.allowed_actions[0].id if cur_world.allowed_actions else ""))
            if not aid or aid not in cur_world.action_map():
                halted = True
                events.append({"t_step": idx, "event": "Action rejected", "reason": f"Unknown action_id '{aid}'"})
                step_results.append({"step_index": idx, "type": stype, "status": "INVALID", "state_hash": step_hash, "reason": f"Unknown action_id '{aid}'"})
                continue

            p_res = solve_action(cur_world, aid)
            i_res = verify_action(cur_world, aid)
            agreed, agree_msg, _ = check_agreement(p_res, i_res, world=cur_world, action_id=aid)
            if not agreed or p_res.decision == SolverDecision.UNKNOWN:
                halted = True
                events.append({"t_step": idx, "event": "Action rejected", "reason": f"Verification unknown/disagreement: {agree_msg}"})
                step_results.append({"step_index": idx, "type": stype, "action_id": aid, "status": "UNKNOWN", "state_hash": step_hash, "reason": agree_msg})
                continue

            if p_res.decision == SolverDecision.FEASIBLE:
                events.append({"t_step": idx, "event": "Clear segment verified", "action_id": aid})
                is_goal = (aid == cur_world.goal_action_id)
                if is_goal:
                    goal_reached = True
                    events.append({"t_step": idx, "event": "Goal reached", "action_id": aid})
                step_results.append({
                    "step_index": idx,
                    "type": stype,
                    "action_id": aid,
                    "status": "VALID",
                    "decision": "FEASIBLE",
                    "goal_reached": is_goal,
                    "state_hash": step_hash,
                    "world_hash_after": _world_hash(cur_world),
                })
            else:
                halted = True
                obs_id = i_res.witness.obstacle_id if i_res.witness else None
                events.append({"t_step": idx, "event": "Collision witness encountered", "action_id": aid, "obstacle_id": obs_id})
                step_results.append({
                    "step_index": idx,
                    "type": stype,
                    "action_id": aid,
                    "status": "COLLISION",
                    "decision": "BLOCKED",
                    "obstacle_id": obs_id,
                    "state_hash": step_hash,
                })

        elif stype in ("shift_blocker", "resize_opening", "change_tool_dimensions", "remove_component", "release_attachment"):
            try:
                if stype == "remove_component":
                    op = MutationOperator.REMOVE_OBSTACLE
                elif stype == "release_attachment":
                    op = MutationOperator.TOGGLE_FASTENER
                else:
                    op = MutationOperator(stype)
                next_world, _, _ = apply_mutation(cur_world, op, params)
                cur_world = next_world
                if stype == "release_attachment":
                    events.append({"t_step": idx, "event": "Attachment released", "parameters": params})
                else:
                    events.append({"t_step": idx, "event": "Precondition satisfied", "operator": op.value})
                step_results.append({
                    "step_index": idx,
                    "type": stype,
                    "status": "VALID",
                    "state_hash": step_hash,
                    "world_hash_after": _world_hash(cur_world),
                })
            except Exception as exc:
                halted = True
                events.append({"t_step": idx, "event": "Action rejected", "reason": str(exc)})
                step_results.append({
                    "step_index": idx,
                    "type": stype,
                    "status": "INVALID",
                    "state_hash": step_hash,
                    "reason": str(exc),
                })
        else:
            halted = True
            events.append({"t_step": idx, "event": "Action rejected", "reason": f"Unsupported action type '{stype}'"})
            step_results.append({
                "step_index": idx,
                "type": stype,
                "status": "INVALID",
                "state_hash": step_hash,
                "reason": f"Unsupported action type '{stype}'",
            })

    return {
        "initial_world_hash": _world_hash(initial_world),
        "final_world_hash": _world_hash(cur_world),
        "all_valid": not halted,
        "halted": halted,
        "goal_reached": goal_reached,
        "step_count": len(steps),
        "steps": step_results,
        "events": events,
    }
