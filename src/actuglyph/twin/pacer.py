"""PACER — Proof-Constrained Adaptive Counterexample and Evidence Reduction (Novelty Reconstruction Directive).

Reuses ActuGlyph's existing dual-solver verification, Physics Mutation Testing, CounterForge,
SceneDNA 2.0, InteractionProof, Boundary Intelligence, Research Capsule 2.0, and BlindShield
without duplicating core physics engines.

Scope & Honesty Guarantees:
- Never claims world-first status or global optimality; reduction minimality is strictly local
  relative to the explored operator set.
- Separates deterministic fixture algorithm validation from live multimodal inference evidence.
- Keeps physically distinct but visually ambiguous cases explicitly outside deterministic evaluation.
- Never infers hidden model cognition from observed behavioral failure signatures.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

from actuglyph import __version__
from actuglyph.domain import (
    AnswerOption,
    AnswerType,
    MutationOperator,
    PublicTaskRecord,
    QuestionContract,
    SolverDecision,
    World,
    to_jsonable,
)

if TYPE_CHECKING:
    from actuglyph.evaluation.adapters import ModelAdapter
from actuglyph.evidence import validate_visual_evidence
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.render import render_public_png
from actuglyph.twin.blindshield_and_compositional import (
    audit_serialized_outbound_payload,
    project_public_blind_task,
)
from actuglyph.twin.boundary_and_capsule import (
    discover_decision_boundary,
    export_research_capsule,
    verify_research_capsule,
)
from actuglyph.twin.mechanism_grammar import prove_mechanism_interaction
from actuglyph.twin.physical_intelligence_v2 import (
    compute_proof_delta,
    verify_provenance_integrity,
)
from actuglyph.twin.scene_dna import compute_scene_dna
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY


def _canonical_sha256(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _image_pixel_delta(img_a: Path, img_b: Path) -> Dict[str, Any]:
    arr_a = np.asarray(Image.open(img_a).convert("RGB"), dtype=np.int16)
    arr_b = np.asarray(Image.open(img_b).convert("RGB"), dtype=np.int16)
    if arr_a.shape != arr_b.shape:
        return {"same_shape": False, "changed_pixel_fraction": 1.0, "mean_abs_diff": 255.0}
    diff = np.abs(arr_a - arr_b)
    changed = np.any(diff > 2, axis=-1)
    return {
        "same_shape": True,
        "changed_pixel_fraction": round(float(np.mean(changed)), 6),
        "mean_abs_diff": round(float(np.mean(diff)), 4),
    }


def _expected_option_id(question: QuestionContract, decision: SolverDecision) -> str:
    target_txt = "yes" if decision == SolverDecision.FEASIBLE else "no"
    return next((o.id for o in question.options if o.text.strip().lower() == target_txt), question.options[0].id)


def _dual_verify_world(world: World) -> Dict[str, Any]:
    aid = world.goal_action_id or world.allowed_actions[0].id
    p = solve_action(world, aid)
    i = verify_action(world, aid)
    agreed, msg, _ = check_agreement(p, i, world=world, action_id=aid)
    margin = i.witness.signed_margin_mm if i.witness else None
    return {
        "action_id": aid,
        "agreed": agreed,
        "decision": p.decision.value if agreed else "UNRESOLVED",
        "primary_decision": p.decision.value,
        "independent_decision": i.decision.value,
        "signed_margin_mm": margin,
        "geometry_hash": world.geometry_hash(),
        "scene_dna": compute_scene_dna(world)["scene_dna"],
        "note": msg,
    }


def discover_physical_visual_double_boundary(
    *,
    template: str = "battery_bay",
    seed: int = 42,
    lo_margin_mm: float = -10.0,
    hi_margin_mm: float = 10.0,
    min_changed_pixel_fraction: float = 0.001,
    adapter: Optional[ModelAdapter] = None,
) -> Dict[str, Any]:
    """PACER Sec 3: Jointly search for verified physical boundary + visual distinguishability + model decision failure.

    Explicitly separates physically distinct & visually distinguishable pairs (`PHYSICALLY_AND_VISUALLY_VERIFIED`)
    from physically distinct but visually ambiguous pairs (`VISUALLY_AMBIGUOUS_EXCLUDED`).
    """
    if template not in TEMPLATE_REGISTRY or template == "service_assembly":
        raise ValueError(f"Template '{template}' not supported for continuous double-boundary search")

    phys_boundary = discover_decision_boundary(
        template=template, seed=seed, lo_margin_mm=lo_margin_mm, hi_margin_mm=hi_margin_mm
    )
    gen = TEMPLATE_REGISTRY[template]
    interval = phys_boundary.get("bracket_interval_mm")
    boundary_found = bool(phys_boundary.get("bracketed") and interval and len(interval) == 2)
    b_lo = float(interval[0]) if boundary_found else -1.0
    b_hi = float(interval[1]) if boundary_found else 1.0

    pair_results: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for label, m_block, m_clear in (
            ("tight_physical_bracket", b_lo, b_hi),
            ("visual_separated_pair", b_lo - 3.0, b_hi + 3.0),
        ):
            w_b, q_b = gen(seed, target_margin_mm=m_block)
            w_c, q_c = gen(seed, target_margin_mm=m_clear)
            vb, vc = _dual_verify_world(w_b), _dual_verify_world(w_c)
            p_b = td_path / f"{label}_b.png"
            p_c = td_path / f"{label}_c.png"
            sha_b = render_public_png(w_b, q_b, p_b)
            sha_c = render_public_png(w_c, q_c, p_c)
            vis_b = validate_visual_evidence(w_b, q_b, p_b, signed_margin_mm=vb["signed_margin_mm"])
            vis_c = validate_visual_evidence(w_c, q_c, p_c, signed_margin_mm=vc["signed_margin_mm"])
            px = _image_pixel_delta(p_b, p_c)

            phys_flip = vb["agreed"] and vc["agreed"] and (vb["decision"] != vc["decision"])
            vis_ok = bool(vis_b.passed and vis_c.passed and px["changed_pixel_fraction"] >= min_changed_pixel_fraction)
            if not phys_flip:
                classification = "PHYSICAL_BOUNDARY_UNRESOLVED"
            elif vis_ok:
                classification = "PHYSICALLY_AND_VISUALLY_VERIFIED"
            else:
                classification = "VISUALLY_AMBIGUOUS_EXCLUDED"

            model_eval: Dict[str, Any] = {"status": "MODEL_NOT_EVALUATED_OFFLINE"}
            if adapter is not None and classification == "PHYSICALLY_AND_VISUALLY_VERIFIED":
                pub_b = PublicTaskRecord(
                    task_id=f"pacer-db-{label}-b",
                    mechanism=w_b.mechanism,
                    question=q_b.prompt_text,
                    answer_type=AnswerType.CHOICE,
                    options=q_b.options,
                    image_relpath=p_b.name,
                    image_sha256=sha_b,
                )
                pub_c = PublicTaskRecord(
                    task_id=f"pacer-db-{label}-c",
                    mechanism=w_c.mechanism,
                    question=q_c.prompt_text,
                    answer_type=AnswerType.CHOICE,
                    options=q_c.options,
                    image_relpath=p_c.name,
                    image_sha256=sha_c,
                )
                # Always enforce BlindShield via ModelAdapter.prepare_public_payload
                adapter.prepare_public_payload(pub_b, p_b)
                adapter.prepare_public_payload(pub_c, p_c)
                rb = adapter.evaluate(pub_b, p_b)
                rc = adapter.evaluate(pub_c, p_c)
                ref_b = _expected_option_id(q_b, SolverDecision(vb["decision"]))
                ref_c = _expected_option_id(q_c, SolverDecision(vc["decision"]))
                model_eval = {
                    "status": "DETERMINISTIC_FIXTURE" if adapter.is_mock else "LIVE_MODEL_EVALUATED",
                    "model_id": adapter.model_id,
                    "blocked_correct": rb.parsed_answer == ref_b,
                    "clear_correct": rc.parsed_answer == ref_c,
                    "pair_decision_failure": (rb.parsed_answer != ref_b) or (rc.parsed_answer != ref_c),
                }

            pair_results.append({
                "pair_label": label,
                "margins_mm": [round(m_block, 3), round(m_clear, 3)],
                "physical_decisions": [vb["decision"], vc["decision"]],
                "physical_outcome_flipped": phys_flip,
                "visual_evidence_passed": [vis_b.passed, vis_c.passed],
                "pixel_delta": px,
                "classification": classification,
                "eligible_for_deterministic_evaluation": classification == "PHYSICALLY_AND_VISUALLY_VERIFIED",
                "model_evaluation": model_eval,
            })

    return {
        "method": "PACER_PHYSICAL_VISUAL_DOUBLE_BOUNDARY",
        "template": template,
        "seed": seed,
        "physical_boundary": {
            "bracket_lo_mm": b_lo,
            "bracket_hi_mm": b_hi,
            "boundary_found": boundary_found,
        },
        "observation_model_scope": "Evaluates rendered 2D canonical PNG pixel delta + VisionGuard geometry visibility on finite sampled pairs; does NOT claim universal human visual answerability.",
        "pairs": pair_results,
        "excluded_visually_ambiguous_count": sum(1 for p in pair_results if p["classification"] == "VISUALLY_AMBIGUOUS_EXCLUDED"),
    }


def generate_certified_intervention_family(
    *,
    template: str = "battery_bay",
    seed: int = 42,
    base_margin_mm: float = 6.0,
    adapter: Optional[ModelAdapter] = None,
) -> Dict[str, Any]:
    """PACER Sec 4: Matched physical-vs-cosmetic certified intervention family + behavioral signature."""
    if template not in TEMPLATE_REGISTRY or template == "service_assembly":
        raise ValueError(f"Template '{template}' not supported for intervention family")
    gen = TEMPLATE_REGISTRY[template]
    w_base, q_base = gen(seed, target_margin_mm=base_margin_mm)

    if template == "battery_bay":
        phys_op = MutationOperator.RESIZE_OPENING
        phys_params = {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": -12.0}
    elif template == "motor_cradle":
        phys_op = MutationOperator.RESIZE_OPENING
        phys_params = {"left_id": "bottom_stop", "right_id": "top_stop", "axis": "y", "delta_each_mm": -12.0}
    else:
        phys_op = MutationOperator.CHANGE_TOOL_DIMENSIONS
        phys_params = {"component_id": "wrench", "delta_length_mm": 18.0}

    w_phys, _, _ = apply_mutation(w_base, phys_op, phys_params)
    w_cosm, _, _ = apply_mutation(w_base, MutationOperator.RECOLOR, {"palette_index": 2})
    w_comp, _, _ = apply_mutation(w_phys, MutationOperator.RECOLOR, {"palette_index": 3})

    delta_phys = compute_proof_delta(w_base, w_phys)
    delta_cosm = compute_proof_delta(w_base, w_cosm)
    delta_comp = compute_proof_delta(w_base, w_comp)

    members: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for kind, world_obj in (
            ("base", w_base),
            ("physical_intervention", w_phys),
            ("cosmetic_intervention", w_cosm),
            ("composed_physical_plus_cosmetic", w_comp),
        ):
            ver = _dual_verify_world(world_obj)
            img_p = td_path / f"{kind}.png"
            img_sha = render_public_png(world_obj, q_base, img_p)
            vis = validate_visual_evidence(world_obj, q_base, img_p, signed_margin_mm=ver["signed_margin_mm"])
            ref_ans = _expected_option_id(q_base, SolverDecision(ver["decision"]))
            pub_proj = project_public_blind_task({
                "task_id": f"pacer-fam-{template}-{seed}-{kind}",
                "question": q_base.prompt_text,
                "answer_options": [{"id": o.id, "text": o.text} for o in q_base.options],
                "image_ref": img_p.name,
                "observation_protocol": "pacer_intervention_family",
            })
            assert audit_serialized_outbound_payload(pub_proj)["clean"]
            resp_rec: Dict[str, Any] = {"status": "NOT_EVALUATED"}
            if adapter is not None:
                pub_rec = PublicTaskRecord(
                    task_id=pub_proj["public_task_id"],
                    mechanism=world_obj.mechanism,
                    question=q_base.prompt_text,
                    answer_type=AnswerType.CHOICE,
                    options=q_base.options,
                    image_relpath=img_p.name,
                    image_sha256=img_sha,
                )
                adapter.prepare_public_payload(pub_rec, img_p)
                r = adapter.evaluate(pub_rec, img_p)
                resp_rec = {
                    "status": "DETERMINISTIC_FIXTURE" if adapter.is_mock else "LIVE_MODEL_EVALUATED",
                    "model_id": adapter.model_id,
                    "parsed_answer": r.parsed_answer,
                    "reference_answer": ref_ans,
                    "is_correct": r.parsed_answer == ref_ans,
                }
            members.append({
                "member_kind": kind,
                "public_task_id": pub_proj["public_task_id"],
                "decision": ver["decision"],
                "reference_answer": ref_ans,
                "geometry_hash": ver["geometry_hash"],
                "scene_dna": ver["scene_dna"],
                "visual_answerable": vis.passed,
                "image_sha256": img_sha[:16],
                "model_response": resp_rec,
            })

    # Compute purely behavioral failure signature (never inferring hidden cognition)
    signature = "NOT_EVALUATED"
    if adapter is not None:
        by_k = {m["member_kind"]: m["model_response"]["is_correct"] for m in members}
        if by_k["base"] and not by_k["physical_intervention"] and by_k["cosmetic_intervention"]:
            signature = "PHYSICAL_FLIP_MISSED_COSMETIC_INVARIANT"
        elif by_k["base"] and not by_k["cosmetic_intervention"]:
            signature = "COSMETIC_PERTURBATION_FLIPPED_RESPONSE"
        elif not by_k["base"] and not by_k["physical_intervention"]:
            signature = "CONSTANT_OR_INCORRECT_ACROSS_INTERVENTIONS"
        elif all(by_k.values()):
            signature = "ALL_FAMILY_MEMBERS_CORRECT"
        else:
            signature = "MIXED_BEHAVIORAL_RESPONSE_PATTERN"

    return {
        "method": "PACER_CERTIFIED_INTERVENTION_FAMILY",
        "template": template,
        "seed": seed,
        "physical_flips_reference": delta_phys["decision_flipped"],
        "cosmetic_preserves_reference_and_geometry": delta_cosm["cosmetic_preserves_proof"],
        "composed_matches_physical_outcome": delta_comp["world_b"]["decision"] == delta_phys["world_b"]["decision"],
        "all_visually_answerable": all(m["visual_answerable"] for m in members),
        "behavioral_failure_signature": signature,
        "cognition_disclaimer": "Behavioral signature reflects observed input-output responses only; does not infer internal model cognition.",
        "members": members,
    }


def run_proof_constrained_reduction(
    *,
    world: World,
    question: QuestionContract,
    adapter: "ModelAdapter",
    work_dir: Path,
    repeats: int = 2,
) -> Dict[str, Any]:
    """PACER Sec 5: Proof-constrained CounterForge reduction preserving ground truth, visual validity & InteractionProof."""
    from actuglyph.diagnostics.counterforge import world_complexity

    work_dir.mkdir(parents=True, exist_ok=True)
    orig_ver = _dual_verify_world(world)
    orig_ip = prove_mechanism_interaction(world)
    require_interaction = orig_ip["classification"] == "INTERACTION_PROVEN"
    ref_ans = _expected_option_id(question, SolverDecision(orig_ver["decision"]))
    orig_comp = world_complexity(world)

    base_img = work_dir / "pacer_orig.png"
    base_sha = render_public_png(world, question, base_img)

    def _eval_repeat(w_cur: World, img_p: Path, img_sha: str) -> Tuple[bool, List[bool]]:
        pub = PublicTaskRecord(
            task_id=f"pacer-red-{w_cur.world_id}",
            mechanism=w_cur.mechanism,
            question=question.prompt_text,
            answer_type=AnswerType.CHOICE,
            options=question.options,
            image_relpath=img_p.name,
            image_sha256=img_sha,
        )
        adapter.prepare_public_payload(pub, img_p)
        outs = []
        for _ in range(repeats):
            r = adapter.evaluate(pub, img_p)
            outs.append((not r.transport_error) and (not r.parse_error) and (r.parsed_answer == ref_ans))
        return (all(not o for o in outs), outs)

    init_failed, init_outs = _eval_repeat(world, base_img, base_sha)
    if not init_failed:
        return {
            "reduced": False,
            "reason": "initial_failure_not_repeatable",
            "original_complexity": list(orig_comp),
            "reduced_complexity": list(orig_comp),
            "repeatability_outcomes": init_outs,
            "accepted_steps": [],
            "rejected_steps": [],
            "minimality_scope": "LOCAL_MINIMALITY_RELATIVE_TO_EXPLORED_OPERATORS",
        }

    best_world = world
    best_comp = orig_comp
    accepted_steps: List[Dict[str, Any]] = []
    rejected_steps: List[Dict[str, Any]] = []
    req_ids = set(question.required_evidence_ids)

    ops = [f"remove_component:{c.id}" for c in best_world.components if c.id not in req_ids and c.role != "target"]
    if best_world.camera.grid_visible:
        ops.append("disable_grid")

    for idx, op in enumerate(ops, start=1):
        if op.startswith("remove_component:"):
            cid = op.split(":", 1)[1]
            cand = best_world.with_updates(
                world_id=f"{best_world.world_id}-pr{idx}",
                components=tuple(c for c in best_world.components if c.id != cid),
            )
        else:
            cand = best_world.with_updates(
                world_id=f"{best_world.world_id}-pr{idx}",
                camera=best_world.camera.with_updates(grid_visible=False),
            )

        cand_comp = world_complexity(cand)
        if not (cand_comp < best_comp):
            rejected_steps.append({"step": idx, "op": op, "reason": "did_not_reduce_complexity"})
            continue

        c_ver = _dual_verify_world(cand)
        if not c_ver["agreed"] or c_ver["decision"] != orig_ver["decision"]:
            rejected_steps.append({"step": idx, "op": op, "reason": "physical_truth_changed_or_unresolved"})
            continue

        if require_interaction:
            c_ip = prove_mechanism_interaction(cand)
            if c_ip["classification"] != "INTERACTION_PROVEN":
                rejected_steps.append({"step": idx, "op": op, "reason": "mechanism_interaction_broken"})
                continue

        c_img = work_dir / f"pacer_step_{idx}.png"
        c_sha = render_public_png(cand, question, c_img)
        c_vis = validate_visual_evidence(cand, question, c_img, signed_margin_mm=c_ver["signed_margin_mm"])
        if not c_vis.passed:
            rejected_steps.append({"step": idx, "op": op, "reason": "visual_answerability_failed"})
            continue

        still_fails, outs = _eval_repeat(cand, c_img, c_sha)
        if not still_fails:
            rejected_steps.append({"step": idx, "op": op, "reason": "model_failure_disappeared", "outcomes": outs})
            continue

        best_world = cand
        best_comp = cand_comp
        accepted_steps.append({
            "step": idx,
            "op": op,
            "complexity": list(cand_comp),
            "geometry_hash": c_ver["geometry_hash"],
            "repeatability_outcomes": outs,
        })

    return {
        "reduced": best_comp < orig_comp,
        "model_id": adapter.model_id,
        "evidence_tier": "DETERMINISTIC_FIXTURE" if adapter.is_mock else "LIVE_MODEL_EVALUATED",
        "original_world_id": world.world_id,
        "reduced_world_id": best_world.world_id,
        "original_geometry_hash": orig_ver["geometry_hash"],
        "reduced_geometry_hash": best_world.geometry_hash(),
        "original_complexity": list(orig_comp),
        "reduced_complexity": list(best_comp),
        "interaction_preservation_required": require_interaction,
        "repeatability_outcomes": init_outs,
        "accepted_steps": accepted_steps,
        "rejected_steps": rejected_steps,
        "minimality_scope": "LOCAL_MINIMALITY_RELATIVE_TO_EXPLORED_OPERATORS",
    }


def run_pacer_adaptive_search(*, budget: int = 12, adapter: Optional[ModelAdapter] = None) -> Dict[str, Any]:
    """PACER Sec 6: Matched-budget comparison of Uniform Random vs Static Boundary vs PACER Adaptive Search."""
    if budget < 4 or budget > 36:
        raise ValueError("budget must be in [4, 36]")
    from actuglyph.evaluation.adapters import MockVisionAdapter

    eval_adapter = adapter or MockVisionAdapter(mode="always_A")
    evidence_tier = "DETERMINISTIC_FIXTURE_ALGORITHM_VALIDATION" if eval_adapter.is_mock else "LIVE_MODEL_EVALUATED"

    # Candidate pool split into DISCOVERY (seeds 100..119) and CONFIRMATION (seeds 200..207)
    templates = ("battery_bay", "motor_cradle", "tool_station")
    margins = (-10.0, -4.0, -1.5, 1.5, 4.0, 10.0)

    def _eval_candidate(tpl: str, seed: int, margin: float, partition: str) -> Dict[str, Any]:
        w, q = TEMPLATE_REGISTRY[tpl](seed, target_margin_mm=margin)
        ver = _dual_verify_world(w)
        ref = _expected_option_id(q, SolverDecision(ver["decision"]))
        pub = PublicTaskRecord(
            task_id=f"pacer-as-{partition}-{tpl}-{seed}-{margin}",
            mechanism=w.mechanism,
            question=q.prompt_text,
            answer_type=AnswerType.CHOICE,
            options=q.options,
            image_relpath="inline.png",
            image_sha256="0" * 64,
        )
        eval_adapter.prepare_public_payload(pub, None, text_only=True)
        resp = eval_adapter.evaluate(pub, None, text_only=True)
        failed = (resp.parsed_answer != ref)
        return {
            "partition": partition,
            "template": tpl,
            "seed": seed,
            "margin_mm": margin,
            "scene_dna": ver["scene_dna"],
            "decision": ver["decision"],
            "failed": failed,
            "failure_sig": f"{tpl}:{ver['decision']}:{'near' if abs(margin) <= 2.0 else 'far'}" if failed else None,
        }

    # 1. Uniform Random (deterministic PRNG order)
    import random

    rng = random.Random(20261203)
    pool = [(t, 100 + i, m) for i, t in enumerate(templates * 4) for m in margins]
    rng.shuffle(pool)
    unif_trials = [_eval_candidate(t, s, m, "DISCOVERY") for t, s, m in pool[:budget]]

    # 2. Static Physical Boundary (fixed tight margins +/-1.5mm across templates)
    static_pool = [(templates[i % 3], 120 + i, -1.5 if i % 2 == 0 else 1.5) for i in range(budget)]
    static_trials = [_eval_candidate(t, s, m, "DISCOVERY") for t, s, m in static_pool]

    # 3. PACER Adaptive Diagnostic Search (scores by SceneDNA novelty + boundary proximity + unseen failure signature)
    seen_dnas: set[str] = set()
    seen_sigs: set[str] = set()
    pacer_trials: List[Dict[str, Any]] = []
    candidates = [(t, 140 + i, m) for i in range(6) for t in templates for m in (-4.0, -1.5, 1.5, 4.0)]
    for _ in range(budget):
        best_score = -1.0
        best_cand = candidates[0]
        for cand in candidates:
            t, s, m = cand
            w_tmp, _ = TEMPLATE_REGISTRY[t](s, target_margin_mm=m)
            dna = compute_scene_dna(w_tmp)["scene_dna"]
            novelty = 1.0 if dna not in seen_dnas else 0.1
            boundary_prox = 1.0 / (1.0 + abs(m))
            sig_bonus = 0.5 if f"{t}:BLOCKED:near" not in seen_sigs or f"{t}:FEASIBLE:near" not in seen_sigs else 0.1
            score = novelty + boundary_prox + sig_bonus
            if score > best_score:
                best_score = score
                best_cand = cand
        candidates.remove(best_cand)
        tr = _eval_candidate(*best_cand, "DISCOVERY")
        seen_dnas.add(tr["scene_dna"])
        if tr["failure_sig"]:
            seen_sigs.add(tr["failure_sig"])
        pacer_trials.append(tr)

    # Held-out CONFIRMATION partition (disjoint seeds 200..205)
    conf_trials = [_eval_candidate(templates[i % 3], 200 + i, -1.5 if i % 2 == 0 else 1.5, "CONFIRMATION") for i in range(6)]

    def _summarize(trials: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "attempted_requests": len(trials),
            "unique_scene_dnas": len({t["scene_dna"] for t in trials}),
            "total_failures": sum(1 for t in trials if t["failed"]),
            "unique_failure_signatures": len({t["failure_sig"] for t in trials if t["failure_sig"]}),
        }

    return {
        "method": "PACER_ADAPTIVE_DIAGNOSTIC_SEARCH",
        "evidence_tier": evidence_tier,
        "model_id": eval_adapter.model_id,
        "matched_request_budget": budget,
        "discovery_confirmation_isolated": True,
        "strategies": {
            "uniform_random": _summarize(unif_trials),
            "static_physical_boundary": _summarize(static_trials),
            "pacer_adaptive": _summarize(pacer_trials),
        },
        "held_out_confirmation": _summarize(conf_trials),
        "scientific_caveat": (
            "Deterministic fixture validation verifies algorithmic selection & deduplication only; "
            "does NOT establish live VLM superiority."
            if eval_adapter.is_mock
            else "Live multimodal evaluation under declared request budget."
        ),
    }


OBSERVABLE_BEHAVIORAL_HYPOTHESES: Dict[str, Dict[str, Any]] = {
    "H1_CLEARANCE_INSENSITIVITY": {
        "description": "Model output fails to change when physical clearance flips reference feasibility.",
        "discriminating_intervention": "physical_intervention",
        "expected_pattern": "base=correct, physical_intervention=incorrect, cosmetic_intervention=correct",
        "cognition_disclaimer": "Describes observable input-output pattern only; does not infer internal cognition.",
    },
    "H2_APPEARANCE_SENSITIVITY": {
        "description": "Model output flips under geometry-preserving cosmetic recolor.",
        "discriminating_intervention": "cosmetic_intervention",
        "expected_pattern": "base=correct, cosmetic_intervention=incorrect",
        "cognition_disclaimer": "Describes observable input-output pattern only; does not infer internal cognition.",
    },
    "H3_DEPENDENCY_NEGLECT": {
        "description": "Model ignores attachment/fastener interlock prerequisites in composed mechanisms.",
        "discriminating_intervention": "composed_dependency_ablation",
        "expected_pattern": "direct_extraction_blocked_but_model_predicts_feasible",
        "cognition_disclaimer": "Describes observable input-output pattern only; does not infer internal cognition.",
    },
    "H4_OBSERVATION_OVERCONFIDENCE": {
        "description": "Model commits to a definite answer when public observations are pixel-identical across opposing worlds.",
        "discriminating_intervention": "ambiguous_view_control",
        "expected_pattern": "confident_answer_under_insufficient_observation",
        "cognition_disclaimer": "Describes observable input-output pattern only; does not infer internal cognition.",
    },
}


def evaluate_observation_sufficiency(
    *,
    world_a: World,
    world_b: Optional[World],
    question: QuestionContract,
    img_a: Path,
    img_b: Optional[Path] = None,
    signed_margin_a: Optional[float] = None,
    signed_margin_b: Optional[float] = None,
) -> Dict[str, Any]:
    """PACER 2.0 Sec 13: Explicit observation sufficiency contract separating heuristics from compatible-world certificates."""
    vis_a = validate_visual_evidence(world_a, question, img_a, signed_margin_mm=signed_margin_a)
    if world_b is None or img_b is None:
        status = "SUPPORTED_BY_OBSERVATION_HEURISTICS" if vis_a.passed else "INSUFFICIENT_EVIDENCE"
        return {
            "classification": status,
            "is_mathematical_certificate": False,
            "single_world_vision_guard_passed": vis_a.passed,
            "contract_scope": "Rendered 2D canonical PNG VisionGuard heuristic; does NOT certify human answerability.",
        }

    vis_b = validate_visual_evidence(world_b, question, img_b, signed_margin_mm=signed_margin_b)
    px = _image_pixel_delta(img_a, img_b)
    va, vb = _dual_verify_world(world_a), _dual_verify_world(world_b)
    same_geom = va["geometry_hash"] == vb["geometry_hash"]
    same_ans = va["decision"] == vb["decision"]

    if not same_ans and px["changed_pixel_fraction"] == 0.0:
        classification = "VISUALLY_AMBIGUOUS"
        reason = "Opposing physical reference answers produce pixel-identical public observations."
    elif same_geom and same_ans and px["changed_pixel_fraction"] > 0.0:
        classification = "CERTIFIED_WITHIN_DECLARED_WORLD_SET"
        reason = "Cosmetic-only difference: geometry_hash and physical reference answer are identical."
    elif not (vis_a.passed and vis_b.passed):
        classification = "INSUFFICIENT_EVIDENCE"
        reason = "One or more worlds failed VisionGuard relevant-region visibility checks."
    elif not same_ans and px["changed_pixel_fraction"] < 0.0005:
        classification = "VISUALLY_AMBIGUOUS"
        reason = "Opposing physical answers differ by fewer than 0.05% of rendered pixels."
    else:
        classification = "SUPPORTED_BY_OBSERVATION_HEURISTICS"
        reason = "Both worlds pass VisionGuard visibility and exhibit measurable rendered differences."

    return {
        "classification": classification,
        "is_mathematical_certificate": classification == "CERTIFIED_WITHIN_DECLARED_WORLD_SET",
        "reason": reason,
        "pixel_delta": px,
        "vision_guard_passed": [vis_a.passed, vis_b.passed],
        "physical_decisions": [va["decision"], vb["decision"]],
        "contract_scope": "Evaluates declared 2-world compatible set + rendered 2D PNG VisionGuard; never claims universal human answerability.",
    }


def run_pacer_ablation_study(*, budget: int = 12, adapter: Optional["ModelAdapter"] = None) -> Dict[str, Any]:
    """PACER 2.0 Sec 19 & 23: Fair matched-budget ablation comparing Full PACER vs No-Novelty vs Static Boundary vs Uniform Random."""
    from actuglyph.evaluation.adapters import MockVisionAdapter

    eval_adapter = adapter or MockVisionAdapter(mode="always_A")
    base = run_pacer_adaptive_search(budget=budget, adapter=eval_adapter)

    templates = ("battery_bay", "motor_cradle", "tool_station")
    candidates = [(t, 160 + i, m) for i in range(6) for t in templates for m in (-4.0, -1.5, 1.5, 4.0)]
    candidates_sorted = sorted(candidates, key=lambda x: (abs(x[2]), x[0], x[1]))[:budget]
    no_nov_dnas: set[str] = set()
    no_nov_sigs: set[str] = set()
    no_nov_fails = 0
    for t, s, m in candidates_sorted:
        w, q = TEMPLATE_REGISTRY[t](s, target_margin_mm=m)
        v = _dual_verify_world(w)
        ref = _expected_option_id(q, SolverDecision(v["decision"]))
        pub = PublicTaskRecord(
            task_id=f"pacer-abl-{t}-{s}-{m}",
            mechanism=w.mechanism,
            question=q.prompt_text,
            answer_type=AnswerType.CHOICE,
            options=q.options,
            image_relpath="inline.png",
            image_sha256="0" * 64,
        )
        eval_adapter.prepare_public_payload(pub, None, text_only=True)
        r = eval_adapter.evaluate(pub, None, text_only=True)
        no_nov_dnas.add(v["scene_dna"])
        if r.parsed_answer != ref:
            no_nov_fails += 1
            no_nov_sigs.add(f"{t}:{v['decision']}:{'near' if abs(m) <= 2.0 else 'far'}")

    return {
        "method": "PACER_2_0_ABLATION_STUDY",
        "evidence_tier": base["evidence_tier"],
        "matched_budget_per_variant": budget,
        "heuristic_acquisition_label": "HEURISTIC_NOVELTY_PLUS_BOUNDARY_ENTROPY_PROXY",
        "variants": {
            "full_pacer": base["strategies"]["pacer_adaptive"],
            "no_novelty_boundary_only": {
                "attempted_requests": budget,
                "unique_scene_dnas": len(no_nov_dnas),
                "total_failures": no_nov_fails,
                "unique_failure_signatures": len(no_nov_sigs),
            },
            "static_physical_boundary": base["strategies"]["static_physical_boundary"],
            "uniform_random": base["strategies"]["uniform_random"],
        },
        "scientific_caveat": base["scientific_caveat"],
    }


def export_pacer_failure_certificate(
    *,
    template: str = "battery_bay",
    seed: int = 42,
    base_margin_mm: float = 6.0,
    adapter: Optional["ModelAdapter"] = None,
) -> Dict[str, Any]:
    """PACER 2.0 Sec 29: Export layered Physical Failure Certificate 2.0 extending Research Capsule 2.0."""
    from actuglyph.evaluation.adapters import MockVisionAdapter

    eval_adapter = adapter or MockVisionAdapter(mode="always_A")
    capsule = export_research_capsule(template=template, seed=seed, target_margin_mm=base_margin_mm)
    double_b = discover_physical_visual_double_boundary(template=template, seed=seed, adapter=eval_adapter)
    family = generate_certified_intervention_family(template=template, seed=seed, base_margin_mm=base_margin_mm, adapter=eval_adapter)

    w_base, q_base = TEMPLATE_REGISTRY[template](seed, target_margin_mm=base_margin_mm)
    with tempfile.TemporaryDirectory() as td:
        reduction = run_proof_constrained_reduction(world=w_base, question=q_base, adapter=eval_adapter, work_dir=Path(td), repeats=2)

    search_summary = run_pacer_adaptive_search(budget=6, adapter=eval_adapter)
    ver_base = _dual_verify_world(w_base)

    body = {
        "certificate_type": "PACER_PHYSICAL_FAILURE_CERTIFICATE",
        "certificate_version": "2.0.0",
        "actuglyph_version": __version__,
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "evidence_tier": "DETERMINISTIC_FIXTURE" if eval_adapter.is_mock else "LIVE_MODEL_EVALUATED",
        "model_id": eval_adapter.model_id,
        "source_spec": {"template": template, "seed": seed, "base_margin_mm": base_margin_mm},
        "research_capsule_v2": capsule,
        "observation_validity_contract": double_b["observation_model_scope"],
        "double_boundary": double_b,
        "intervention_family": family,
        "failure_signature": family["behavioral_failure_signature"],
        "proof_constrained_reduction": reduction,
        "held_out_confirmation": search_summary["held_out_confirmation"],
        "provenance_links": {
            "task_record": {"task_id": family["members"][0]["public_task_id"], "geometry_hash": ver_base["geometry_hash"]},
            "response_record": {"task_id": family["members"][0]["public_task_id"], "model_id": eval_adapter.model_id},
            "certificate_record": {"geometry_hash": ver_base["geometry_hash"], "independent_verified": ver_base["agreed"]},
        },
        "authenticity_note": "Local SHA-256 verifies artifact integrity only; external provider cryptographic origin is not claimed.",
    }
    return {**body, "certificate_sha256": _canonical_sha256(body)}


def verify_pacer_failure_certificate(cert: Dict[str, Any]) -> Dict[str, Any]:
    """Standalone PACER 2.0 Layered Verifier returning 11 distinct evidence layers & rejecting forged labels/swapped models/swapped tasks."""
    errors: List[str] = []
    stored_sha = str(cert.get("certificate_sha256", ""))
    body = {k: v for k, v in cert.items() if k != "certificate_sha256"}
    hash_match = (stored_sha == _canonical_sha256(body))
    if not hash_match:
        errors.append("certificate_sha256 mismatch")

    cap_ver = verify_research_capsule(cert.get("research_capsule_v2") or {})
    phys_world_ok = bool(cap_ver.get("verified"))
    if not phys_world_ok:
        errors.append(f"Embedded Research Capsule 2.0 failed independent proof verification: {cap_ver.get('errors')}")

    links = cert.get("provenance_links") or {}
    prov = verify_provenance_integrity(
        task_record=links.get("task_record") or {},
        response_record=links.get("response_record") or {},
        certificate_record=links.get("certificate_record") or {},
    )
    if not prov["provenance_valid"]:
        errors.append(f"Cross-artifact provenance invalid: {prov['errors']}")

    top_model = str(cert.get("model_id", ""))
    resp_model = str((links.get("response_record") or {}).get("model_id", ""))
    model_id_ok = (not top_model) or (not resp_model) or (top_model == resp_model)
    if not model_id_ok:
        errors.append(f"Swapped model identifier: certificate='{top_model}' vs response='{resp_model}'")

    phys_ref_ok = True
    spec = cert.get("source_spec") or {}
    tpl = spec.get("template")
    if tpl in TEMPLATE_REGISTRY and tpl != "service_assembly":
        w, _ = TEMPLATE_REGISTRY[tpl](int(spec.get("seed", 42)), target_margin_mm=float(spec.get("base_margin_mm", 6.0)))
        ver = _dual_verify_world(w)
        claimed_base_dec = ((cert.get("intervention_family") or {}).get("members") or [{}])[0].get("decision")
        if claimed_base_dec and claimed_base_dec != ver["decision"]:
            phys_ref_ok = False
            errors.append(f"Forged intervention_family base decision: claimed={claimed_base_dec}, independently_verified={ver['decision']}")

    obs_ok = bool(cert.get("observation_validity_contract"))
    fam = cert.get("intervention_family") or {}
    int_ok = bool(fam.get("physical_flips_reference") and fam.get("cosmetic_preserves_reference_and_geometry"))
    red = cert.get("proof_constrained_reduction") or {}
    rep_ok = isinstance(red.get("repeatability_outcomes"), list)
    red_ok = red.get("minimality_scope") == "LOCAL_MINIMALITY_RELATIVE_TO_EXPLORED_OPERATORS"
    conf_ok = isinstance(cert.get("held_out_confirmation"), dict) and int((cert.get("held_out_confirmation") or {}).get("attempted_requests", 0)) > 0

    layers = {
        "A_physical_world_valid": phys_world_ok,
        "B_physical_reference_correct": phys_ref_ok,
        "C_observation_contract_valid": obs_ok,
        "D_intervention_family_valid": int_ok,
        "E_model_response_integrity": model_id_ok and bool(prov["provenance_valid"]),
        "F_model_response_provenance_tier": str(cert.get("evidence_tier", "UNKNOWN")),
        "G_repeatability_recorded": rep_ok,
        "H_reduction_invariants_scoped": red_ok,
        "I_confirmation_evidence_present": conf_ok,
        "J_artifact_hash_integrity": hash_match,
        "K_external_origin_authenticated": False,
    }

    return {
        "verified": len(errors) == 0,
        "hash_integrity_ok": hash_match,
        "independent_physical_proof_ok": phys_world_ok and phys_ref_ok,
        "provenance_integrity_ok": bool(prov["provenance_valid"]) and model_id_ok,
        "layers": layers,
        "errors": errors,
    }
