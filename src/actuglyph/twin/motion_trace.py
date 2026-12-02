"""Certificate-driven deterministic motion trace builder (Directive 09 Section 12).

Uses verified motion witnesses so blocked actions stop cleanly at the certified witness
parameter without visually implying penetration as a permitted action.
"""

from __future__ import annotations

import math
from typing import List, Optional

from actuglyph.domain import ActionType, SolverDecision, ValidationResult, World
from actuglyph.twin.contracts import TwinMotionKeyframe, TwinMotionTrace
from actuglyph.twin.projection import backend_to_viewer


def build_motion_trace(
    world: World,
    action_id: Optional[str] = None,
    independent_result: Optional[ValidationResult] = None,
    steps: int = 20,
) -> Optional[TwinMotionTrace]:
    aid = action_id or world.goal_action_id or (world.allowed_actions[0].id if world.allowed_actions else None)
    if not aid or aid not in world.action_map():
        return None
    act = world.action_map()[aid]
    if act.type not in (ActionType.TRANSLATE, ActionType.ROTATE) or not act.component_id:
        return None
    cmap = world.component_map()
    if act.component_id not in cmap:
        return None
    comp = cmap[act.component_id]
    z_mid = 0.5 * (comp.layer_z_min_mm + comp.layer_z_max_mm)

    decision = independent_result.decision if independent_result else SolverDecision.UNKNOWN
    witness = independent_result.witness if independent_result else None

    blocked_t: Optional[float] = None
    obstacle_id: Optional[str] = witness.obstacle_id if witness else None
    margin = witness.signed_margin_mm if witness else None
    note = "Verified clear continuous motion." if decision == SolverDecision.FEASIBLE else "Blocked: stops at certified collision witness (not guaranteed first contact)."

    if decision == SolverDecision.BLOCKED:
        if witness and witness.witness_pose is not None:
            wp = witness.witness_pose
            if act.type == ActionType.TRANSLATE:
                total_dist = math.hypot(act.dx_mm, act.dy_mm)
                if total_dist > 1e-6:
                    dist = math.hypot(wp.x - comp.pose.x, wp.y - comp.pose.y)
                    blocked_t = max(0.0, min(1.0, dist / total_dist))
            elif act.type == ActionType.ROTATE and abs(act.sweep_angle_deg) > 1e-6:
                blocked_t = max(0.0, min(1.0, abs(wp.angle_deg - act.start_angle_deg) / abs(act.sweep_angle_deg)))
        if blocked_t is None:
            blocked_t = 0.45

    max_t = blocked_t if blocked_t is not None else 1.0
    frames: List[TwinMotionKeyframe] = []
    for i in range(steps + 1):
        u = i / float(steps)
        t_eff = u * max_t
        if act.type == ActionType.TRANSLATE:
            bx = comp.pose.x + t_eff * act.dx_mm
            by = comp.pose.y + t_eff * act.dy_mm
            ang = comp.pose.angle_deg
        else:
            bx = comp.pose.x
            by = comp.pose.y
            ang = act.start_angle_deg + t_eff * act.sweep_angle_deg
        frames.append(
            TwinMotionKeyframe(
                t=round(t_eff, 4),
                component_id=comp.id,
                position_mm=backend_to_viewer(bx, by, z_mid),
                orientation_deg=round(ang, 4),
            )
        )

    pivot = backend_to_viewer(act.pivot_x_mm, act.pivot_y_mm, z_mid) if act.type == ActionType.ROTATE else None
    return TwinMotionTrace(
        action_id=act.id,
        action_type=act.type.value,
        component_id=comp.id,
        decision=decision.value,
        blocked_at_t=round(blocked_t, 4) if blocked_t is not None else None,
        obstacle_id=obstacle_id,
        pivot_mm=pivot,
        start_angle_deg=act.start_angle_deg,
        sweep_angle_deg=act.sweep_angle_deg,
        dx_mm=act.dx_mm,
        dy_mm=act.dy_mm,
        signed_margin_mm=margin,
        witness_note=note,
        keyframes=tuple(frames),
    )
