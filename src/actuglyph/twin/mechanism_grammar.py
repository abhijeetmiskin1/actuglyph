"""Structure-First MechanismGrammar, Coverage-Driven WorldForge, InteractionProof & Compositional V2 (Directive 23 Phase B).

- `MECHANISM_GRAMMAR`: Typed physical primitives declaring preconditions, effects, contact assumptions,
  observation requirements, and verification contracts.
- `prove_mechanism_interaction`: Independently verifies whether listed mechanisms genuinely interact
  causally (INTERACTION_PROVEN) vs merely co-occurring in metadata (NON_INTERACTING_METADATA_ONLY).
- `benchmark_generation_strategies`: Matched-budget comparison of legacy generate-and-reject vs
  structure-first coverage-driven generation without weakening SceneDNA 2.0 deduplication.
- `build_compositional_physics_v2`: Generates a separate immutable extended cohort (`runs/compositional-physics-v2`)
  while preserving frozen `runs/fixed-320` and `runs/compositional-physics-v1` byte-for-byte.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from actuglyph import __version__
from actuglyph.domain import MutationOperator, SolverDecision, World
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.planner import plan_disassembly
from actuglyph.twin.blindshield_and_compositional import (
    audit_serialized_outbound_payload,
    project_public_blind_task,
)
from actuglyph.twin.scene_dna import check_cross_partition_contamination, compute_scene_dna
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds.compositional import (
    enrich_structural_diversity,
    generate_composed_wrench_and_extract,
    solve_composed_world,
)
from actuglyph.worlds.structural_catalog import STRUCTURAL_GENERATORS


@dataclass(frozen=True)
class PhysicalPrimitive:
    primitive_id: str
    mechanism: str
    preconditions: Tuple[str, ...]
    effects: Tuple[str, ...]
    contact_policy: str
    observation_requirements: Tuple[str, ...]
    verification_contract: str


MECHANISM_GRAMMAR: Dict[str, PhysicalPrimitive] = {
    "translate_rigid": PhysicalPrimitive(
        primitive_id="translate_rigid",
        mechanism="translational_feasibility",
        preconditions=("target_movable", "corridor_clear_of_obstacles"),
        effects=("target_displaced_to_goal",),
        contact_policy="STRICT_EXCEPT_DECLARED",
        observation_requirements=("target_extents", "corridor_walls", "action_direction"),
        verification_contract="dual_exact_swept_2d_or_3d_cuboid",
    ),
    "rotate_tool_sweep": PhysicalPrimitive(
        primitive_id="rotate_tool_sweep",
        mechanism="rotational_clearance",
        preconditions=("tool_engaged_at_pivot", "angular_arc_clear_of_obstacles"),
        effects=("fastener_torque_applied",),
        contact_policy="STRICT_EXCEPT_DECLARED",
        observation_requirements=("pivot_location", "tool_length_and_radius", "sweep_arc_obstacles"),
        verification_contract="dual_exact_capsule_arc_sweep",
    ),
    "release_fastener": PhysicalPrimitive(
        primitive_id="release_fastener",
        mechanism="dependency_planning",
        preconditions=("fastener_accessible", "fastener_torque_applied"),
        effects=("fastener_released",),
        contact_policy="EXACT_ATTACHMENT_GRAPH",
        observation_requirements=("fastener_id", "secured_component_link"),
        verification_contract="independent_disassembly_planner",
    ),
    "remove_interlock": PhysicalPrimitive(
        primitive_id="remove_interlock",
        mechanism="dependency_planning",
        preconditions=("all_securing_fasteners_released",),
        effects=("interlock_removed_from_corridor",),
        contact_policy="EXACT_ATTACHMENT_GRAPH",
        observation_requirements=("bracket_geometry", "fastener_binding"),
        verification_contract="independent_disassembly_planner",
    ),
    "extract_target": PhysicalPrimitive(
        primitive_id="extract_target",
        mechanism="translational_feasibility",
        preconditions=("interlock_removed_from_corridor", "corridor_clear_of_obstacles"),
        effects=("service_goal_complete",),
        contact_policy="STRICT_EXCEPT_DECLARED",
        observation_requirements=("target_geometry", "extraction_vector", "housing_clearance"),
        verification_contract="dual_exact_swept_extraction",
    ),
    "relocate_obstacle": PhysicalPrimitive(
        primitive_id="relocate_obstacle",
        mechanism="intervention_planning",
        preconditions=("obstacle_movable_or_adjustable",),
        effects=("corridor_clearance_modified",),
        contact_policy="STRICT_EXCEPT_DECLARED",
        observation_requirements=("obstacle_pose", "shift_vector"),
        verification_contract="dual_exact_post_mutation_audit",
    ),
    "detour_3d_pose": PhysicalPrimitive(
        primitive_id="detour_3d_pose",
        mechanism="spatial_planning_3d",
        preconditions=("start_pose_clear", "goal_pose_clear", "declared_finite_graph"),
        effects=("payload_reaches_goal_pose",),
        contact_policy="PENETRATION_FORBIDDEN",
        observation_requirements=("cuboid_extents", "3d_obstacles", "workspace_bounds"),
        verification_contract="independent_cspace_path_certificate",
    ),
}


def prove_mechanism_interaction(world: World) -> Dict[str, Any]:
    """Independently verify whether mechanisms in `world` genuinely interact causally (Directive 23 Sec 13).

    Tests:
    1. Full composed mechanism outcome.
    2. Direct extraction WITHOUT removing bracket/fastener dependency (tests dependency -> translation coupling).
    3. Wrench rotation ablation / post relocation (tests rotation -> dependency coupling).
    Classifies as `INTERACTION_PROVEN` only when ablation causally flips verified physical feasibility;
    otherwise classifies as `NON_INTERACTING_METADATA_ONLY`.
    """
    action_ids = {a.id for a in world.allowed_actions}
    is_composed_wrench = {"sweep_wrench_f1", "release_f1", "remove_bracket_b1", "extract_battery"}.issubset(action_ids)

    if not is_composed_wrench:
        # Generic single-mechanism or non-interacting check
        aid = world.goal_action_id or world.allowed_actions[0].id
        p = solve_action(world, aid)
        iv = verify_action(world, aid)
        agreed, _, _ = check_agreement(p, iv, world=world, action_id=aid)
        has_dep = len(world.attachments) > 0 and len(world.fasteners) > 0
        if has_dep:
            plan_p = plan_disassembly(world, motion_checker=solve_action)
            plan_i = plan_disassembly(world, motion_checker=verify_action)
            dep_flips = (p.decision != plan_p.decision) and (plan_p.decision == plan_i.decision)
            return {
                "classification": "INTERACTION_PROVEN" if dep_flips else "NON_INTERACTING_METADATA_ONLY",
                "agreed": agreed and (plan_p.decision == plan_i.decision),
                "direct_translation_decision": p.decision.value,
                "full_plan_decision": plan_p.decision.value,
                "causal_couplings": ["dependency_unlocks_translation"] if dep_flips else [],
                "before_geometry_hash": world.geometry_hash(),
            }
        return {
            "classification": "NON_INTERACTING_METADATA_ONLY",
            "agreed": agreed,
            "direct_translation_decision": p.decision.value,
            "full_plan_decision": p.decision.value,
            "causal_couplings": [],
            "before_geometry_hash": world.geometry_hash(),
        }

    # Full composed world check
    agreed_full, dec_full, note_full = solve_composed_world(world)

    # Check 1: Can direct extraction succeed WITHOUT removing bracket_b1?
    p_direct = solve_action(world, "extract_battery")
    i_direct = verify_action(world, "extract_battery")
    ok_direct, _, _ = check_agreement(p_direct, i_direct, world=world, action_id="extract_battery")
    direct_blocked = ok_direct and p_direct.decision == SolverDecision.BLOCKED

    # Check 2: Toggle post_p1 position to test whether rotational clearance causally controls the full sequence
    post_comp = next((c for c in world.components if c.id == "post_p1"), None)
    rot_couples_to_goal = False
    after_dec = dec_full.value
    after_hash = world.geometry_hash()
    if post_comp is not None:
        # Shift post_p1 far out of sweep arc (+40 mm) if currently blocked, or into sweep arc (-16 mm) if clear
        dx = 40.0 if dec_full == SolverDecision.BLOCKED else -16.0
        w_alt, _, _ = apply_mutation(world, MutationOperator.SHIFT_BLOCKER, {"component_id": "post_p1", "dx_mm": dx, "dy_mm": 0.0})
        ok_alt, dec_alt, _ = solve_composed_world(w_alt)
        if ok_alt and dec_alt != dec_full:
            rot_couples_to_goal = True
            after_dec = dec_alt.value
            after_hash = w_alt.geometry_hash()

    couplings: List[str] = []
    if direct_blocked:
        couplings.append("dependency_removal_required_for_translation")
    if rot_couples_to_goal:
        couplings.append("rotational_clearance_gates_fastener_and_goal")

    proven = bool(agreed_full and direct_blocked and rot_couples_to_goal)
    return {
        "classification": "INTERACTION_PROVEN" if proven else "NON_INTERACTING_METADATA_ONLY",
        "agreed": agreed_full,
        "full_composed_decision": dec_full.value,
        "direct_extraction_without_dependency_decision": p_direct.decision.value,
        "post_intervention_composed_decision": after_dec,
        "causal_couplings": couplings,
        "before_geometry_hash": world.geometry_hash(),
        "after_geometry_hash": after_hash,
        "note": note_full,
    }


def _check_visual_answerability_contract(world: World, question: Any) -> Tuple[bool, List[str]]:
    """Verify required physical information is explicitly present in world & question contract (Sec 20)."""
    issues: List[str] = []
    q_text = str(getattr(question, "prompt_text", getattr(question, "text", "")))
    if len(q_text.strip()) < 15:
        issues.append("question_text_too_short")
    opts = getattr(question, "options", ())
    if len(opts) < 2:
        issues.append("fewer_than_two_options")
    comp_ids = {c.id for c in world.components}
    for req_id in getattr(question, "required_evidence_ids", ()):
        if req_id not in comp_ids:
            issues.append(f"missing_required_evidence_component:{req_id}")
    if world.camera.width_px < 320 or world.camera.height_px < 240:
        issues.append("camera_resolution_too_low")
    return (len(issues) == 0, issues)


def _generate_structure_first_candidates(budget: int) -> Tuple[List[Dict[str, Any]], Dict[str, int], float]:
    """Structure-first coverage-driven candidate generation (Sec 10-11)."""
    t0 = time.perf_counter()
    partitions = ("DEV", "EVAL_LOCKED", "DISCOVERY", "CONFIRMATION")
    seen_dnas: Set[str] = set()
    accepted: List[Dict[str, Any]] = []
    stats = {
        "attempted": 0,
        "accepted": 0,
        "duplicate_rejected": 0,
        "invalid_geometry_rejected": 0,
        "verification_failed": 0,
        "visual_rejected": 0,
        "interaction_proven": 0,
    }

    # Build deterministic structure-first schedule:
    # 1) 32 unique composed multi-mechanism structures (16 structural variants x 2 physical outcomes)
    # 2) All structural catalog generators x 2 structural enrichment variants each
    schedule: List[Tuple[str, Any]] = []
    for variant_code in range(16):
        for wrench_blocked in (False, True):
            schedule.append(("composed", (variant_code, wrench_blocked)))
    gen_items = sorted(STRUCTURAL_GENERATORS.items())
    for fam_idx, (fam_name, gen_fn) in enumerate(gen_items):
        for v_code in (0, 1, 2, 4):
            schedule.append(("catalog", (fam_idx, fam_name, gen_fn, v_code)))

    for idx, (kind, payload) in enumerate(schedule[:budget]):
        stats["attempted"] += 1
        part = partitions[idx % len(partitions)]
        try:
            if kind == "composed":
                variant_code, wrench_blocked = payload
                seed = 81000 + variant_code * 17 + (1 if wrench_blocked else 0)
                w, q = generate_composed_wrench_and_extract(seed=seed, wrench_blocked=wrench_blocked)
                if variant_code:
                    w = enrich_structural_diversity(w, variant_code)
                agreed, decision, _ = solve_composed_world(w)
                if not agreed or decision == SolverDecision.UNKNOWN:
                    stats["verification_failed"] += 1
                    continue
                interaction = prove_mechanism_interaction(w)
                raw_id = f"sf-comp-v{variant_code}-{seed}"
                proto = "compositional_multi_mechanism_v2"
                mechs = ["rotational_clearance", "dependency_planning", "translational_feasibility"]
                act_sig = f"composed:v{variant_code}:{len(w.allowed_actions)}"
                dep_sig = f"composed:v{variant_code}:att{len(w.attachments)}:fast{len(w.fasteners)}"
            else:
                fam_idx, fam_name, gen_fn, v_code = payload
                seed = 91000 + fam_idx * 97 + v_code * 11
                w, q = gen_fn(seed)
                if v_code:
                    w = enrich_structural_diversity(w, v_code)
                aid = w.goal_action_id or w.allowed_actions[0].id
                p = solve_action(w, aid)
                iv = verify_action(w, aid)
                agreed, _, _ = check_agreement(p, iv, world=w, action_id=aid)
                decision = p.decision
                if not agreed or decision == SolverDecision.UNKNOWN:
                    stats["verification_failed"] += 1
                    continue
                interaction = prove_mechanism_interaction(w)
                raw_id = f"sf-cat-{fam_name}-v{v_code}-{seed}"
                proto = "structure_first_catalog_v2"
                mechs = [getattr(w.mechanism, "value", str(w.mechanism))]
                act_sig = f"{fam_name}:v{v_code}:{len(w.allowed_actions)}"
                dep_sig = f"{fam_name}:v{v_code}:att{len(w.attachments)}:fast{len(w.fasteners)}"
        except Exception:
            stats["invalid_geometry_rejected"] += 1
            continue

        vis_ok, _ = _check_visual_answerability_contract(w, q)
        if not vis_ok:
            stats["visual_rejected"] += 1
            continue

        dna_info = compute_scene_dna(w)
        dna = dna_info["scene_dna"]
        if dna in seen_dnas:
            stats["duplicate_rejected"] += 1
            continue
        seen_dnas.add(dna)

        pub = project_public_blind_task({
            "task_id": raw_id,
            "question": getattr(q, "prompt_text", getattr(q, "text", q.question_id)),
            "answer_options": [{"id": o.id, "text": o.text} for o in q.options],
            "observation_protocol": proto,
        })
        if not audit_serialized_outbound_payload(pub)["clean"]:
            stats["verification_failed"] += 1
            continue

        if interaction["classification"] == "INTERACTION_PROVEN":
            stats["interaction_proven"] += 1
        stats["accepted"] += 1
        accepted.append({
            "public_task_id": pub["public_task_id"],
            "family_id": raw_id,
            "partition": part,
            "composed_multi_mechanism": interaction["classification"] == "INTERACTION_PROVEN",
            "interaction_proof": interaction,
            "mechanisms": mechs,
            "scene_dna": dna,
            "topology_signature": dna_info["topology_signature"],
            "action_signature": act_sig,
            "dependency_signature": dep_sig,
            "verified_decision": decision.value,
            "independent_verified": True,
            "visual_answerability_verified": True,
            "public_payload": pub,
        })

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return accepted, stats, elapsed_ms


def benchmark_generation_strategies(budget: int = 64) -> Dict[str, Any]:
    """Matched-budget comparison: legacy generate-and-reject vs structure-first WorldForge (Sec 11)."""
    # Strategy A: Legacy naive seed-sweep generate-and-reject (no structural variant scheduling)
    t0 = time.perf_counter()
    seen_a: Set[str] = set()
    cores_a: Set[str] = set()
    stats_a = {"attempted": 0, "accepted": 0, "duplicate_rejected": 0, "invalid_geometry_rejected": 0, "verification_failed": 0}
    for i in range(budget):
        stats_a["attempted"] += 1
        try:
            w, _ = generate_composed_wrench_and_extract(seed=50000 + i * 7, wrench_blocked=(i % 2 == 1))
            agreed, dec, _ = solve_composed_world(w)
            if not agreed or dec == SolverDecision.UNKNOWN:
                stats_a["verification_failed"] += 1
                continue
            dna_info = compute_scene_dna(w)
            if dna_info["scene_dna"] in seen_a:
                stats_a["duplicate_rejected"] += 1
                continue
            seen_a.add(dna_info["scene_dna"])
            cores_a.add(dna_info["topology_signature"])
            stats_a["accepted"] += 1
        except Exception:
            stats_a["invalid_geometry_rejected"] += 1
    ms_a = round((time.perf_counter() - t0) * 1000.0, 2)

    # Strategy B: Structure-first coverage-driven WorldForge under exact same candidate budget
    accepted_b, stats_b, ms_b = _generate_structure_first_candidates(budget=budget)
    cores_b = {r["topology_signature"] for r in accepted_b}

    return {
        "matched_candidate_budget": budget,
        "deduplication_engine": "SceneDNA_2.0_unchanged",
        "legacy_generate_and_reject": {
            **stats_a,
            "unique_core_structures": len(cores_a),
            "duplicate_rejection_rate": round(stats_a["duplicate_rejected"] / max(1, stats_a["attempted"]), 4),
            "unique_cores_per_attempt": round(len(cores_a) / max(1, stats_a["attempted"]), 4),
            "latency_ms": ms_a,
        },
        "structure_first_worldforge": {
            **stats_b,
            "unique_core_structures": len(cores_b),
            "duplicate_rejection_rate": round(stats_b["duplicate_rejected"] / max(1, stats_b["attempted"]), 4),
            "unique_cores_per_attempt": round(len(cores_b) / max(1, stats_b["attempted"]), 4),
            "latency_ms": ms_b,
        },
    }


def build_compositional_physics_v2(out_dir: Path, *, budget: int = 96) -> Dict[str, Any]:
    """Generate separate immutable `actuglyph-compositional-physics-v2` with InteractionProof & zero overlap (Sec 14)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    accepted, stats, elapsed_ms = _generate_structure_first_candidates(budget=budget)
    partitions = ("DEV", "EVAL_LOCKED", "DISCOVERY", "CONFIRMATION")
    part_records: Dict[str, List[Dict[str, Any]]] = {p: [] for p in partitions}
    for r in accepted:
        part_records[r["partition"]].append(r)

    contam = check_cross_partition_contamination(part_records)
    if not contam["clean"]:
        raise RuntimeError(f"Cross-partition contamination detected in v2: {contam}")

    pub_jsonl = out_dir / "public_tasks.jsonl"
    priv_jsonl = out_dir / "private_records.jsonl"
    pub_jsonl.write_text("\n".join(json.dumps(r["public_payload"], sort_keys=True) for r in accepted) + "\n", encoding="utf-8")
    priv_jsonl.write_text("\n".join(json.dumps({k: v for k, v in r.items() if k != "public_payload"}, sort_keys=True) for r in accepted) + "\n", encoding="utf-8")

    manifest = {
        "benchmark_id": "actuglyph-compositional-physics-v2",
        "actuglyph_version": __version__,
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generation_strategy": "structure_first_mechanism_grammar_v1",
        "candidate_budget": budget,
        "generation_stats": stats,
        "generation_latency_ms": elapsed_ms,
        "accepted_tasks": len(accepted),
        "interaction_proven_composed_tasks": sum(1 for r in accepted if r["composed_multi_mechanism"]),
        "unique_core_physical_structures": len({r["topology_signature"] for r in accepted}),
        "unique_action_space_structures": len({r["action_signature"] for r in accepted}),
        "unique_dependency_graphs": len({r["dependency_signature"] for r in accepted}),
        "outcome_balance": {
            "FEASIBLE": sum(1 for r in accepted if r["verified_decision"] == "FEASIBLE"),
            "BLOCKED": sum(1 for r in accepted if r["verified_decision"] in ("BLOCKED", "INFEASIBLE")),
        },
        "partition_counts": {p: len(part_records[p]) for p in partitions},
        "cross_partition_contamination_clean": contam["clean"],
        "all_outbound_payloads_blindshield_clean": True,
        "all_visual_answerability_verified": True,
        "public_tasks_sha256": hashlib.sha256(pub_jsonl.read_bytes()).hexdigest(),
        "private_records_sha256": hashlib.sha256(priv_jsonl.read_bytes()).hexdigest(),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return manifest
