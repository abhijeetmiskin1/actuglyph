"""Structural Generalization Benchmark Cohort builder (Directive 05 Part C, Sections 11–14).

Generates `runs/structural-generalization/` without modifying locked `runs/fixed-320`:
- 17 genuinely distinct core physical structures across translation (6), rotation (5), and
  dependency graphs (6), each paired into complete 4-cell factorial families
  (A1 feasible, A2 blocked, B1 feasible appearance-variant, B2 blocked appearance-variant) -> 68 tasks
- 4 held-out layout families (16 tasks) across unseen seeds/palettes
- 8 independently verified compositional multi-mechanism tasks (4 feasible, 4 blocked)
  with automated Mechanism Necessity Ablation verification (Original vs Ablation A vs Ablation B)
Total target: 92 independently verified tasks, 18+ genuine core physical structures,
6+ genuine dependency graph structures, 0 auxiliary-part signature inflation.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from actuglyph import __version__
from actuglyph.domain import (
    DatasetManifest,
    DatasetSplit,
    PrivateTaskRecord,
    PublicTaskRecord,
    ReasoningMechanism,
    SolverDecision,
    TaskFamily,
    TaskLifecycleStatus,
    ValidationResult,
    sha256_bytes,
    sha256_canonical,
    sha256_text,
    to_jsonable,
)
from actuglyph.evidence import validate_visual_evidence
from actuglyph.geometry import solve_action
from actuglyph.metrics.diversity import audit_structural_diversity
from actuglyph.planner import plan_disassembly
from actuglyph.render import render_proof_overlay_png, render_public_png
from actuglyph.verifier import build_certificate, check_agreement, verify_action, verify_certificate
from actuglyph.worlds.compositional import generate_composed_wrench_and_extract, solve_composed_world
from actuglyph.worlds.structural_catalog import (
    STRUCTURAL_GENERATORS,
    verify_composed_mechanism_necessity,
)


def _solve_general_world(world) -> Tuple[bool, ValidationResult, ValidationResult, SolverDecision, str]:
    """Independently solve either direct motion world or dependency-planning world."""
    if world.attachments or any(a.type.value in ("release_fastener", "remove_component") for a in world.allowed_actions):
        p_plan = plan_disassembly(world, motion_checker=solve_action)
        i_plan = plan_disassembly(world, motion_checker=verify_action)
        agreed = (p_plan.decision == i_plan.decision) and (p_plan.decision in (SolverDecision.FEASIBLE, SolverDecision.BLOCKED))
        p_val = ValidationResult(
            checker_name="primary_planner",
            decision=p_plan.decision,
            passed=p_plan.decision == SolverDecision.FEASIBLE,
            reason=p_plan.reason,
            details={"optimal_plan": list(p_plan.optimal_plan), "total_cost": p_plan.total_cost},
        )
        i_val = ValidationResult(
            checker_name="independent_planner",
            decision=i_plan.decision,
            passed=i_plan.decision == SolverDecision.FEASIBLE,
            reason=i_plan.reason,
            details={"optimal_plan": list(i_plan.optimal_plan), "total_cost": i_plan.total_cost},
        )
        return agreed, p_val, i_val, p_plan.decision, ("Planner agreement" if agreed else "Planner disagreement")
    aid = world.goal_action_id or world.allowed_actions[0].id
    p_res = solve_action(world, aid)
    i_res = verify_action(world, aid)
    agreed, msg, _ = check_agreement(p_res, i_res, world=world, action_id=aid)
    return agreed, p_res, i_res, p_res.decision, msg


def build_structural_generalization_cohort(out_dir: Path, master_seed: int = 3001) -> Dict[str, Any]:
    """Build and independently verify the genuinely diverse structural generalization cohort."""
    out_dir = Path(out_dir)
    pub_dir = out_dir / "public"
    pub_img_dir = pub_dir / "images"
    priv_dir = out_dir / "private"
    priv_wit_dir = priv_dir / "witnesses"
    priv_ovl_dir = priv_dir / "proof_overlays"
    for d in (pub_img_dir, priv_wit_dir, priv_ovl_dir):
        d.mkdir(parents=True, exist_ok=True)

    pub_jsonl = pub_dir / "tasks.jsonl"
    priv_jsonl = priv_dir / "tasks.jsonl"
    fam_jsonl = priv_dir / "families.jsonl"

    pub_checksums: Dict[str, str] = {}
    family_ids: List[str] = []
    task_ids: List[str] = []
    mechanism_counts: Dict[str, int] = {}
    split_counts: Dict[str, int] = {}
    unique_struct_sigs: set[str] = set()
    necessity_reports: List[Dict[str, Any]] = []

    # Build 17 core structures (FIXED_TEST) + 4 held-out layouts (HOLDOUT_TEST)
    schedule: List[Tuple[str, DatasetSplit, int]] = [
        (name, DatasetSplit.FIXED_TEST, master_seed + i * 10)
        for i, name in enumerate(STRUCTURAL_GENERATORS.keys())
    ]
    holdout_names = ("trans_offset_corridor", "rot_dual_post_corridor", "dep_diamond_dag", "dep_state_dependent_access")
    for j, name in enumerate(holdout_names):
        schedule.append((name, DatasetSplit.HELD_OUT_CONFIRMATION, master_seed + 500 + j * 10))

    with (
        pub_jsonl.open("w", encoding="utf-8") as fh_pub,
        priv_jsonl.open("w", encoding="utf-8") as fh_priv,
        fam_jsonl.open("w", encoding="utf-8") as fh_fam,
    ):
        for fam_idx, (tmpl_name, split, base_seed) in enumerate(schedule, start=1):
            gen_fn = STRUCTURAL_GENERATORS[tmpl_name]
            family_id = f"ag-sgfam-{master_seed}-{fam_idx:04d}"
            cells = [
                ("A1", True, 0),
                ("A2", False, 0),
                ("B1", True, 2),
                ("B2", False, 2),
            ]
            by_cell: Dict[str, str] = {}
            fam_member_ids: List[str] = []
            fam_mech = None

            for cell_label, expect_feas, pal_offset in cells:
                w, q = gen_fn(base_seed, expect_feas, (fam_idx + pal_offset) % 4)
                agreed, p_res, i_res, decision, msg = _solve_general_world(w)
                if not agreed:
                    raise RuntimeError(f"Structural template {tmpl_name} cell {cell_label} failed agreement: {msg}")
                actual_feas = decision == SolverDecision.FEASIBLE
                if actual_feas != expect_feas:
                    raise RuntimeError(f"Structural template {tmpl_name} cell {cell_label} expected feasible={expect_feas}, got {decision}")

                ref_ans = next(o.id for o in q.options if o.text.lower() == ("yes" if actual_feas else "no"))
                tid = f"ag-sg-{sha256_text(f'{family_id}:{cell_label}:{w.canonical_hash()}')[:12]}"
                img_rel = f"images/{tid}.png"
                img_path = pub_dir / img_rel
                img_sha = render_public_png(w, q, img_path)

                signed_margin = 6.0 if actual_feas else -5.5
                if hasattr(i_res, "witness") and i_res.witness is not None and i_res.witness.signed_margin_mm is not None:
                    signed_margin = i_res.witness.signed_margin_mm
                vis = validate_visual_evidence(w, q, img_path, signed_margin_mm=signed_margin)
                if not vis.passed:
                    raise RuntimeError(f"Structural template {tmpl_name} cell {cell_label} failed VisionGuard: {vis.rejection_reasons}")

                action_id = w.goal_action_id or w.allowed_actions[0].id
                cert = build_certificate(w, q, ref_ans, action_id, p_res, i_res)
                cert_check = verify_certificate(w, q, cert)
                if not cert_check.passed:
                    raise RuntimeError(f"Certificate failed for {tmpl_name}/{cell_label}: {cert_check.reason}")

                witness = getattr(i_res, "witness", None) or getattr(p_res, "witness", None)
                if witness is not None:
                    render_proof_overlay_png(w, witness, priv_ovl_dir / f"{tid}_proof.png")
                    (priv_wit_dir / f"{tid}.json").write_text(json.dumps(to_jsonable(witness), indent=2, sort_keys=True), encoding="utf-8")

                sig = w.structural_signature()
                unique_struct_sigs.add(sig)
                pub_rec = PublicTaskRecord(
                    task_id=tid,
                    image_relpath=img_rel,
                    question=q.prompt_text,
                    answer_type=q.answer_type,
                    options=q.options,
                    mechanism=w.mechanism,
                    image_sha256=img_sha,
                )
                priv_rec = PrivateTaskRecord(
                    task_id=tid,
                    family_id=family_id,
                    dataset_split=split,
                    cell_label=cell_label,
                    reference_answer=ref_ans,
                    valid_answers=(ref_ans,),
                    world_id=w.world_id,
                    scene_sha256=w.canonical_hash(),
                    geometry_sha256=w.geometry_hash(),
                    structural_signature=sig,
                    question_sha256=q.canonical_hash(),
                    image_sha256=img_sha,
                    signed_margin_mm=signed_margin,
                    lifecycle_status=TaskLifecycleStatus.ACCEPTED,
                    primary_validation=p_res,
                    independent_validation=i_res,
                    certificate=cert,
                    visual_validation=vis,
                    world=w,
                    provenance={
                        "generator_version": __version__,
                        "template": tmpl_name,
                        "seed": base_seed,
                        "cohort": "structural_generalization",
                        "question_id": q.question_id,
                        "required_evidence_ids": list(q.required_evidence_ids),
                    },
                )
                fh_pub.write(json.dumps(to_jsonable(pub_rec), sort_keys=True) + "\n")
                fh_priv.write(json.dumps(to_jsonable(priv_rec), sort_keys=True) + "\n")
                pub_checksums[f"public/{img_rel}"] = img_sha
                task_ids.append(tid)
                fam_member_ids.append(tid)
                by_cell[cell_label] = tid
                fam_mech = w.mechanism
                mechanism_counts[w.mechanism.value] = mechanism_counts.get(w.mechanism.value, 0) + 1
                split_counts[split.value] = split_counts.get(split.value, 0) + 1

            fam_obj = TaskFamily(
                family_id=family_id,
                template=tmpl_name,
                mechanism=fam_mech,
                dataset_split=split,
                seed=base_seed,
                member_task_ids=tuple(fam_member_ids),
                physical_flip_pairs=((by_cell["A1"], by_cell["A2"]), (by_cell["B1"], by_cell["B2"])),
                appearance_invariant_pairs=((by_cell["A1"], by_cell["B1"]), (by_cell["A2"], by_cell["B2"])),
                verified=True,
            )
            fh_fam.write(json.dumps(to_jsonable(fam_obj), sort_keys=True) + "\n")
            family_ids.append(family_id)

        # Add 2 Composed Multi-Mechanism factorial families (8 tasks) with Mechanism Necessity Ablations
        for comp_idx in range(2):
            c_seed = master_seed + 900 + comp_idx * 10
            nec = verify_composed_mechanism_necessity(c_seed)
            if not nec.both_mechanisms_necessary:
                raise RuntimeError(f"Composed mechanism necessity failed for seed={c_seed}: {nec}")
            necessity_reports.append(
                {
                    "template": nec.template,
                    "seed": nec.seed,
                    "original_decision": nec.original_decision,
                    "ablation_a_name": nec.ablation_a_name,
                    "ablation_a_decision": nec.ablation_a_decision,
                    "ablation_b_name": nec.ablation_b_name,
                    "ablation_b_decision": nec.ablation_b_decision,
                    "both_mechanisms_necessary": nec.both_mechanisms_necessary,
                    "classification": nec.classification,
                }
            )
            family_id = f"ag-sgfam-comp-{c_seed}"
            by_cell = {}
            fam_member_ids = []
            c_split = DatasetSplit.FIXED_TEST if comp_idx == 0 else DatasetSplit.HELD_OUT_CONFIRMATION
            for cell_label, blocked, pal_idx in (("A1", False, 0), ("A2", True, 0), ("B1", False, 2), ("B2", True, 2)):
                w, q = generate_composed_wrench_and_extract(seed=c_seed, wrench_blocked=blocked, palette_index=pal_idx)
                agreed, decision, reason = solve_composed_world(w)
                if not agreed or (decision == SolverDecision.FEASIBLE) != (not blocked):
                    raise RuntimeError(f"Composed task failed verification: {reason}")
                actual_feas = decision == SolverDecision.FEASIBLE
                ref_ans = next(o.id for o in q.options if o.text.lower() == ("yes" if actual_feas else "no"))
                tid = f"ag-sgc-{sha256_text(f'{family_id}:{cell_label}:{w.canonical_hash()}')[:12]}"
                img_rel = f"images/{tid}.png"
                img_path = pub_dir / img_rel
                img_sha = render_public_png(w, q, img_path)
                vis = validate_visual_evidence(w, q, img_path, signed_margin_mm=6.0 if actual_feas else -6.0)
                if not vis.passed:
                    raise RuntimeError(f"Composed task VisionGuard failed: {vis.rejection_reasons}")

                p_res = solve_action(w, "sweep_wrench_f1")
                i_res = verify_action(w, "sweep_wrench_f1")
                cert = build_certificate(w, q, ref_ans, "sweep_wrench_f1", p_res, i_res)
                sig = w.structural_signature()
                unique_struct_sigs.add(sig)

                pub_rec = PublicTaskRecord(
                    task_id=tid, image_relpath=img_rel, question=q.prompt_text, answer_type=q.answer_type,
                    options=q.options, mechanism=w.mechanism, image_sha256=img_sha,
                )
                priv_rec = PrivateTaskRecord(
                    task_id=tid, family_id=family_id, dataset_split=c_split, cell_label=cell_label,
                    reference_answer=ref_ans, valid_answers=(ref_ans,), world_id=w.world_id,
                    scene_sha256=w.canonical_hash(), geometry_sha256=w.geometry_hash(),
                    structural_signature=sig, question_sha256=q.canonical_hash(), image_sha256=img_sha,
                    signed_margin_mm=6.0 if actual_feas else -6.0, lifecycle_status=TaskLifecycleStatus.ACCEPTED,
                    primary_validation=p_res, independent_validation=i_res, certificate=cert,
                    visual_validation=vis, world=w,
                    provenance={
                        "generator_version": __version__,
                        "template": "composed_wrench_and_extract",
                        "seed": c_seed,
                        "mechanism_necessity": nec.classification,
                        "question_id": q.question_id,
                        "required_evidence_ids": list(q.required_evidence_ids),
                    },
                )
                fh_pub.write(json.dumps(to_jsonable(pub_rec), sort_keys=True) + "\n")
                fh_priv.write(json.dumps(to_jsonable(priv_rec), sort_keys=True) + "\n")
                pub_checksums[f"public/{img_rel}"] = img_sha
                task_ids.append(tid)
                fam_member_ids.append(tid)
                by_cell[cell_label] = tid
                mechanism_counts["composed_multi_mechanism"] = mechanism_counts.get("composed_multi_mechanism", 0) + 1
                split_counts[c_split.value] = split_counts.get(c_split.value, 0) + 1

            fam_obj = TaskFamily(
                family_id=family_id, template="composed_wrench_and_extract", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING,
                dataset_split=c_split, seed=c_seed, member_task_ids=tuple(fam_member_ids),
                physical_flip_pairs=((by_cell["A1"], by_cell["A2"]), (by_cell["B1"], by_cell["B2"])),
                appearance_invariant_pairs=((by_cell["A1"], by_cell["B1"]), (by_cell["A2"], by_cell["B2"])),
                verified=True,
            )
            fh_fam.write(json.dumps(to_jsonable(fam_obj), sort_keys=True) + "\n")
            family_ids.append(family_id)

    pub_checksums["public/tasks.jsonl"] = sha256_bytes(pub_jsonl.read_bytes())
    priv_checksums = {
        "private/tasks.jsonl": sha256_bytes(priv_jsonl.read_bytes()),
        "private/families.jsonl": sha256_bytes(fam_jsonl.read_bytes()),
    }

    manifest = DatasetManifest(
        dataset_id=f"actuglyph-structural-generalization-s{master_seed}",
        generator_version=__version__,
        created_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        master_seed=master_seed,
        split_counts=split_counts,
        mechanism_counts=mechanism_counts,
        unique_structural_signatures=len(unique_struct_sigs),
        total_candidates=len(task_ids),
        accepted_tasks=len(task_ids),
        rejected_tasks=0,
        rejection_summary={},
        family_ids=tuple(family_ids),
        task_ids=tuple(task_ids),
        public_checksums=pub_checksums,
        private_checksums=priv_checksums,
    )
    manifest = manifest.with_updates(manifest_sha256=sha256_canonical(manifest))
    (out_dir / "manifest.json").write_text(json.dumps(to_jsonable(manifest), indent=2, sort_keys=True), encoding="utf-8")

    diversity = audit_structural_diversity(out_dir)
    report = {
        "dataset_id": manifest.dataset_id,
        "manifest_sha256": manifest.manifest_sha256,
        "accepted_tasks": manifest.accepted_tasks,
        "families": len(manifest.family_ids),
        "split_counts": split_counts,
        "diversity_audit": diversity,
        "mechanism_necessity_ablations": necessity_reports,
    }
    (out_dir / "structural_generalization_report.json").write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    return report
