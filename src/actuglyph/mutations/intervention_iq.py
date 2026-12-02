"""InterventionIQ (v0.3.0): Independently verified minimum-cost physical intervention."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from actuglyph.domain import (
    AnswerOption,
    AnswerType,
    InterventionCandidate,
    InterventionOptimalityCertificate,
    MutationOperator,
    OptimalityStatus,
    QuestionContract,
    ReasoningMechanism,
    SolverDecision,
    World,
    to_jsonable,
)
from actuglyph.geometry import solve_action
from actuglyph.mutations.operators import apply_mutation
from actuglyph.render import render_public_png
from actuglyph.verifier import build_certificate, check_agreement, verify_action, verify_certificate
from actuglyph.worlds import generate_battery_bay


def solve_minimum_intervention(
    base_world: World,
    candidates: Tuple[InterventionCandidate, ...],
) -> Tuple[InterventionOptimalityCertificate, Optional[World]]:
    """Find minimum-cost independently verified feasible intervention over finite domain D.

    Algorithm:
    1. Sort candidates by ascending declared cost.
    2. Evaluate each candidate with both primary solver & independent verifier.
    3. If a strictly cheaper candidate returns UNKNOWN/INVALID/disagreement, finite-domain
       optimality CANNOT be proven -> OptimalityStatus.BEST_KNOWN_UNPROVEN (if a pricier
       feasible candidate exists) or OptimalityStatus.UNKNOWN.
    4. Once a feasible cost C* is found and all cheaper candidates are conclusively BLOCKED,
       check all remaining candidates with cost == C* to capture exact equal-cost ties.
    """
    action_id = base_world.goal_action_id or base_world.allowed_actions[0].id
    ordered = sorted(candidates, key=lambda c: (c.cost, c.candidate_id))

    lower_results: List[Dict[str, Any]] = []
    unresolved_cheaper = False
    best_cost: Optional[float] = None
    best_ids: List[str] = []
    best_world: Optional[World] = None
    best_cert = None

    for cand in ordered:
        if best_cost is not None and cand.cost > best_cost + 1e-9:
            break

        mut_world, _, _ = apply_mutation(base_world, cand.operator, cand.parameters)
        p_res = solve_action(mut_world, action_id)
        i_res = verify_action(mut_world, action_id)
        agreed, msg, _ = check_agreement(p_res, i_res, world=mut_world, action_id=action_id)

        if not agreed:
            lower_results.append({"candidate_id": cand.candidate_id, "cost": cand.cost, "decision": "UNKNOWN", "reason": msg})
            if best_cost is None:
                unresolved_cheaper = True
            continue

        if p_res.decision == SolverDecision.BLOCKED:
            lower_results.append(
                {
                    "candidate_id": cand.candidate_id,
                    "cost": cand.cost,
                    "decision": "BLOCKED",
                    "signed_margin_mm": i_res.witness.signed_margin_mm if i_res.witness else None,
                }
            )
            continue

        # Independently verified FEASIBLE!
        if best_cost is None:
            best_cost = cand.cost
            best_ids = [cand.candidate_id]
            best_world = mut_world
            dummy_q = QuestionContract(
                question_id=f"iq-q-{base_world.world_id}",
                mechanism=ReasoningMechanism.MINIMUM_INTERVENTION,
                prompt_text="Minimum-cost feasible intervention check",
                answer_type=AnswerType.CHOICE,
            )
            best_cert = build_certificate(mut_world, dummy_q, cand.candidate_id, action_id, p_res, i_res)
            assert verify_certificate(mut_world, dummy_q, best_cert).passed
        elif abs(cand.cost - best_cost) <= 1e-9:
            best_ids.append(cand.candidate_id)

    if best_cost is None:
        status = OptimalityStatus.UNKNOWN if unresolved_cheaper else OptimalityStatus.INFEASIBLE
        cert = InterventionOptimalityCertificate(
            base_world_id=base_world.world_id,
            base_scene_hash=base_world.canonical_hash(),
            optimality_status=status,
            lower_cost_candidate_results=tuple(lower_results),
            enumerated_candidate_ids=tuple(c.candidate_id for c in ordered),
        ).with_hash()
        return cert, None

    if unresolved_cheaper:
        status = OptimalityStatus.BEST_KNOWN_UNPROVEN
    elif len(best_ids) > 1:
        status = OptimalityStatus.PROVEN_TIED_OPTIMAL
    else:
        status = OptimalityStatus.PROVEN_OPTIMAL

    cert = InterventionOptimalityCertificate(
        base_world_id=base_world.world_id,
        base_scene_hash=base_world.canonical_hash(),
        optimality_status=status,
        selected_candidate_id=best_ids[0],
        selected_cost=best_cost,
        resulting_world_hash=best_world.canonical_hash() if best_world else None,
        equal_cost_alternatives=tuple(best_ids),
        lower_cost_candidate_results=tuple(lower_results),
        enumerated_candidate_ids=tuple(c.candidate_id for c in ordered),
        feasibility_certificate=best_cert,
    ).with_hash()
    return cert, best_world


def build_intervention_iq_case(
    seed: int = 42,
    out_dir: Optional[Path] = None,
    allow_tie: bool = False,
) -> Dict[str, Any]:
    """Generate a blocked battery bay with 4 permitted interventions and prove minimum-cost optimality."""
    # Start with a genuinely blocked battery bay (-6 mm margin per side -> needs +6+ mm per side or +12+ mm on one side)
    base_world, _ = generate_battery_bay(seed=seed, target_margin_mm=-6.0, palette_index=0, structural_variant=0)

    candidates = (
        InterventionCandidate(
            candidate_id="A",
            label="Shift Wall L outward by 3 mm (cost: 1)",
            operator=MutationOperator.SHIFT_BLOCKER,
            parameters={"component_id": "left_wall", "dx_mm": -3.0, "dy_mm": 0.0},
            cost=1.0,
        ),
        InterventionCandidate(
            candidate_id="B",
            label="Widen both walls by 4 mm each (cost: 2)",
            operator=MutationOperator.RESIZE_OPENING,
            parameters={"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 4.0},
            cost=2.0,
        ),
        InterventionCandidate(
            candidate_id="C",
            label="Widen both walls by 9 mm each (cost: 3)",
            operator=MutationOperator.RESIZE_OPENING,
            parameters={"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 9.0},
            cost=3.0,
        ),
        InterventionCandidate(
            candidate_id="D",
            label="Widen both walls by 16 mm each (cost: 3)" if allow_tie else "Widen both walls by 16 mm each (cost: 5)",
            operator=MutationOperator.RESIZE_OPENING,
            parameters={"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 16.0},
            cost=3.0 if allow_tie else 5.0,
        ),
    )

    cert, res_world = solve_minimum_intervention(base_world, candidates)
    question = QuestionContract(
        question_id=f"ag-q-iq-{seed}",
        mechanism=ReasoningMechanism.MINIMUM_INTERVENTION,
        prompt_text=(
            "The rigid Battery is currently blocked from moving straight upward with >= 2 mm clearance. "
            "Which permitted modification enables extraction at the lowest declared cost?"
        ),
        answer_type=AnswerType.CHOICE,
        options=tuple(AnswerOption(id=c.candidate_id, text=c.label) for c in candidates),
        required_evidence_ids=("target", "left_wall", "right_wall"),
    )

    artifacts: Dict[str, str] = {}
    if out_dir is not None:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        artifacts["base_image_sha256"] = render_public_png(base_world, question, out_dir / f"iq_base_s{seed}.png")
        if res_world is not None:
            artifacts["resolved_image_sha256"] = render_public_png(res_world, question, out_dir / f"iq_resolved_s{seed}.png")

    payload = {
        "seed": seed,
        "question": question.prompt_text,
        "options": [to_jsonable(o) for o in question.options],
        "certificate": to_jsonable(cert),
        "artifacts": artifacts,
    }
    if out_dir is not None:
        (out_dir / f"intervention_iq_s{seed}.json").write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return payload
