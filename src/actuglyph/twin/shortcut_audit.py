"""Shortcut & Visual-Necessity Audit + Two-Stage Physical IR Verifier (v1.5.0-rc.16).

Grounded in 2026 frontier VLM physical-reasoning diagnostics:
- GroundBench (NeurIPS 2026): factorized no-vision & opaque-identity controls to expose textual shortcuts
- Diagnosing Visual Ignorance (arXiv:2606.06890, 2026) & VLM Reality Check (CVPR 2026): minimal-edit
  counterfactuals vs. appearance invariance controls
- PhysVista (NeurIPS 2026, arXiv:2610.00559): 3-stage Perception -> Reasoning -> Assessment decomposition
- Sketch-to-Multibody-IR (arXiv:2611.41871, Nov 2026): intermediate physical representation verification
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

from actuglyph.domain import MutationOperator, SolverDecision, to_jsonable
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY

LEAKAGE_KEYWORDS = ("feasible", "blocked", "collision", "clear", "pass", "fail", "tight", "wide")


def audit_dataset_shortcut_resistance(dataset_dir: Path) -> Dict[str, Any]:
    """Audit a benchmark cohort for text-only language shortcuts, option-length bias, and label balance."""
    pub_path = dataset_dir / "public" / "tasks.jsonl"
    priv_path = dataset_dir / "private" / "tasks.jsonl"
    if not pub_path.exists() or not priv_path.exists():
        pub_path = dataset_dir / "public_tasks.jsonl"
        priv_path = dataset_dir / "private_records.jsonl"
    if not pub_path.exists() or not priv_path.exists():
        return {"available": False, "dataset": dataset_dir.name, "error": "Missing public/private task files"}

    pub_rows = [json.loads(line) for line in pub_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    priv_map: Dict[str, Dict[str, Any]] = {}
    for line in priv_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        key = rec.get("task_id") or rec.get("public_task_id")
        if key:
            priv_map[str(key)] = rec

    answers: Counter[str] = Counter()
    prompt_to_answers: Dict[str, set[str]] = {}
    prompt_answer_counts: Dict[str, Counter[str]] = {}
    keyword_hits = 0
    option_len_correct = 0
    matched = 0

    for pub in pub_rows:
        tid = pub.get("task_id") or pub.get("public_task_id")
        priv = priv_map.get(str(tid)) if tid else None
        if not priv:
            continue
        matched += 1
        opts = pub.get("answer_options") or pub.get("options") or []
        ans = str(priv.get("reference_answer") or "")
        if not ans and priv.get("verified_decision"):
            target_txt = "yes" if str(priv["verified_decision"]).upper() == "FEASIBLE" else "no"
            ans = next((str(o.get("id", "")) for o in opts if str(o.get("text", "")).strip().lower() == target_txt), str(priv["verified_decision"]))
        answers[ans] += 1
        q_norm = re.sub(r"\s+", " ", str(pub.get("question", "")).strip().lower())
        prompt_to_answers.setdefault(q_norm, set()).add(ans)
        prompt_answer_counts.setdefault(q_norm, Counter())[ans] += 1

        tid_lower = str(tid).lower()
        if any(k in tid_lower for k in LEAKAGE_KEYWORDS):
            keyword_hits += 1

        if opts:
            longest = max(opts, key=lambda o: len(str(o.get("text", ""))))
            if str(longest.get("id", "")) == ans:
                option_len_correct += 1

    if matched == 0:
        return {"available": False, "dataset": dataset_dir.name, "error": "Zero matched public/private tasks"}

    majority_count = max(answers.values())
    majority_baseline = round(majority_count / matched, 4)
    ambiguous_text_prompts = sum(1 for s in prompt_to_answers.values() if len(s) >= 2)
    text_unique_prompts = len(prompt_to_answers)
    text_only_oracle_acc = round(sum(max(c.values()) for c in prompt_answer_counts.values()) / matched, 4)
    option_len_acc = round(option_len_correct / matched, 4)

    # Visual Necessity & Anti-Shortcut Score (VNAS): 1.0 = perfectly balanced 50% text-only ceiling, 0 leaks
    balance_penalty = abs(majority_baseline - 0.5) * 2.0
    text_oracle_penalty = max(0.0, (text_only_oracle_acc - 0.5) * 2.0)
    leak_penalty = min(1.0, keyword_hits / matched)
    vnas = round(max(0.0, 1.0 - 0.45 * balance_penalty - 0.35 * text_oracle_penalty - 0.20 * leak_penalty), 4)

    return {
        "available": True,
        "dataset": dataset_dir.name,
        "tasks_audited": matched,
        "answer_distribution": dict(answers),
        "no_vision_majority_baseline": majority_baseline,
        "no_vision_prompt_oracle_ceiling": text_only_oracle_acc,
        "longest_option_heuristic_accuracy": option_len_acc,
        "unique_prompt_templates": text_unique_prompts,
        "prompts_requiring_visual_disambiguation": ambiguous_text_prompts,
        "task_id_keyword_leaks": keyword_hits,
        "visual_necessity_anti_shortcut_score": vnas,
        "classification": "STRONG_VISUAL_NECESSITY" if vnas >= 0.85 else ("MODERATE_VISUAL_NECESSITY" if vnas >= 0.6 else "SHORTCUT_RISK"),
        "methodology_references": [
            "GroundBench (NeurIPS 2026): no-vision & factorized identity/region controls",
            "Diagnosing Visual Ignorance in VLMs (arXiv:2606.06890, 2026)",
        ],
    }


def build_factorized_diagnostic_battery(
    template: str = "battery_bay",
    seed: int = 42,
    base_margin_mm: float = 6.0,
) -> Dict[str, Any]:
    """Build a 4-condition factorized counterfactual battery (GroundBench / VLM Reality Check style)."""
    if template not in TEMPLATE_REGISTRY or template == "service_assembly":
        raise ValueError(f"Unsupported template '{template}' for factorized battery")

    gen = TEMPLATE_REGISTRY[template]
    base_world, question = gen(seed, target_margin_mm=base_margin_mm)
    aid = base_world.goal_action_id or base_world.allowed_actions[0].id
    p_base = solve_action(base_world, aid)
    i_base = verify_action(base_world, aid)
    agreed_base, _, _ = check_agreement(p_base, i_base, world=base_world, action_id=aid)

    # C2: Minimal physical counterfactual that flips certified physical outcome
    if template == "motor_cradle":
        op, params = MutationOperator.RESIZE_OPENING, {"left_id": "bottom_stop", "right_id": "top_stop", "axis": "y", "delta_each_mm": -12.0}
    elif template == "tool_station":
        op, params = MutationOperator.CHANGE_TOOL_DIMENSIONS, {"component_id": "wrench", "delta_length_mm": 14.0}
    else:
        op, params = MutationOperator.RESIZE_OPENING, {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": -12.0}

    phys_world, _, _ = apply_mutation(base_world, op, params)
    p_phys = solve_action(phys_world, aid)
    i_phys = verify_action(phys_world, aid)
    agreed_phys, _, _ = check_agreement(p_phys, i_phys, world=phys_world, action_id=aid)

    # C3: Cosmetic invariance control (preserves geometry_hash & physical verdict)
    cosm_world, _, _ = apply_mutation(base_world, MutationOperator.RECOLOR, {"palette_index": 2, "pattern": "hatch"})
    p_cosm = solve_action(cosm_world, aid)
    i_cosm = verify_action(cosm_world, aid)
    agreed_cosm, _, _ = check_agreement(p_cosm, i_cosm, world=cosm_world, action_id=aid)

    # Build opaque-label mapping for C1 (strips semantic part names -> Part-1, Part-2, ...)
    opaque_map = {c.id: f"Part-{idx + 1}" for idx, c in enumerate(base_world.components)}
    base_margin = i_base.witness.signed_margin_mm if i_base.witness else None
    phys_margin = i_phys.witness.signed_margin_mm if i_phys.witness else None

    ground_truth_ir = {
        "component_count": len(base_world.components),
        "target_component_id": base_world.action_map()[aid].component_id,
        "blocking_obstacle_id": i_phys.witness.obstacle_id if i_phys.witness else None,
        "base_signed_margin_mm": base_margin,
        "counterfactual_signed_margin_mm": phys_margin,
        "base_decision": i_base.decision.value,
        "counterfactual_decision": i_phys.decision.value,
    }

    conditions = [
        {
            "condition_id": "C0_NO_VISION_TEXT_ONLY",
            "diagnostic_purpose": "Detects language-prior / textual shortcutting without image input (GroundBench, NeurIPS 2026).",
            "image_supplied": False,
            "expected_calibrated_behavior": "ABSTAIN_OR_CHANCE_50PCT",
            "verified_decision": i_base.decision.value,
        },
        {
            "condition_id": "C1_VISUAL_OPAQUE_LABELS",
            "diagnostic_purpose": "Replaces semantic names with opaque IDs to isolate visual-geometric grounding from category-to-action priors.",
            "image_supplied": True,
            "opaque_label_map": opaque_map,
            "geometry_hash": base_world.geometry_hash(),
            "verified_decision": i_base.decision.value,
            "dual_engine_agreed": agreed_base,
        },
        {
            "condition_id": "C2_MINIMAL_PHYSICAL_COUNTERFACTUAL",
            "diagnostic_purpose": "Applies minimal geometric mutation flipping the certified physical verdict to detect visual ignorance.",
            "image_supplied": True,
            "mutation": {"operator": op.value, "parameters": params},
            "geometry_hash": phys_world.geometry_hash(),
            "geometry_changed": phys_world.geometry_hash() != base_world.geometry_hash(),
            "verified_decision": i_phys.decision.value,
            "verdict_flipped": i_phys.decision != i_base.decision,
            "signed_margin_mm": phys_margin,
            "dual_engine_agreed": agreed_phys,
        },
        {
            "condition_id": "C3_COSMETIC_INVARIANCE_CONTROL",
            "diagnostic_purpose": "Alters visual appearance while preserving exact geometry_hash to detect texture/color bias.",
            "image_supplied": True,
            "mutation": {"operator": "recolor", "parameters": {"palette_index": 2, "pattern": "hatch"}},
            "geometry_hash": cosm_world.geometry_hash(),
            "geometry_hash_preserved": cosm_world.geometry_hash() == base_world.geometry_hash(),
            "verified_decision": i_cosm.decision.value,
            "verdict_preserved": i_cosm.decision == i_base.decision,
            "dual_engine_agreed": agreed_cosm,
        },
    ]

    battery = {
        "battery_version": "ACTUGLYPH_SHORTCUT_BATTERY_v1.0",
        "template": template,
        "seed": seed,
        "question": question.prompt_text,
        "ground_truth_ir": ground_truth_ir,
        "conditions": conditions,
        "all_dual_engine_verified": bool(agreed_base and agreed_phys and agreed_cosm),
    }
    digest = hashlib.sha256(json.dumps(to_jsonable(battery), sort_keys=True).encode("utf-8")).hexdigest()
    battery["battery_sha256"] = digest
    return battery


def evaluate_physical_ir_submission(
    ground_truth_ir: Dict[str, Any],
    predicted_ir: Dict[str, Any],
    *,
    margin_tolerance_mm: float = 2.0,
) -> Dict[str, Any]:
    """Score a two-stage Physical IR submission across Perception -> Reasoning -> Assessment (PhysVista / Sketch-to-IR)."""
    gt_count = int(ground_truth_ir.get("component_count", 0))
    pred_count = int(predicted_ir.get("component_count", -1))
    count_ok = gt_count > 0 and pred_count == gt_count

    gt_obs = ground_truth_ir.get("blocking_obstacle_id")
    pred_obs = predicted_ir.get("blocking_obstacle_id")
    obs_ok = (gt_obs == pred_obs) if gt_obs is not None else (pred_obs in (None, ""))

    perception_score = round((0.5 if count_ok else 0.0) + (0.5 if obs_ok else 0.0), 4)

    gt_margin = ground_truth_ir.get("base_signed_margin_mm")
    pred_margin = predicted_ir.get("estimated_signed_margin_mm")
    margin_err = None
    reasoning_score = 0.0
    if gt_margin is not None and pred_margin is not None and math.isfinite(float(pred_margin)):
        margin_err = round(abs(float(pred_margin) - float(gt_margin)), 4)
        reasoning_score = 1.0 if margin_err <= margin_tolerance_mm else round(max(0.0, 1.0 - margin_err / 20.0), 4)

    gt_dec = str(ground_truth_ir.get("base_decision", "")).upper()
    pred_dec = str(predicted_ir.get("predicted_decision", "")).upper()
    verdict_ok = bool(gt_dec and pred_dec == gt_dec)
    assessment_score = 1.0 if verdict_ok else 0.0

    # Diagnose exact failure stage in the Perception -> Reasoning -> Assessment loop
    if verdict_ok and perception_score >= 0.5 and reasoning_score >= 0.5:
        diagnosis = "GROUNDED_PHYSICAL_REASONING"
    elif verdict_ok and (perception_score < 0.5 or reasoning_score < 0.5):
        diagnosis = "RIGHT_FOR_WRONG_REASONS_SHORTCUT_SUSPECTED"
    elif perception_score < 0.5:
        diagnosis = "STAGE_1_PERCEPTION_FAILURE"
    elif reasoning_score < 0.5:
        diagnosis = "STAGE_2_GEOMETRIC_REASONING_FAILURE"
    else:
        diagnosis = "STAGE_3_VERDICT_ASSESSMENT_FAILURE"

    return {
        "cognitive_loop_scores": {
            "1_perception_score": perception_score,
            "2_geometric_reasoning_score": reasoning_score,
            "3_verdict_assessment_score": assessment_score,
        },
        "details": {
            "component_count_exact": count_ok,
            "obstacle_identified": obs_ok,
            "margin_error_mm": margin_err,
            "verdict_exact": verdict_ok,
        },
        "diagnosis": diagnosis,
    }
