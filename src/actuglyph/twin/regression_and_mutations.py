"""Physical Regression Engine, Physics Mutation Compiler & 2D Boundary Interaction Map (Directive 19 Sec 15, 18, 23).

- Physical Regression Engine (Sec 23): Turns verified model failures into standalone, Capsule-backed
  regression cases persisted atomically in `runs/regressions/` (strictly separate from held-out benchmarks).
  Evaluates candidate model outcomes into `FAILURE_REPRODUCED`, `BEHAVIOR_IMPROVED`, `BEHAVIOR_CHANGED`,
  `INCONCLUSIVE`, or `NOT_EVALUATED`.
- Physics Mutation Compiler (Sec 15): Composes chains of physical/appearance mutations and verifies the
  ACTUAL dual-engine physical outcome & SceneDNA 2.0 lineage at every step (never assuming flip/preserve by name).
- 2D Boundary Interaction Map (Sec 18): Bounded 2-parameter `(margin_mm x clearance_mm)` grid separating
  verified physical samples from empirical model boundaries (explicitly noting finite-grid scope).
"""

from __future__ import annotations

import hashlib
import json
import math
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from actuglyph import __version__
from actuglyph.domain import MutationOperator, SolverDecision, World
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.twin.boundary_and_capsule import export_research_capsule, verify_research_capsule
from actuglyph.twin.discovery_campaign import _atomic_write_json
from actuglyph.twin.scene_dna import compute_scene_dna
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY

REGRESSION_OUTCOMES = (
    "FAILURE_REPRODUCED",
    "BEHAVIOR_IMPROVED",
    "BEHAVIOR_CHANGED",
    "INCONCLUSIVE",
    "NOT_EVALUATED",
)


def create_regression_case(
    regressions_dir: Path,
    *,
    source_model_id: str,
    template: str,
    seed: int,
    target_margin_mm: float,
    failure_signature: str,
    original_model_answer: str,
    repeatability_trials: str = "3/3",
    notes: str = "",
) -> Dict[str, Any]:
    """Create and atomically persist a Capsule-backed Physical Regression Case (Directive 19 Sec 23)."""
    if template not in TEMPLATE_REGISTRY:
        raise ValueError(f"Unknown template '{template}'")
    if not math.isfinite(target_margin_mm):
        raise ValueError("target_margin_mm must be finite")

    capsule = export_research_capsule(
        template=template, seed=seed, target_margin_mm=target_margin_mm, source_revision=__version__
    )
    cap_ver = verify_research_capsule(capsule)
    if not cap_ver["verified"]:
        raise ValueError(f"Cannot create regression case from unverified capsule: {cap_ver['errors']}")

    reg_id = f"reg-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ref_decision = capsule["private_proof"]["primary_decision"]
    ref_answer = "A" if ref_decision == "FEASIBLE" else "B"

    record = {
        "regression_id": reg_id,
        "actuglyph_version": __version__,
        "created_at_utc": now,
        "partition": "REGRESSION_SUITE_SEPARATE_FROM_HELDOUT",
        "source_model_id": source_model_id[:120],
        "failure_signature": failure_signature[:160],
        "original_model_answer": original_model_answer[:20],
        "required_physical_decision": ref_decision,
        "required_reference_answer": ref_answer,
        "repeatability_observations": repeatability_trials[:60],
        "notes": notes[:400],
        "scene_dna": capsule["private_proof"]["scene_dna"],
        "capsule": capsule,
        "evaluations": [],
    }
    regressions_dir.mkdir(parents=True, exist_ok=True)
    _atomic_write_json(regressions_dir / f"{reg_id}.json", record)
    return record


def list_regression_cases(regressions_dir: Path) -> List[Dict[str, Any]]:
    if not regressions_dir.exists():
        return []
    out = []
    for p in sorted(regressions_dir.glob("reg-*.json"), reverse=True)[:50]:
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def evaluate_regression_case(
    regressions_dir: Path,
    regression_id: str,
    *,
    candidate_model_id: str,
    candidate_answer: Optional[str] = None,
    transport_error: bool = False,
    evidence_type: str = "RECORDED_OR_FIXTURE_EVALUATION",
) -> Dict[str, Any]:
    """Classify a candidate model's behavior on a stored Physical Regression Case (Sec 23)."""
    if not regression_id or "/" in regression_id or "\\" in regression_id or ".." in regression_id:
        raise ValueError("Invalid regression_id")
    rpath = regressions_dir / f"{regression_id}.json"
    if not rpath.exists():
        raise FileNotFoundError(f"Regression case '{regression_id}' not found")
    rec = json.loads(rpath.read_text(encoding="utf-8"))

    # Re-verify capsule physical proof before trusting reference answer
    cap_check = verify_research_capsule(rec["capsule"])
    if not cap_check["verified"]:
        raise ValueError(f"Stored regression capsule failed independent verification: {cap_check['errors']}")

    req_ans = rec["required_reference_answer"]
    orig_ans = rec["original_model_answer"]

    if candidate_answer is None and not transport_error:
        status = "NOT_EVALUATED"
    elif transport_error or not candidate_answer:
        status = "INCONCLUSIVE"
    elif candidate_answer == req_ans:
        status = "BEHAVIOR_IMPROVED"
    elif candidate_answer == orig_ans:
        status = "FAILURE_REPRODUCED"
    else:
        status = "BEHAVIOR_CHANGED"

    entry = {
        "evaluated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "candidate_model_id": candidate_model_id[:120],
        "candidate_answer": candidate_answer,
        "transport_error": bool(transport_error),
        "evidence_type": evidence_type,
        "classification": status,
    }
    rec.setdefault("evaluations", []).append(entry)
    _atomic_write_json(rpath, rec)
    return {"regression_id": regression_id, "classification": status, "capsule_verified": True, "evaluation": entry}


def compose_and_verify_mutation_chain(
    template: str = "battery_bay",
    seed: int = 42,
    target_margin_mm: float = 6.0,
    mutations: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Physics Mutation Compiler (Directive 19 Sec 15).

    Applies an ordered chain of mutations and independently dual-verifies the ACTUAL physical outcome
    and SceneDNA 2.0 after each step (never trusting a mutation's name to imply flip/preserve).
    """
    if template not in TEMPLATE_REGISTRY:
        raise ValueError(f"Unknown template '{template}'")
    if not mutations or len(mutations) > 8:
        raise ValueError("mutations must contain 1..8 steps")

    gen = TEMPLATE_REGISTRY[template]
    world: World = gen(seed)[0] if template == "service_assembly" else gen(seed, target_margin_mm=target_margin_mm)[0]

    def _verify_world(w: World) -> Dict[str, Any]:
        aid = w.goal_action_id or w.allowed_actions[0].id
        p = solve_action(w, aid)
        i = verify_action(w, aid)
        agreed, msg, _ = check_agreement(p, i, world=w, action_id=aid)
        return {
            "decision": p.decision.value if agreed else "UNKNOWN",
            "agreed": agreed,
            "note": msg,
            "scene_dna": compute_scene_dna(w)["scene_dna"],
            "geometry_hash": w.geometry_hash() if callable(w.geometry_hash) else w.geometry_hash,
        }

    base_ver = _verify_world(world)
    if not base_ver["agreed"] or base_ver["decision"] == "UNKNOWN":
        raise ValueError(f"Base world failed independent verification: {base_ver['note']}")

    lineage: List[Dict[str, Any]] = [{"step": 0, "operator": "base", "parameters": {}, **base_ver}]
    cur_world = world
    prev_ver = base_ver

    for idx, step in enumerate(mutations, start=1):
        op_name = str(step.get("operator", ""))
        params = step.get("parameters", {})
        if not isinstance(params, dict):
            raise ValueError(f"Step {idx}: parameters must be a dict")
        for k, v in params.items():
            if isinstance(v, (int, float)) and not math.isfinite(float(v)):
                raise ValueError(f"Step {idx}: non-finite parameter '{k}'")
        op = MutationOperator(op_name)
        next_world, _, _ = apply_mutation(cur_world, op, params)
        ver = _verify_world(next_world)
        if not ver["agreed"] or ver["decision"] == "UNKNOWN":
            raise ValueError(f"Step {idx} ({op_name}) rejected by independent verifier: {ver['note']}")
        lineage.append({
            "step": idx,
            "operator": op_name,
            "parameters": params,
            "answer_flipped_vs_prev": ver["decision"] != prev_ver["decision"],
            "scene_dna_preserved_vs_prev": ver["scene_dna"] == prev_ver["scene_dna"],
            **ver,
        })
        cur_world = next_world
        prev_ver = ver

    return {
        "template": template,
        "seed": seed,
        "steps_applied": len(mutations),
        "initial_decision": base_ver["decision"],
        "final_decision": prev_ver["decision"],
        "net_answer_flipped": prev_ver["decision"] != base_ver["decision"],
        "net_scene_dna_preserved": prev_ver["scene_dna"] == base_ver["scene_dna"],
        "lineage": lineage,
    }


def discover_2d_boundary_map(
    template: str = "battery_bay",
    seed: int = 42,
    margins_mm: Sequence[float] = (-6.0, -2.0, 2.0, 6.0),
    shift_dx_mm: Sequence[float] = (-4.0, 0.0, 4.0),
) -> Dict[str, Any]:
    """Bounded 2-parameter physical feasibility interaction map (Directive 19 Sec 18).

    Separates sampled verified physical outcomes from empirical model-response boundaries and
    explicitly discloses finite-grid scope (never claiming exhaustive continuous-space proof).
    """
    if template not in TEMPLATE_REGISTRY or template == "service_assembly":
        raise ValueError(f"Template '{template}' does not support 2D margin x shift mapping")
    if len(margins_mm) * len(shift_dx_mm) > 36:
        raise ValueError("2D grid capped at 36 cells to bound compute")

    gen = TEMPLATE_REGISTRY[template]
    cells: List[Dict[str, Any]] = []
    feasible_n = 0
    blocked_n = 0
    unresolved_n = 0

    for m in margins_mm:
        if not math.isfinite(float(m)):
            raise ValueError("margins_mm must be finite")
        for dx in shift_dx_mm:
            if not math.isfinite(float(dx)):
                raise ValueError("shift_dx_mm must be finite")
            w, _ = gen(seed, target_margin_mm=float(m))
            if float(dx) != 0.0:
                blocker_id = "left_wall" if template == "battery_bay" else ("bottom_stop" if template == "motor_cradle" else "guard_post")
                try:
                    w, _, _ = apply_mutation(w, MutationOperator.SHIFT_BLOCKER, {"component_id": blocker_id, "dx_mm": float(dx), "dy_mm": 0.0})
                except Exception:
                    pass
            aid = w.goal_action_id or w.allowed_actions[0].id
            p = solve_action(w, aid)
            i = verify_action(w, aid)
            agreed, _, _ = check_agreement(p, i, world=w, action_id=aid)
            dec = p.decision.value if agreed else "UNRESOLVED"
            if dec == "FEASIBLE":
                feasible_n += 1
            elif dec in ("INFEASIBLE", "BLOCKED"):
                blocked_n += 1
            else:
                unresolved_n += 1
            cells.append({
                "margin_mm": float(m),
                "shift_dx_mm": float(dx),
                "verified_decision": dec,
                "independent_agreed": agreed,
                "scene_dna": compute_scene_dna(w)["scene_dna"],
            })

    return {
        "template": template,
        "seed": seed,
        "grid_shape": [len(margins_mm), len(shift_dx_mm)],
        "sampled_physical_summary": {"feasible": feasible_n, "blocked": blocked_n, "unresolved": unresolved_n},
        "empirical_model_boundary": "NOT_EVALUATED",
        "scope_note": "Finite 2D sampled interaction grid only; not an exhaustive continuous-space proof.",
        "cells": cells,
    }
