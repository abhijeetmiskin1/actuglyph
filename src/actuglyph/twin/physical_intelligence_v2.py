"""Next-Generation Physical Intelligence: Constraint Intervention Graph, Proof Delta, Adaptive 2D Boundary Refinement & Evidence Graph (Directive 21 Sec 22, 23, 24, 38).

Reuses ActuGlyph's existing geometry, dual verifier, mutation operators, SceneDNA 2.0, and Research Capsule 2.0
infrastructure without duplicating physics engines.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from actuglyph import __version__
from actuglyph.domain import MutationOperator, World
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.twin.scene_dna import compute_scene_dna
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY


def _dual_verify(world: World) -> Dict[str, Any]:
    aid = world.goal_action_id or world.allowed_actions[0].id
    p = solve_action(world, aid)
    i = verify_action(world, aid)
    agreed, msg, _ = check_agreement(p, i, world=world, action_id=aid)
    w_obj = getattr(p, "witness", None)
    signed_margin = getattr(w_obj, "signed_margin_mm", None)
    if signed_margin is None and isinstance(getattr(p, "details", None), dict):
        signed_margin = p.details.get("signed_margin_mm")
    min_clearance = getattr(w_obj, "min_clearance_mm", None)
    obstacle_id = getattr(w_obj, "obstacle_id", None)
    return {
        "action_id": aid,
        "primary_decision": p.decision.value,
        "independent_decision": i.decision.value,
        "agreed": agreed,
        "decision": p.decision.value if agreed else "UNRESOLVED",
        "signed_margin_mm": signed_margin,
        "min_clearance_mm": min_clearance,
        "blocking_obstacle": obstacle_id,
        "scene_dna": compute_scene_dna(world)["scene_dna"],
        "geometry_hash": world.geometry_hash() if callable(world.geometry_hash) else world.geometry_hash,
        "note": msg,
    }


def compute_proof_delta(world_a: World, world_b: World) -> Dict[str, Any]:
    """Compare independently verified physical evidence between two related worlds (Directive 21 Sec 23)."""
    va = _dual_verify(world_a)
    vb = _dual_verify(world_b)
    margin_delta = (
        round(float(vb["signed_margin_mm"]) - float(va["signed_margin_mm"]), 4)
        if va["signed_margin_mm"] is not None and vb["signed_margin_mm"] is not None
        else None
    )
    geom_same = va["geometry_hash"] == vb["geometry_hash"]
    dna_same = va["scene_dna"] == vb["scene_dna"]
    dec_same = va["decision"] == vb["decision"]
    return {
        "world_a": va,
        "world_b": vb,
        "geometry_hash_preserved": geom_same,
        "scene_dna_preserved": dna_same,
        "decision_flipped": not dec_same,
        "signed_margin_delta_mm": margin_delta,
        "blocking_obstacle_changed": va["blocking_obstacle"] != vb["blocking_obstacle"],
        "cosmetic_preserves_proof": bool(geom_same and dna_same and dec_same),
    }


def compute_constraint_intervention_graph(
    template: str = "battery_bay",
    seed: int = 42,
    target_margin_mm: float = -6.0,
) -> Dict[str, Any]:
    """Bounded Constraint Intervention Graph for a blocked physical action (Directive 21 Sec 22).

    Evaluates single candidate interventions AND a 2-step interacting intervention pair via dual exact solvers,
    classifying each node as `SUFFICIENT_INTERVENTION`, `INEFFECTIVE_INTERVENTION`, or `INTERACTING_PAIR_SUFFICIENT`.
    Claims minimality ONLY relative to the declared explored candidate set.
    """
    if template not in TEMPLATE_REGISTRY or template == "service_assembly":
        raise ValueError(f"Template '{template}' not supported for continuous intervention graph")
    if not math.isfinite(target_margin_mm):
        raise ValueError("target_margin_mm must be finite")

    gen = TEMPLATE_REGISTRY[template]
    base_world, _ = gen(seed, target_margin_mm=target_margin_mm)
    base_ver = _dual_verify(base_world)

    if template == "battery_bay":
        candidates = [
            ("cosmetic_recolor", MutationOperator.RECOLOR, {"palette_index": 2}),
            ("shift_left_8mm", MutationOperator.SHIFT_BLOCKER, {"component_id": "left_wall", "dx_mm": -8.0, "dy_mm": 0.0}),
            ("shift_right_8mm", MutationOperator.SHIFT_BLOCKER, {"component_id": "right_wall", "dx_mm": 8.0, "dy_mm": 0.0}),
            ("full_open_10mm", MutationOperator.RESIZE_OPENING, {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 10.0}),
        ]
        pair_ops = [
            ("shift_left_8mm", MutationOperator.SHIFT_BLOCKER, {"component_id": "left_wall", "dx_mm": -8.0, "dy_mm": 0.0}),
            ("shift_right_8mm", MutationOperator.SHIFT_BLOCKER, {"component_id": "right_wall", "dx_mm": 8.0, "dy_mm": 0.0}),
        ]
    elif template == "motor_cradle":
        candidates = [
            ("cosmetic_recolor", MutationOperator.RECOLOR, {"palette_index": 2}),
            ("partial_open_4mm", MutationOperator.RESIZE_OPENING, {"left_id": "bottom_stop", "right_id": "top_stop", "axis": "y", "delta_each_mm": 4.0}),
            ("full_open_10mm", MutationOperator.RESIZE_OPENING, {"left_id": "bottom_stop", "right_id": "top_stop", "axis": "y", "delta_each_mm": 10.0}),
        ]
        pair_ops = [
            ("partial_open_4mm", MutationOperator.RESIZE_OPENING, {"left_id": "bottom_stop", "right_id": "top_stop", "axis": "y", "delta_each_mm": 4.0}),
            ("partial_open_4mm_b", MutationOperator.RESIZE_OPENING, {"left_id": "bottom_stop", "right_id": "top_stop", "axis": "y", "delta_each_mm": 4.0}),
        ]
    else:
        candidates = [
            ("cosmetic_recolor", MutationOperator.RECOLOR, {"palette_index": 2}),
            ("shorten_tool_4mm", MutationOperator.CHANGE_TOOL_DIMENSIONS, {"component_id": "wrench", "delta_length_mm": -4.0}),
            ("shorten_tool_14mm", MutationOperator.CHANGE_TOOL_DIMENSIONS, {"component_id": "wrench", "delta_length_mm": -14.0}),
        ]
        pair_ops = [
            ("shorten_tool_4mm_a", MutationOperator.CHANGE_TOOL_DIMENSIONS, {"component_id": "wrench", "delta_length_mm": -4.0}),
            ("shorten_tool_4mm_b", MutationOperator.CHANGE_TOOL_DIMENSIONS, {"component_id": "wrench", "delta_length_mm": -4.0}),
        ]

    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []
    sufficient_singles: List[str] = []

    for cid, op, params in candidates:
        w_next, _, _ = apply_mutation(base_world, op, params)
        delta = compute_proof_delta(base_world, w_next)
        flipped_to_feasible = delta["world_b"]["decision"] == "FEASIBLE" and base_ver["decision"] != "FEASIBLE"
        status = "SUFFICIENT_INTERVENTION" if flipped_to_feasible else "INEFFECTIVE_INTERVENTION"
        if flipped_to_feasible:
            sufficient_singles.append(cid)
        nodes.append({
            "node_id": cid,
            "kind": "single_intervention",
            "operator": op.value,
            "parameters": params,
            "classification": status,
            "decision": delta["world_b"]["decision"],
            "signed_margin_delta_mm": delta["signed_margin_delta_mm"],
            "scene_dna": delta["world_b"]["scene_dna"],
        })
        edges.append({"from": "root", "to": cid, "flips_feasibility": flipped_to_feasible})

    # Evaluate 2-step interacting combination
    w_pair = base_world
    for _, op, params in pair_ops:
        w_pair, _, _ = apply_mutation(w_pair, op, params)
    pair_delta = compute_proof_delta(base_world, w_pair)
    pair_sufficient = pair_delta["world_b"]["decision"] == "FEASIBLE" and base_ver["decision"] != "FEASIBLE"
    pair_id = "+".join(x[0] for x in pair_ops)
    nodes.append({
        "node_id": pair_id,
        "kind": "interacting_pair",
        "steps": [x[0] for x in pair_ops],
        "classification": "INTERACTING_PAIR_SUFFICIENT" if pair_sufficient else "INEFFECTIVE_INTERVENTION",
        "decision": pair_delta["world_b"]["decision"],
        "signed_margin_delta_mm": pair_delta["signed_margin_delta_mm"],
        "scene_dna": pair_delta["world_b"]["scene_dna"],
    })
    edges.append({"from": pair_ops[0][0], "to": pair_id, "flips_feasibility": pair_sufficient})

    return {
        "template": template,
        "seed": seed,
        "root": base_ver,
        "explored_candidates": len(nodes),
        "sufficient_single_interventions": sufficient_singles,
        "interacting_pair_sufficient": pair_sufficient,
        "minimality_scope_note": "Classifications apply strictly to the declared bounded explored intervention set.",
        "nodes": nodes,
        "edges": edges,
    }


def refine_2d_boundary_adaptive(
    template: str = "battery_bay",
    seed: int = 42,
    margin_bounds: Tuple[float, float] = (-8.0, 8.0),
    shift_bounds: Tuple[float, float] = (-4.0, 4.0),
    max_samples: int = 25,
) -> Dict[str, Any]:
    """Bounded adaptive 2D parameter-space boundary refinement (Directive 21 Sec 24).

    Starts with a 3x3 coarse grid, identifies transition cells whose corners disagree in verified
    decision, and adaptively subdivides transition cell centers/edges up to `max_samples`.
    Explicitly separates evaluated points from unresolved cell interiors.
    """
    if template not in TEMPLATE_REGISTRY or template == "service_assembly":
        raise ValueError(f"Template '{template}' not supported for 2D adaptive refinement")
    if max_samples < 9 or max_samples > 49:
        raise ValueError("max_samples must be in [9, 49]")
    m_lo, m_hi = float(margin_bounds[0]), float(margin_bounds[1])
    s_lo, s_hi = float(shift_bounds[0]), float(shift_bounds[1])
    if not all(math.isfinite(x) for x in (m_lo, m_hi, s_lo, s_hi)) or m_lo >= m_hi or s_lo >= s_hi:
        raise ValueError("Bounds must be finite with lo < hi")

    gen = TEMPLATE_REGISTRY[template]
    blocker_id = "left_wall" if template == "battery_bay" else ("bottom_stop" if template == "motor_cradle" else "guard_post")
    cache: Dict[Tuple[float, float], Dict[str, Any]] = {}

    def _sample(m: float, dx: float) -> Dict[str, Any]:
        key = (round(m, 3), round(dx, 3))
        if key in cache:
            return cache[key]
        w, _ = gen(seed, target_margin_mm=key[0])
        if key[1] != 0.0:
            try:
                w, _, _ = apply_mutation(w, MutationOperator.SHIFT_BLOCKER, {"component_id": blocker_id, "dx_mm": key[1], "dy_mm": 0.0})
            except Exception:
                pass
        v = _dual_verify(w)
        rec = {"margin_mm": key[0], "shift_dx_mm": key[1], "decision": v["decision"], "agreed": v["agreed"], "scene_dna": v["scene_dna"]}
        cache[key] = rec
        return rec

    # Coarse 3x3 grid
    m_vals = [m_lo, 0.5 * (m_lo + m_hi), m_hi]
    s_vals = [s_lo, 0.5 * (s_lo + s_hi), s_hi]
    for m in m_vals:
        for s in s_vals:
            _sample(m, s)

    # Identify transition cells and adaptively refine midpoints up to max_samples
    cells_queue = [
        (m_vals[i], m_vals[i + 1], s_vals[j], s_vals[j + 1])
        for i in range(2)
        for j in range(2)
    ]
    refined_cells = 0
    unresolved_cells: List[Dict[str, Any]] = []

    while cells_queue and len(cache) < max_samples:
        x0, x1, y0, y1 = cells_queue.pop(0)
        corners = [_sample(x0, y0), _sample(x1, y0), _sample(x0, y1), _sample(x1, y1)]
        decs = {c["decision"] for c in corners}
        if len(decs) > 1 or "UNRESOLVED" in decs:
            xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            for px, py in ((xm, ym), (xm, y0), (xm, y1), (x0, ym), (x1, ym)):
                if len(cache) < max_samples:
                    _sample(px, py)
            refined_cells += 1
            unresolved_cells.append({"margin_range_mm": [round(x0, 3), round(x1, 3)], "shift_range_mm": [round(y0, 3), round(y1, 3)], "corner_decisions": sorted(decs)})

    samples = list(cache.values())
    return {
        "template": template,
        "seed": seed,
        "total_samples_evaluated": len(samples),
        "coarse_samples": 9,
        "adaptive_refinement_samples": len(samples) - 9,
        "refined_transition_cells": refined_cells,
        "unresolved_transition_cells": unresolved_cells,
        "feasible_samples": sum(1 for s in samples if s["decision"] == "FEASIBLE"),
        "blocked_samples": sum(1 for s in samples if s["decision"] in ("INFEASIBLE", "BLOCKED")),
        "empirical_model_boundary": "NOT_EVALUATED",
        "scope_note": "Evaluated points are dual-verified; cell interiors remain uncertified unless analytically bounded.",
        "samples": samples,
    }


def build_evidence_graph(repo_root: Path) -> Dict[str, Any]:
    """Evidence Graph 2.0 — Semantic Provenance, SHA-256 & Proof Verification over On-Disk Artifacts (Directive 22 Sec 25)."""
    import hashlib
    import json
    from actuglyph.twin.boundary_and_capsule import verify_research_capsule

    artifact_specs = [
        ("fixed_320_manifest", "dataset", "runs/fixed-320/manifest.json"),
        ("spatial_3d_manifest", "dataset", "runs/spatial-benchmark/manifest.json"),
        ("multiview_manifest", "dataset", "runs/multiview-spatial-v1/manifest.json"),
        ("archived_gemini_pilot", "model_evaluation", "runs/pilot/evaluation_gemini.jsonl"),
        ("counterforge_investigation", "failure_reduction", "verification/live-failure-investigation-v1.0.0.json"),
        ("browser_acceptance", "product_verification", "verification/browser-ui-verification.json"),
        ("sample_capsule", "research_capsule", "verification/sample-research-capsule-v1.5.0-rc.5.json"),
        ("human_blind_cohort", "human_validation_deferred", "runs/human-audit/blind_review_fresh_v3.jsonl"),
        ("compositional_physics_manifest", "dataset", "verification/compositional-physics-v1-manifest.json"),
        ("compositional_physics_v2_manifest", "dataset", "verification/compositional-physics-v2-manifest.json"),
    ]
    nodes: List[Dict[str, Any]] = []
    missing: List[str] = []
    semantic_errors: List[str] = []
    present_ids = set()

    for nid, kind, rel in artifact_specs:
        p = repo_root / rel
        if not p.exists():
            missing.append(rel)
            continue
        raw = p.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        sem_ok = True
        sem_detail = "sha256_verified"
        try:
            if nid == "sample_capsule":
                cap_ver = verify_research_capsule(json.loads(raw.decode("utf-8")))
                sem_ok = bool(cap_ver["verified"])
                sem_detail = f"capsule_dual_verified={sem_ok}"
            elif nid == "browser_acceptance":
                br = json.loads(raw.decode("utf-8"))
                sem_ok = br.get("status") == "PASS" and not br.get("console_errors")
                sem_detail = f"browser_status={br.get('status')},screenshots={br.get('captured_count')}"
            elif nid == "fixed_320_manifest":
                mf = json.loads(raw.decode("utf-8"))
                sem_ok = int(mf.get("accepted_tasks", mf.get("task_count", 0))) == 320
                sem_detail = f"accepted_tasks={mf.get('accepted_tasks', mf.get('task_count'))}"
            elif nid == "compositional_physics_manifest":
                cm = json.loads(raw.decode("utf-8"))
                sem_ok = bool(cm.get("cross_partition_contamination_clean")) and bool(cm.get("all_outbound_payloads_blindshield_clean")) and int(cm.get("composed_multi_mechanism_tasks", 0)) > 0
                sem_detail = f"tasks={cm.get('accepted_tasks')},composed={cm.get('composed_multi_mechanism_tasks')},blindshield={cm.get('all_outbound_payloads_blindshield_clean')}"
            elif nid == "compositional_physics_v2_manifest":
                cm2 = json.loads(raw.decode("utf-8"))
                sem_ok = bool(cm2.get("cross_partition_contamination_clean")) and bool(cm2.get("all_outbound_payloads_blindshield_clean")) and int(cm2.get("interaction_proven_composed_tasks", 0)) > 0
                sem_detail = f"tasks={cm2.get('accepted_tasks')},interaction_proven={cm2.get('interaction_proven_composed_tasks')}"
        except Exception as exc:
            sem_ok = False
            sem_detail = f"parse_error:{exc}"
        if not sem_ok:
            semantic_errors.append(f"{nid}:{sem_detail}")
        present_ids.add(nid)
        nodes.append({
            "id": nid,
            "kind": kind,
            "relpath": rel,
            "exists": True,
            "size_bytes": len(raw),
            "sha256": sha[:16],
            "semantic_valid": sem_ok,
            "semantic_detail": sem_detail,
        })

    raw_edges = [
        ("fixed_320_manifest", "archived_gemini_pilot", "evaluated_subset"),
        ("archived_gemini_pilot", "counterforge_investigation", "minimized_failure"),
        ("fixed_320_manifest", "sample_capsule", "reproducible_proof"),
        ("fixed_320_manifest", "human_blind_cohort", "blind_review_sample"),
        ("fixed_320_manifest", "compositional_physics_manifest", "compositional_diversity_upgrade"),
        ("compositional_physics_manifest", "compositional_physics_v2_manifest", "structure_first_interaction_proof_extension"),
    ]
    edges = [{"from": a, "to": b, "relation": r} for a, b, r in raw_edges if a in present_ids and b in present_ids]
    broken_edges = [f"{a}->{b}" for a, b, _ in raw_edges if a not in present_ids or b not in present_ids]

    return {
        "actuglyph_version": __version__,
        "evidence_graph_version": "3.0.0",
        "provenance_note": "Distinguishes SHA-256 artifact integrity from independent physical proof validity; does not claim cryptographic origin signing.",
        "node_count": len(nodes),
        "edge_count": len(edges),
        "broken_references": broken_edges,
        "missing_artifacts": missing,
        "semantic_errors": semantic_errors,
        "all_semantically_valid": len(semantic_errors) == 0,
        "all_links_resolved": len(broken_edges) == 0 and len(missing) == 0 and len(semantic_errors) == 0,
        "nodes": nodes,
        "edges": edges,
    }


def verify_provenance_integrity(
    *, task_record: Dict[str, Any], response_record: Dict[str, Any], certificate_record: Dict[str, Any]
) -> Dict[str, Any]:
    """Evidence Graph 3.0 cross-artifact provenance verifier rejecting swapped task-response or stale certificate links (Sec 23)."""
    errors: List[str] = []
    t_id = str(task_record.get("task_id") or task_record.get("public_task_id") or "")
    r_id = str(response_record.get("task_id") or response_record.get("public_task_id") or "")
    if not t_id or t_id != r_id:
        errors.append(f"Swapped task-response association: task='{t_id}' vs response='{r_id}'")

    t_hash = str(task_record.get("geometry_hash") or task_record.get("task_hash") or "")
    c_hash = str(certificate_record.get("geometry_hash") or certificate_record.get("world_hash") or "")
    if t_hash and c_hash and t_hash != c_hash:
        errors.append(f"Stale or mismatched certificate hash: task='{t_hash}' vs cert='{c_hash}'")

    if certificate_record.get("independent_verified") is False:
        errors.append("Certificate failed independent physical verification")

    return {
        "provenance_valid": len(errors) == 0,
        "errors": errors,
        "hash_integrity_distinct_from_physical_validity": True,
    }
