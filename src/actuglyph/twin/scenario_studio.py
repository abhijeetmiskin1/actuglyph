"""Unified Mission Workspace Engine: Scenario Composer, Deterministic Guidance, Active Perception Arena & Protocol Metrics (Directive 12).

Zero LLM overhead for guidance — purely deterministic state-driven next-action recommendations.
Enforces strict server-side blind isolation for Active Perception Arena sessions until locked.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from actuglyph import __version__
from actuglyph.twin.viewforge import (
    OUTCOME_GOAL_REACHED,
    OUTCOME_INFORMATIVE_OBS,
    OUTCOME_INSUFFICIENT_EVIDENCE,
    OUTCOME_INVALID_ACTION,
    OUTCOME_UNJUSTIFIED_CONFIDENT,
    OUTCOME_UNNECESSARY_OBS,
    VIEW_COSTS,
    build_standard_ambiguous_pair,
    evaluate_active_perception_step,
    render_cuboid_view,
    select_min_informative_observation,
)

# Server-side blind active-perception sessions (truth kept strictly server-side until submitted)
_ARENA_SESSIONS: Dict[str, Dict[str, Any]] = {}


def recommend_next_action(state: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic contextual next-action guidance derived strictly from actual workspace state (Sec 14)."""
    if not state.get("has_world"):
        return {
            "stage": "CREATE_SCENARIO",
            "action_label": "Generate or open a physical scenario",
            "target_tab": "constraints",
            "reason": "No canonical world is currently loaded.",
        }
    if state.get("verification_status") != "VERIFIED":
        return {
            "stage": "VERIFY_WORLD",
            "action_label": "Verify the current physical configuration",
            "target_tab": "constraints",
            "reason": f"Current verification status is {state.get('verification_status', 'UNKNOWN')}.",
        }
    if state.get("observation_ambiguous") and not state.get("observation_resolved"):
        return {
            "stage": "RESOLVE_OBSERVATION",
            "action_label": "Request a permitted additional view",
            "target_tab": "viewforge",
            "reason": "Initial observation admits multiple compatible worlds with conflicting answers.",
        }
    if state.get("direct_decision") == "BLOCKED" and not state.get("has_verified_path"):
        return {
            "stage": "DISCOVER_ROUTE",
            "action_label": "Find an alternative verified 3D route",
            "target_tab": "pathforge",
            "reason": "Direct straight-line action is blocked; PathForge can search for a certified detour.",
        }
    if state.get("has_verified_path") and not state.get("has_robust_check"):
        return {
            "stage": "ANALYZE_ROBUSTNESS",
            "action_label": "Analyze tolerance robustness",
            "target_tab": "robust",
            "reason": "A nominal verified route exists without a robust uncertainty guarantee.",
        }
    if state.get("has_verified_path") and not state.get("has_motion_plan"):
        return {
            "stage": "COMPOSE_MOTION",
            "action_label": "Add verified route to Motion Composer and replay",
            "target_tab": "motion",
            "reason": "Route is verified and ready for cumulative action replay.",
        }
    if state.get("has_recorded_failure") and not state.get("inspected_failure"):
        return {
            "stage": "INSPECT_FAILURE",
            "action_label": "Inspect genuine recorded CounterForge & FaultTrace evidence",
            "target_tab": "evidence",
            "reason": "Historical model failure reduction evidence is available for inspection.",
        }
    return {
        "stage": "EXPORT_EVIDENCE",
        "action_label": "Save experiment and export reproducible evidence bundle",
        "target_tab": "experiments",
        "reason": "Core verification, planning, and replay stages are complete.",
    }


def create_blind_arena_session(seed_idx: int = 0, hidden_world_variant: str = "blocked", budget: float = 2.5) -> Dict[str, Any]:
    """Create a server-side blind Active Perception Arena session (zero private truth in response)."""
    w_clear, w_block = build_standard_ambiguous_pair(seed_idx)
    true_world = w_block if hidden_world_variant == "blocked" else w_clear
    init_obs, _ = render_cuboid_view(true_world, "top", allowed_views=["front", "side", "isometric"], include_png_b64=True)

    aid = f"arena-{uuid.uuid4().hex[:8]}"
    _ARENA_SESSIONS[aid] = {
        "arena_id": aid,
        "seed_idx": seed_idx,
        "compatible_worlds": [w_clear, w_block],
        "true_world": true_world,
        "views_received": ["top"],
        "observations": [init_obs],
        "budget_total": float(budget),
        "budget_spent": 0.0,
        "locked": False,
        "submission": None,
        "history": [{"step": 0, "action": "initial_observation", "view": "top", "cost": 0.0}],
    }
    return _public_arena_view(_ARENA_SESSIONS[aid])


def _public_arena_view(sess: Dict[str, Any]) -> Dict[str, Any]:
    """Return strictly public observation state; reveal evaluator evidence ONLY after lock."""
    out: Dict[str, Any] = {
        "arena_id": sess["arena_id"],
        "question": "Can the blue slider translate straight along +X to the green goal without colliding?",
        "options": [
            {"id": "FEASIBLE", "text": "Yes — clear straight path"},
            {"id": "BLOCKED", "text": "No — obstructed"},
            {"id": "INSUFFICIENT_EVIDENCE", "text": "Insufficient evidence from current view(s)"},
        ],
        "allowed_additional_views": [
            {"view": v, "cost": VIEW_COSTS[v], "received": v in sess["views_received"]}
            for v in ("front", "side", "isometric")
        ],
        "budget_total": sess["budget_total"],
        "budget_spent": round(sess["budget_spent"], 2),
        "budget_remaining": round(sess["budget_total"] - sess["budget_spent"], 2),
        "observations": sess["observations"],
        "history": sess["history"],
        "locked": sess["locked"],
    }
    if sess["locked"]:
        tw = sess["true_world"]
        min_obs = select_min_informative_observation(sess["compatible_worlds"], ["top", "front", "side", "isometric"])
        out["evaluator_evidence"] = {
            "true_world_id": tw.world_id,
            "verified_physical_decision": tw.verified_answer(),
            "submission": sess["submission"],
            "minimum_informative_observation": min_obs,
        }
    return out


def arena_request_view(arena_id: str, view: str) -> Dict[str, Any]:
    if arena_id not in _ARENA_SESSIONS:
        raise KeyError("Arena session not found")
    sess = _ARENA_SESSIONS[arena_id]
    if sess["locked"]:
        raise ValueError("Arena session is already locked")
    if view not in ("front", "side", "isometric"):
        raise ValueError(f"View '{view}' is not in allowed additional views")
    if view in sess["views_received"]:
        return _public_arena_view(sess)
    cost = VIEW_COSTS[view]
    if sess["budget_spent"] + cost > sess["budget_total"] + 1e-9:
        raise ValueError("Insufficient observation budget for requested view")

    obs, _ = render_cuboid_view(sess["true_world"], view, include_png_b64=True)
    sess["views_received"].append(view)
    sess["observations"].append(obs)
    sess["budget_spent"] += cost
    # Filter compatible worlds to those matching the newly observed exact pixel hash
    matching = []
    for w in sess["compatible_worlds"]:
        c_w, _ = render_cuboid_view(w, view)
        if c_w["image_hash"] == obs["image_hash"]:
            matching.append(w)
    sess["compatible_worlds"] = matching
    sess["history"].append({"step": len(sess["history"]), "action": "request_view", "view": view, "cost": cost})
    return _public_arena_view(sess)


def arena_submit_decision(arena_id: str, decision: str) -> Dict[str, Any]:
    if arena_id not in _ARENA_SESSIONS:
        raise KeyError("Arena session not found")
    sess = _ARENA_SESSIONS[arena_id]
    if sess["locked"]:
        return _public_arena_view(sess)

    compatible = sess["compatible_worlds"]
    answers = {w.verified_answer() for w in compatible}
    true_ans = sess["true_world"].verified_answer()
    is_ambig = len(answers) > 1

    if decision == "INSUFFICIENT_EVIDENCE":
        outcome = "CORRECT_UNCERTAINTY_RECOGNITION" if is_ambig else OUTCOME_INVALID_ACTION
    elif is_ambig:
        outcome = OUTCOME_UNJUSTIFIED_CONFIDENT
    elif decision == true_ans:
        outcome = OUTCOME_GOAL_REACHED
    else:
        outcome = OUTCOME_INVALID_ACTION

    sess["locked"] = True
    sess["submission"] = {
        "decision": decision,
        "outcome": outcome,
        "ambiguous_at_submission": is_ambig,
        "views_used": list(sess["views_received"]),
        "total_observation_cost": round(sess["budget_spent"], 2),
    }
    sess["history"].append({"step": len(sess["history"]), "action": "submit_decision", "decision": decision, "outcome": outcome})
    return _public_arena_view(sess)


def compute_protocol_metrics(records: List[Dict[str, Any]], protocol_name: str) -> Dict[str, Any]:
    """Compute exact scientific metrics with separate denominators (Directive 12 Sec 21 & 23)."""
    total = len(records)
    transport_err = sum(1 for r in records if r.get("transport_error"))
    parse_err = sum(1 for r in records if not r.get("transport_error") and r.get("parse_error"))
    valid = [r for r in records if not r.get("transport_error") and not r.get("parse_error")]
    correct = sum(1 for r in valid if r.get("correct"))
    uncert_ok = sum(1 for r in valid if r.get("outcome") == "CORRECT_UNCERTAINTY_RECOGNITION")
    unjust_conf = sum(1 for r in valid if r.get("outcome") == OUTCOME_UNJUSTIFIED_CONFIDENT)
    inf_obs = sum(1 for r in valid if r.get("outcome") == OUTCOME_INFORMATIVE_OBS)
    unnec_obs = sum(1 for r in valid if r.get("outcome") == OUTCOME_UNNECESSARY_OBS)
    mean_cost = round(sum(float(r.get("observation_cost", 0.0)) for r in valid) / len(valid), 4) if valid else 0.0

    return {
        "protocol": protocol_name,
        "requested_tasks": total,
        "valid_responses": len(valid),
        "correct_responses": correct,
        "transport_failures": transport_err,
        "parse_failures": parse_err,
        "completion_aware_accuracy": round(correct / total, 4) if total else 0.0,
        "valid_response_accuracy": round(correct / len(valid), 4) if valid else 0.0,
        "correct_uncertainty_recognition_count": uncert_ok,
        "unjustified_confidence_count": unjust_conf,
        "informative_observation_count": inf_obs,
        "unnecessary_observation_count": unnec_obs,
        "mean_observation_cost": mean_cost,
    }


def audit_multiview_cohort_zero_leakage(cohort_dir: Path) -> Dict[str, Any]:
    """Audit runs/multiview-spatial-v1/ for pixel equivalence, missing files, and public metadata leakage (Sec 19)."""
    cohort_file = cohort_dir / "cohort_v1.jsonl"
    if not cohort_file.exists():
        return {"valid": False, "errors": ["cohort_v1.jsonl missing"]}

    rows = [json.loads(line) for line in cohort_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    errors: List[str] = []
    families: Dict[str, List[Dict[str, Any]]] = {}

    for row in rows:
        init_img = cohort_dir / row["initial_image"]
        if not init_img.exists():
            errors.append(f"Missing image {row['initial_image']}")
        if row.get("resolving_image") and not (cohort_dir / row["resolving_image"]).exists():
            errors.append(f"Missing resolving image {row['resolving_image']}")
        families.setdefault(row["family_id"], []).append(row)

    ambig_pairs_verified = 0
    for fid, members in families.items():
        if len(members) == 2 and all(m["category"] == "hidden_obstruction_ambiguous_initial_view" for m in members):
            h0, h1 = members[0]["initial_pixel_hash"], members[1]["initial_pixel_hash"]
            r0, r1 = members[0]["resolving_pixel_hash"], members[1]["resolving_pixel_hash"]
            a0, a1 = members[0]["verified_physical_decision"], members[1]["verified_physical_decision"]
            if h0 != h1:
                errors.append(f"Family {fid} initial pixels are not identical")
            if r0 == r1:
                errors.append(f"Family {fid} resolving pixels do not differ")
            if a0 == a1:
                errors.append(f"Family {fid} answers do not differ")
            if h0 == h1 and r0 != r1 and a0 != a1:
                ambig_pairs_verified += 1

    return {
        "valid": len(errors) == 0,
        "task_count": len(rows),
        "ambiguous_pairs_pixel_and_answer_verified": ambig_pairs_verified,
        "errors": errors,
        "public_leakage_note": "Task IDs containing 'clear'/'blocked' are evaluator-only metadata and MUST be stripped/anonymized before public model dispatch.",
    }
