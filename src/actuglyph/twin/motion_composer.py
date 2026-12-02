"""Motion Composer 2.0 — Typed Sequential Action Validator, PathForge Integration & Event Stream (Directive 12 Sec 18).

Evaluates each typed action against the actual cumulative world state produced by preceding steps.
Supports `follow_verified_path` (independently re-verifying every PathForge segment against the
current scene & rejecting stale path certificates after upstream mutations).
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
from actuglyph.twin.certified_3d import Cuboid3D
from actuglyph.twin.pathforge import MovingBodyExtents, verify_path_certificate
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
    world_mutated = False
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

        if stype == "follow_verified_path":
            cert = params.get("certificate")
            obs_raw = params.get("obstacles", [])
            bounds_raw = params.get("workspace_bounds")
            ext_raw = params.get("moving_extents")
            expected_wh = params.get("bound_world_hash")
            if expected_wh and expected_wh != _world_hash(cur_world):
                halted = True
                reason = f"Stale path certificate invalidated: world mutated from {expected_wh} to {_world_hash(cur_world)}."
                events.append({"t_step": idx, "event": "Action rejected", "reason": reason})
                step_results.append({
                    "step_index": idx,
                    "type": stype,
                    "status": "INVALIDATED_STALE_CERTIFICATE",
                    "state_hash": step_hash,
                    "reason": reason,
                })
                continue
            if not cert or not bounds_raw:
                halted = True
                reason = "follow_verified_path requires certificate and workspace_bounds"
                events.append({"t_step": idx, "event": "Action rejected", "reason": reason})
                step_results.append({"step_index": idx, "type": stype, "status": "INVALID", "state_hash": step_hash, "reason": reason})
                continue
            try:
                if ext_raw and len(ext_raw) == 6:
                    ext = MovingBodyExtents(*[float(v) for v in ext_raw])
                else:
                    ext = MovingBodyExtents.centered(24.0, 24.0, 16.0)
                obs = [Cuboid3D(o["id"], o["cx"], o["cy"], o["cz"], o["wx"], o["wy"], o["wz"]) for o in obs_raw]
                bounds = tuple((float(b[0]), float(b[1])) for b in bounds_raw)
                audit = verify_path_certificate(cert, ext, obs, bounds)  # type: ignore[arg-type]
            except Exception as exc:
                halted = True
                events.append({"t_step": idx, "event": "Action rejected", "reason": str(exc)})
                step_results.append({"step_index": idx, "type": stype, "status": "INVALID", "state_hash": step_hash, "reason": str(exc)})
                continue

            if audit["verified"]:
                events.append({
                    "t_step": idx,
                    "event": "Clear segment verified",
                    "segments": audit["checked_segments"],
                    "cost_mm": audit["recomputed_cost_mm"],
                })
                step_results.append({
                    "step_index": idx,
                    "type": stype,
                    "status": "VALID",
                    "checked_segments": audit["checked_segments"],
                    "recomputed_cost_mm": audit["recomputed_cost_mm"],
                    "state_hash": step_hash,
                    "world_hash_after": _world_hash(cur_world),
                })
            else:
                halted = True
                events.append({"t_step": idx, "event": "Action rejected", "reason": "; ".join(audit["errors"])})
                step_results.append({
                    "step_index": idx,
                    "type": stype,
                    "status": "COLLISION",
                    "errors": audit["errors"],
                    "state_hash": step_hash,
                })

        elif stype in ("execute_world_action", "translate", "rotate"):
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
                world_mutated = True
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
        "world_mutated": world_mutated,
        "all_valid": not halted,
        "halted": halted,
        "goal_reached": goal_reached,
        "step_count": len(steps),
        "steps": step_results,
        "events": events,
    }
