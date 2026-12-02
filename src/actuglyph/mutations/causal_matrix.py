"""CausalMatrix (TwinMatrix): 2x2 physical x appearance verified mutation family builder with structural diversity."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

from actuglyph.domain import (
    MutationOperator,
    MutationRecord,
    MutationRelation,
    QuestionContract,
    ReasoningMechanism,
    SolverDecision,
    ValidationResult,
    World,
)
from actuglyph.geometry import solve_action
from actuglyph.mutations.operators import apply_mutation
from actuglyph.planner import plan_disassembly
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds.compositional import enrich_structural_diversity
from actuglyph.worlds.templates import (
    generate_battery_bay,
    generate_motor_cradle,
    generate_service_assembly,
    generate_tool_station,
)


@dataclass(frozen=True)
class SolvedWorldSpec:
    cell_label: str
    world: World
    question: QuestionContract
    reference_answer: str
    valid_answers: Tuple[str, ...]
    signed_margin_mm: Optional[float]
    primary_result: ValidationResult
    independent_result: ValidationResult
    mutation: Optional[MutationRecord] = None


def _answer_option_for_bool(question: QuestionContract, is_feasible: bool) -> str:
    target_text = "Yes" if is_feasible else "No"
    for opt in question.options:
        if opt.text.strip().lower() == target_text.lower():
            return opt.id
    return "A" if is_feasible else "B"


def _solve_and_verify_world(world: World, question: QuestionContract):
    if world.mechanism == ReasoningMechanism.DEPENDENCY_PLANNING:
        p_plan = plan_disassembly(world, motion_checker=solve_action)
        i_plan = plan_disassembly(world, motion_checker=verify_action)
        p_res = ValidationResult(
            checker_name="primary_planner",
            decision=p_plan.decision,
            passed=p_plan.decision == SolverDecision.FEASIBLE,
            reason=p_plan.reason,
            details={"optimal_plan": list(p_plan.optimal_plan), "total_cost": p_plan.total_cost},
        )
        i_res = ValidationResult(
            checker_name="independent_planner",
            decision=i_plan.decision,
            passed=i_plan.decision == SolverDecision.FEASIBLE,
            reason=i_plan.reason,
            details={"optimal_plan": list(i_plan.optimal_plan), "total_cost": i_plan.total_cost},
        )
        if p_plan.decision != SolverDecision.FEASIBLE or i_plan.decision != SolverDecision.FEASIBLE:
            return (False, "Plan unreachable or unknown", "", (), None, p_res, i_res)
        if p_plan.optimal_plan != i_plan.optimal_plan:
            return (False, "SOLVER_DISAGREEMENT on optimal disassembly plan", "", (), None, p_res, i_res)
        plan_key = " -> ".join(p_plan.optimal_plan)
        ref_id = next((o.id for o in question.options if o.action_id == plan_key), "")
        if not ref_id:
            return (False, f"Optimal plan '{plan_key}' not in question options", "", (), None, p_res, i_res)
        return (True, "Agreed", ref_id, (ref_id,), None, p_res, i_res)

    action_id = world.goal_action_id or world.allowed_actions[0].id
    p_res = solve_action(world, action_id)
    i_res = verify_action(world, action_id)
    ok, msg, _ = check_agreement(p_res, i_res, world=world, action_id=action_id)
    if not ok:
        return (False, msg, "", (), None, p_res, i_res)
    is_feas = p_res.decision == SolverDecision.FEASIBLE
    ref_id = _answer_option_for_bool(question, is_feas)
    margin = i_res.witness.signed_margin_mm if i_res.witness else (p_res.witness.signed_margin_mm if p_res.witness else None)
    return (True, msg, ref_id, (ref_id,), margin, p_res, i_res)


def build_factorial_family(
    template: str,
    seed: int,
    margin_magnitude_mm: float = 6.0,
) -> Tuple[Optional[List[SolvedWorldSpec]], str]:
    variant_code = seed % 16
    if template == "battery_bay":
        w_a1, q_base = generate_battery_bay(seed, target_margin_mm=+abs(margin_magnitude_mm), palette_index=0)
        w_a1 = enrich_structural_diversity(w_a1, variant_code)
        w_a2, changed_p, preserved_p = apply_mutation(
            w_a1,
            MutationOperator.RESIZE_OPENING,
            {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": -2.0 * abs(margin_magnitude_mm)},
        )
        phys_op = MutationOperator.RESIZE_OPENING
    elif template == "motor_cradle":
        w_a1, q_base = generate_motor_cradle(seed, target_margin_mm=+abs(margin_magnitude_mm), palette_index=0)
        w_a1 = enrich_structural_diversity(w_a1, variant_code)
        w_a2, changed_p, preserved_p = apply_mutation(
            w_a1,
            MutationOperator.RESIZE_OPENING,
            {"left_id": "bottom_stop", "right_id": "top_stop", "axis": "y", "delta_each_mm": -2.0 * abs(margin_magnitude_mm)},
        )
        phys_op = MutationOperator.RESIZE_OPENING
    elif template == "tool_station":
        w_a1, q_base = generate_tool_station(seed, target_margin_mm=+abs(margin_magnitude_mm), palette_index=0)
        w_a1 = enrich_structural_diversity(w_a1, variant_code)
        w_a2, changed_p, preserved_p = apply_mutation(
            w_a1,
            MutationOperator.CHANGE_TOOL_DIMENSIONS,
            {"component_id": "wrench", "delta_length_mm": +2.0 * abs(margin_magnitude_mm)},
        )
        phys_op = MutationOperator.CHANGE_TOOL_DIMENSIONS
    elif template == "service_assembly":
        w_a1, q_base = generate_service_assembly(seed, bracket_blocks=False, palette_index=0)
        w_a1 = enrich_structural_diversity(w_a1, variant_code)
        w_a2, changed_p, preserved_p = apply_mutation(
            w_a1,
            MutationOperator.SHIFT_BLOCKER,
            {"component_id": "bracket_b1", "dx_mm": -88.0, "dy_mm": 0.0},
        )
        phys_op = MutationOperator.SHIFT_BLOCKER
    else:
        return (None, f"Unknown template '{template}'")

    w_b1, changed_app1, preserved_app1 = apply_mutation(w_a1, MutationOperator.RECOLOR, {"palette_index": 2, "pattern": "hatch"})
    w_b2, changed_app2, preserved_app2 = apply_mutation(w_a2, MutationOperator.RECOLOR, {"palette_index": 2, "pattern": "hatch"})

    if w_a1.geometry_hash() != w_b1.geometry_hash() or w_a2.geometry_hash() != w_b2.geometry_hash():
        return (None, "Appearance mutation violated geometry_hash invariance")

    results = {}
    for label, w in (("A1", w_a1), ("B1", w_b1), ("A2", w_a2), ("B2", w_b2)):
        ok, msg, ref, valid_ans, margin, p_res, i_res = _solve_and_verify_world(w, q_base)
        if not ok:
            return (None, f"Cell {label} failed verification: {msg}")
        results[label] = (w, ref, valid_ans, margin, p_res, i_res)

    if results["A1"][1] == results["A2"][1] or results["B1"][1] == results["B2"][1]:
        return (None, "Physical mutation did not flip reference answer")
    if results["A1"][1] != results["B1"][1] or results["A2"][1] != results["B2"][1]:
        return (None, "Appearance mutation unexpectedly altered reference answer")

    specs = [
        SolvedWorldSpec("A1", results["A1"][0], q_base, results["A1"][1], results["A1"][2], results["A1"][3], results["A1"][4], results["A1"][5], None),
        SolvedWorldSpec(
            "B1", results["B1"][0], q_base, results["B1"][1], results["B1"][2], results["B1"][3], results["B1"][4], results["B1"][5],
            MutationRecord(operator=MutationOperator.RECOLOR, parent_scene_hash=w_a1.canonical_hash(), child_scene_hash=w_b1.canonical_hash(), changed_fields=changed_app1, preserved_fields=preserved_app1, expected_relation=MutationRelation.PRESERVE, verified_relation=MutationRelation.PRESERVE, physical_witness=results["B1"][5].witness),
        ),
        SolvedWorldSpec(
            "A2", results["A2"][0], q_base, results["A2"][1], results["A2"][2], results["A2"][3], results["A2"][4], results["A2"][5],
            MutationRecord(operator=phys_op, parent_scene_hash=w_a1.canonical_hash(), child_scene_hash=w_a2.canonical_hash(), changed_fields=changed_p, preserved_fields=preserved_p, expected_relation=MutationRelation.FLIP, verified_relation=MutationRelation.FLIP, physical_witness=results["A2"][5].witness),
        ),
        SolvedWorldSpec(
            "B2", results["B2"][0], q_base, results["B2"][1], results["B2"][2], results["B2"][3], results["B2"][4], results["B2"][5],
            MutationRecord(operator=MutationOperator.RECOLOR, parent_scene_hash=w_a2.canonical_hash(), child_scene_hash=w_b2.canonical_hash(), changed_fields=changed_app2, preserved_fields=preserved_app2, expected_relation=MutationRelation.PRESERVE, verified_relation=MutationRelation.PRESERVE, physical_witness=results["B2"][5].witness),
        ),
    ]
    return (specs, "Verified 2x2 factorial family")
