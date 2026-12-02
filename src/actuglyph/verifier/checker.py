"""Unified independent verification entry point and structured disagreement policy."""

from __future__ import annotations

from typing import FrozenSet, Optional, Tuple

from actuglyph.domain import ActionType, DisagreementArtifact, SolverDecision, ValidationResult, World
from actuglyph.verifier.rotation_verifier import verify_rotation
from actuglyph.verifier.translation_verifier import verify_translation


def verify_action(
    world: World,
    action_id: str,
    removed_component_ids: FrozenSet[str] = frozenset(),
) -> ValidationResult:
    amap = world.action_map()
    if action_id not in amap:
        return ValidationResult(
            checker_name="independent_verifier",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Action '{action_id}' not found in world '{world.world_id}'",
        )
    action = amap[action_id]
    if action.type == ActionType.TRANSLATE:
        return verify_translation(world, action, removed_component_ids=removed_component_ids)
    if action.type == ActionType.ROTATE:
        return verify_rotation(world, action, removed_component_ids=removed_component_ids)
    if action.type == ActionType.REMOVE_COMPONENT:
        if abs(action.dx_mm) > 1e-9 or abs(action.dy_mm) > 1e-9:
            return verify_translation(world, action, removed_component_ids=removed_component_ids)
        return ValidationResult(
            checker_name="independent_verifier",
            decision=SolverDecision.FEASIBLE,
            passed=True,
            reason=f"Direct removal '{action.component_id}' verified",
        )
    if action.type == ActionType.RELEASE_FASTENER:
        return ValidationResult(
            checker_name="independent_verifier",
            decision=SolverDecision.FEASIBLE,
            passed=True,
            reason=f"Fastener release '{action.fastener_id}' verified",
        )
    return ValidationResult(
        checker_name="independent_verifier",
        decision=SolverDecision.UNSUPPORTED,
        passed=False,
        reason=f"Unsupported action type '{action.type}'",
    )


def check_agreement(
    primary: ValidationResult,
    independent: ValidationResult,
    world: Optional[World] = None,
    action_id: str = "",
) -> Tuple[bool, str, Optional[DisagreementArtifact]]:
    """Enforce strict agreement between primary solver and independent verifier.

    Returns (agreed, message, disagreement_artifact_or_None).
    """
    valid_terminal = {SolverDecision.FEASIBLE, SolverDecision.BLOCKED}

    def _artifact(cls_name: str, note: str) -> Optional[DisagreementArtifact]:
        if world is None:
            return None
        return DisagreementArtifact(
            world_id=world.world_id,
            scene_hash=world.canonical_hash(),
            action_id=action_id,
            discrepancy_class=cls_name,
            primary_result=primary,
            independent_result=independent,
            notes=note,
        )

    if primary.decision not in valid_terminal:
        msg = f"Primary solver returned non-accepted decision: {primary.decision.value} ({primary.reason})"
        return (False, msg, _artifact(f"primary_{primary.decision.value.lower()}", msg))
    if independent.decision not in valid_terminal:
        msg = f"Independent verifier returned non-accepted decision: {independent.decision.value} ({independent.reason})"
        return (False, msg, _artifact(f"independent_{independent.decision.value.lower()}", msg))
    if primary.decision != independent.decision:
        msg = f"SOLVER_DISAGREEMENT: primary={primary.decision.value} vs independent={independent.decision.value}"
        return (False, msg, _artifact("terminal_verdict_disagreement", msg))
    return (True, f"Agreed: {primary.decision.value}", None)
