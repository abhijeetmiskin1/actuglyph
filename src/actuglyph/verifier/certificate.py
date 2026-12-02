"""Compact ProofCertificate builder and independent certificate checker.

STRICT INDEPENDENCE: Never imports `actuglyph.geometry` or `shapely`.
"""

from __future__ import annotations

from typing import FrozenSet

from actuglyph.domain import (
    ActionType,
    ProofCertificate,
    QuestionContract,
    SolverDecision,
    ValidationResult,
    World,
)
from actuglyph.verifier.rotation_verifier import verify_rotation
from actuglyph.verifier.translation_verifier import verify_translation


def build_certificate(
    world: World,
    question: QuestionContract,
    reference_answer: str,
    action_id: str,
    primary_result: ValidationResult,
    independent_result: ValidationResult,
) -> ProofCertificate:
    witness = primary_result.witness or independent_result.witness
    clear_intervals = witness.clear_intervals if witness else ()
    checked_obstacles = (
        independent_result.witness.checked_obstacles
        if independent_result.witness
        else (witness.checked_obstacles if witness else ())
    )
    plan_ids = tuple(independent_result.details.get("optimal_plan", ())) or (
        witness.plan_action_ids if witness else ()
    )
    action = world.action_map().get(action_id)
    assumptions = {
        "action_id": action_id,
        "action_type": action.type.value if action else "plan",
        "dx_mm": action.dx_mm if action else 0.0,
        "dy_mm": action.dy_mm if action else 0.0,
        "start_angle_deg": action.start_angle_deg if action else 0.0,
        "sweep_angle_deg": action.sweep_angle_deg if action else 0.0,
        "contact_policy": world.constraints.contact_policy.value,
        "rotation_allowed": world.constraints.rotation_allowed,
    }
    proof_type = (
        witness.witness_type
        if witness
        else ("unreachable_plan" if independent_result.decision == SolverDecision.BLOCKED else "valid_plan")
    )
    cert = ProofCertificate(
        scene_hash=world.canonical_hash(),
        question_hash=question.canonical_hash(),
        reference_answer=reference_answer,
        proof_type=proof_type,
        motion_assumptions=assumptions,
        checked_obstacles=checked_obstacles,
        collision_witness=witness if witness and witness.decision == SolverDecision.BLOCKED else None,
        clear_interval_partition=clear_intervals if witness and witness.decision == SolverDecision.FEASIBLE else (),
        plan_action_ids=plan_ids,
        applicable_tolerances={
            "clearance_mm": world.constraints.clearance_mm,
            "tolerance_mm": world.constraints.tolerance_mm,
        },
        verification_method=independent_result.checker_name,
        checker_version="1.1.0",
    )
    return cert.with_hash()


def _intervals_cover(intervals, domain_lo: float, domain_hi: float, eps: float = 1e-4) -> bool:
    if not intervals:
        return False
    ordered = sorted(intervals, key=lambda iv: iv.start)
    if ordered[0].start > domain_lo + eps:
        return False
    cursor = ordered[0].end
    for iv in ordered[1:]:
        if iv.start > cursor + eps:
            return False
        if iv.end > cursor:
            cursor = iv.end
    return cursor >= domain_hi - eps


def verify_certificate(
    world: World,
    question: QuestionContract,
    certificate: ProofCertificate,
    removed_component_ids: FrozenSet[str] = frozenset(),
) -> ValidationResult:
    """Independently validate ProofCertificate hash seals, policy, witness, intervals, and plan replay."""
    if certificate.scene_hash != world.canonical_hash():
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.INVALID,
            passed=False,
            reason="Certificate scene_hash does not match current World canonical hash",
        )
    if certificate.question_hash != question.canonical_hash():
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.INVALID,
            passed=False,
            reason="Certificate question_hash does not match current QuestionContract hash",
        )
    if certificate.certificate_hash != certificate.compute_hash():
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.INVALID,
            passed=False,
            reason="Certificate hash seal is corrupted or tampered",
        )

    if abs(certificate.applicable_tolerances.get("clearance_mm", -1.0) - world.constraints.clearance_mm) > 1e-9:
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.INVALID,
            passed=False,
            reason="Certificate clearance_mm does not match world.constraints",
        )
    if abs(certificate.applicable_tolerances.get("tolerance_mm", -1.0) - world.constraints.tolerance_mm) > 1e-9:
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.INVALID,
            passed=False,
            reason="Certificate tolerance_mm does not match world.constraints",
        )

    # Validate finite-state plan certificates by independent replay
    if certificate.proof_type == "unreachable_plan":
        from actuglyph.planner.search import plan_disassembly
        from actuglyph.verifier.checker import verify_action

        indep_plan = plan_disassembly(world, motion_checker=verify_action)
        if indep_plan.decision != SolverDecision.BLOCKED:
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason=f"Certificate claims unreachable plan but independent planner returned {indep_plan.decision.value}",
            )
        if question.options:
            no_ids = {o.id for o in question.options if o.text.strip().lower() == "no"}
            if no_ids and certificate.reference_answer not in no_ids:
                return ValidationResult(
                    checker_name="proof_certificate_checker",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Unreachable plan reference_answer '{certificate.reference_answer}' contradicts 'No' option",
                )
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.BLOCKED,
            passed=True,
            reason="Finite-state plan unreachability independently verified",
        )

    if certificate.proof_type == "valid_plan":
        if not certificate.plan_action_ids:
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason="Plan certificate is missing plan_action_ids",
            )
        from actuglyph.planner.replay import replay_plan
        from actuglyph.verifier.checker import verify_action

        rep = replay_plan(world, list(certificate.plan_action_ids), motion_checker=verify_action)
        if not rep.valid:
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason=f"Independent plan replay failed: {rep.status.value} ({rep.failure_reason})",
            )
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.FEASIBLE,
            passed=True,
            reason=f"Finite-state plan certificate independently replayed ({len(certificate.plan_action_ids)} steps)",
        )

    action_id = certificate.motion_assumptions.get("action_id")
    if not action_id or action_id not in world.action_map():
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Certificate action_id '{action_id}' missing from world",
        )
    action = world.action_map()[action_id]

    if action.type == ActionType.TRANSLATE:
        if (
            abs(certificate.motion_assumptions.get("dx_mm", 0.0) - action.dx_mm) > 1e-6
            or abs(certificate.motion_assumptions.get("dy_mm", 0.0) - action.dy_mm) > 1e-6
        ):
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason="Certificate translation endpoints do not match world action",
            )
        indep = verify_translation(world, action, removed_component_ids=removed_component_ids)
        domain_lo, domain_hi = 0.0, 1.0
    elif action.type == ActionType.ROTATE:
        if (
            abs(certificate.motion_assumptions.get("start_angle_deg", 0.0) - action.start_angle_deg) > 1e-6
            or abs(certificate.motion_assumptions.get("sweep_angle_deg", 0.0) - action.sweep_angle_deg) > 1e-6
        ):
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason="Certificate rotation sweep does not match world action",
            )
        indep = verify_rotation(world, action, removed_component_ids=removed_component_ids)
        eff_sweep = max(-360.0, min(360.0, action.sweep_angle_deg))
        domain_lo = min(action.start_angle_deg, action.start_angle_deg + eff_sweep)
        domain_hi = max(action.start_angle_deg, action.start_angle_deg + eff_sweep)
    else:
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.INVALID,
            passed=False,
            reason=f"Unsupported action type '{action.type}' in certificate",
        )

    if indep.witness:
        missing = set(indep.witness.checked_obstacles) - set(certificate.checked_obstacles)
        if missing:
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason=f"Certificate omitted required obstacles: {sorted(missing)}",
            )

    if certificate.proof_type in ("blocked_translation", "blocked_rotation"):
        if indep.decision != SolverDecision.BLOCKED:
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason=f"Certificate claims BLOCKED but independent check returned {indep.decision.value}",
            )
        cw = certificate.collision_witness
        if cw is None or not cw.obstacle_id or cw.obstacle_id not in world.component_map() or cw.witness_pose is None:
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason="Blocked certificate missing valid obstacle_id or witness_pose",
            )
        # Validate reference_answer matches "No" option for binary questions
        if question.options:
            no_ids = {o.id for o in question.options if o.text.strip().lower() == "no"}
            if no_ids and certificate.reference_answer not in no_ids:
                return ValidationResult(
                    checker_name="proof_certificate_checker",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Blocked certificate reference_answer '{certificate.reference_answer}' contradicts 'No' option",
                )
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.BLOCKED,
            passed=True,
            witness=cw,
            reason="Blocked proof certificate independently validated",
        )

    if certificate.proof_type in ("clear_translation", "clear_rotation"):
        if indep.decision != SolverDecision.FEASIBLE:
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason=f"Certificate claims FEASIBLE but independent check returned {indep.decision.value}",
            )
        if not _intervals_cover(certificate.clear_interval_partition, domain_lo, domain_hi):
            return ValidationResult(
                checker_name="proof_certificate_checker",
                decision=SolverDecision.INVALID,
                passed=False,
                reason="Clear interval partition does not cover full motion domain",
            )
        if question.options:
            yes_ids = {o.id for o in question.options if o.text.strip().lower() == "yes"}
            if yes_ids and certificate.reference_answer not in yes_ids:
                return ValidationResult(
                    checker_name="proof_certificate_checker",
                    decision=SolverDecision.INVALID,
                    passed=False,
                    reason=f"Clear certificate reference_answer '{certificate.reference_answer}' contradicts 'Yes' option",
                )
        return ValidationResult(
            checker_name="proof_certificate_checker",
            decision=SolverDecision.FEASIBLE,
            passed=True,
            witness=indep.witness,
            reason="Clear proof certificate independently validated",
        )

    return ValidationResult(
        checker_name="proof_certificate_checker",
        decision=SolverDecision.INVALID,
        passed=False,
        reason=f"Unsupported certificate proof_type '{certificate.proof_type}'",
    )
