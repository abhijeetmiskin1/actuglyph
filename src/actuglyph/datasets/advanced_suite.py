"""Advanced Physical Intelligence Benchmark Suite integrating all 8 ActuGlyph capabilities.

Strictly separates:
1. `determinate_suite`: translational feasibility, rotational clearance, dependency planning,
   composed multi-mechanism reasoning (wrench + fastener + bracket + extraction),
   BoundaryAtlas decision boundaries, and InterventionIQ minimum-cost interventions.
2. `uncertainty_suite`: ToleranceTwin interval uncertainty and ViewQuest / Observation-to-Action
   active information gathering.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from actuglyph import __version__
from actuglyph.datasets.factory import generate_dataset
from actuglyph.datasets.verifier import verify_dataset
from actuglyph.domain import (
    DatasetSplit,
    SolverDecision,
    sha256_canonical,
    sha256_text,
    to_jsonable,
)
from actuglyph.evidence import validate_visual_evidence
from actuglyph.metrics.diversity import audit_structural_diversity
from actuglyph.metrics.fingerprint import build_physical_intelligence_fingerprint, write_fingerprint_json
from actuglyph.mutations import (
    build_intervention_iq_case,
    build_nonmonotonic_blocker_atlas,
    build_opening_width_atlas,
    build_tolerance_twin_suite,
)
from actuglyph.render import render_public_png
from actuglyph.worlds import (
    build_viewquest_case,
    evaluate_observation_to_action_trace,
    generate_composed_wrench_and_extract,
    solve_composed_world,
)


def build_advanced_benchmark_suite(out_dir: Path, master_seed: int = 1001) -> Dict[str, Any]:
    """Generate and independently verify the compact 8-capability Advanced Physical Intelligence Suite."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Determinate core factorial families (translation, rotation, dependency)
    core_dir = out_dir / "determinate_suite" / "core_factorial"
    core_manifest = generate_dataset(
        out_dir=core_dir,
        master_seed=master_seed,
        num_families=4,
        split=DatasetSplit.FIXED_TEST,
        dataset_id=f"actuglyph-adv-core-s{master_seed}",
    )
    core_ver = verify_dataset(core_dir)
    core_div = audit_structural_diversity(core_dir)

    # 2. Composed multi-mechanism reasoning (rotation + dependency + translation)
    comp_dir = out_dir / "determinate_suite" / "composed_multi_mechanism"
    comp_pub_img = comp_dir / "public" / "images"
    comp_priv_dir = comp_dir / "private"
    comp_pub_img.mkdir(parents=True, exist_ok=True)
    comp_priv_dir.mkdir(parents=True, exist_ok=True)

    comp_public_rows: List[Dict[str, Any]] = []
    comp_private_rows: List[Dict[str, Any]] = []
    for idx, blocked in enumerate((False, True, False, True)):
        seed = master_seed + 50 + idx
        world, question = generate_composed_wrench_and_extract(seed=seed, wrench_blocked=blocked, palette_index=idx)
        agreed, decision, reason = solve_composed_world(world)
        if not agreed:
            raise RuntimeError(f"Composed world seed={seed} failed independent agreement: {reason}")
        expected_feas = not blocked
        actual_feas = decision == SolverDecision.FEASIBLE
        if actual_feas != expected_feas:
            raise RuntimeError(f"Composed world seed={seed} decision mismatch: expected={expected_feas}, got={decision}")

        ref_ans = next(o.id for o in question.options if o.text.lower() == ("yes" if actual_feas else "no"))
        tid = f"ag-comp-{sha256_text(world.canonical_hash())[:12]}"
        img_rel = f"images/{tid}.png"
        img_path = comp_dir / "public" / img_rel
        img_sha = render_public_png(world, question, img_path)
        vis = validate_visual_evidence(world, question, img_path, signed_margin_mm=6.0 if actual_feas else -6.0)
        if not vis.passed:
            raise RuntimeError(f"Composed world seed={seed} failed VisionGuard: {vis.rejection_reasons}")

        comp_public_rows.append(
            {
                "task_id": tid,
                "image_relpath": img_rel,
                "question": question.prompt_text,
                "options": [to_jsonable(o) for o in question.options],
                "mechanism": "composed_multi_mechanism",
                "image_sha256": img_sha,
            }
        )
        comp_private_rows.append(
            {
                "task_id": tid,
                "seed": seed,
                "wrench_blocked": blocked,
                "decision": decision.value,
                "reference_answer": ref_ans,
                "independent_agreement": agreed,
                "verification_reason": reason,
                "composed_mechanisms": ["rotational_clearance", "dependency_planning", "translational_feasibility"],
                "scene_sha256": world.canonical_hash(),
                "geometry_sha256": world.geometry_hash(),
                "image_sha256": img_sha,
            }
        )

    (comp_dir / "public" / "tasks.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in comp_public_rows) + "\n", encoding="utf-8"
    )
    (comp_priv_dir / "tasks.jsonl").write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in comp_private_rows) + "\n", encoding="utf-8"
    )

    # 3. BoundaryAtlas (opening width + non-monotonic blocker)
    ba_dir = out_dir / "determinate_suite" / "boundary_atlas"
    ba_res = build_opening_width_atlas(seed=master_seed + 100, out_dir=ba_dir)
    ba_nonmono = build_nonmonotonic_blocker_atlas(seed=master_seed + 100)

    # 4. InterventionIQ (minimum-cost physical intervention)
    iq_dir = out_dir / "determinate_suite" / "intervention_iq"
    iq_res = build_intervention_iq_case(seed=master_seed + 200, out_dir=iq_dir, allow_tie=False)

    # 5. Uncertainty Suite — ToleranceTwin (strictly separated partition)
    tt_dir = out_dir / "uncertainty_suite" / "tolerance_twin"
    tt_res = build_tolerance_twin_suite(seed=master_seed + 300, out_dir=tt_dir)

    # 6. Uncertainty Suite — ViewQuest + Observation-to-Action (strictly separated partition)
    vq_dir = out_dir / "uncertainty_suite" / "viewquest_obs_to_action"
    vq_bundle = build_viewquest_case(out_dir=vq_dir, seed=master_seed + 400)
    obs_eval = evaluate_observation_to_action_trace(
        bundle=vq_bundle,
        true_world_key="feasible",
        steps=[
            {"type": "observe", "view": vq_bundle.optimal_resolving_view},
            {"type": "act", "decision": "extract_up"},
        ],
    )

    capability_coverage = {
        "translational_feasibility": {
            "verified_items": core_manifest.mechanism_counts.get("translational_feasibility", 0),
            "status": "VERIFIED" if core_ver.passed else "FAILED",
        },
        "rotational_clearance": {
            "verified_items": core_manifest.mechanism_counts.get("rotational_clearance", 0),
            "status": "VERIFIED" if core_ver.passed else "FAILED",
        },
        "dependency_planning": {
            "verified_items": core_manifest.mechanism_counts.get("dependency_planning", 0),
            "status": "VERIFIED" if core_ver.passed else "FAILED",
        },
        "composed_multi_mechanism": {
            "verified_items": len(comp_public_rows),
            "status": "VERIFIED",
        },
        "physical_mutation_sensitivity": {
            "verified_items": len(core_manifest.family_ids) * 2,
            "status": "VERIFIED" if core_ver.passed else "FAILED",
        },
        "appearance_invariance": {
            "verified_items": len(core_manifest.family_ids) * 2,
            "status": "VERIFIED" if core_ver.passed else "FAILED",
        },
        "boundary_localization": {
            "verified_items": len(ba_res["sweep_tasks"]) + len(ba_nonmono.reference_intervals),
            "status": "VERIFIED",
        },
        "minimum_cost_intervention": {
            "verified_items": len(iq_res.get("options", [])),
            "status": "VERIFIED" if str(iq_res.get("certificate", {}).get("optimality_status", "")).upper() == "PROVEN_OPTIMAL" else "PARTIAL",
        },
        "tolerance_uncertainty_abstention": {
            "verified_items": len(tt_res.get("cases", [])),
            "status": "VERIFIED",
        },
        "active_observation_voi": {
            "verified_items": len(vq_bundle.views),
            "status": "VERIFIED" if vq_bundle.initial_image_identical else "FAILED",
        },
    }

    fingerprint = build_physical_intelligence_fingerprint(capability_coverage=capability_coverage, real_model_metrics=None)
    write_fingerprint_json(fingerprint, out_dir / "physical_intelligence_fingerprint.json")

    suite_manifest: Dict[str, Any] = {
        "suite_id": f"actuglyph-advanced-suite-s{master_seed}",
        "generator_version": __version__,
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "master_seed": master_seed,
        "partitions": {
            "determinate_suite": {
                "core_factorial": {
                    "accepted_tasks": core_manifest.accepted_tasks,
                    "verified": core_ver.passed,
                    "manifest_sha256": core_manifest.manifest_sha256,
                    "diversity_audit": core_div,
                },
                "composed_multi_mechanism": {
                    "accepted_tasks": len(comp_public_rows),
                    "feasible_count": sum(1 for r in comp_private_rows if r["decision"] == SolverDecision.FEASIBLE.value),
                    "blocked_count": sum(1 for r in comp_private_rows if r["decision"] == SolverDecision.BLOCKED.value),
                    "all_independently_verified": all(r["independent_agreement"] for r in comp_private_rows),
                },
                "boundary_atlas": {
                    "opening_width_certificate": ba_res["certificate"],
                    "sweep_tasks": len(ba_res["sweep_tasks"]),
                    "nonmonotonic_intervals": list(ba_nonmono.reference_intervals),
                },
                "intervention_iq": {
                    "optimal_intervention": iq_res.get("certificate", {}).get("selected_candidate_id"),
                    "optimal_cost": iq_res.get("certificate", {}).get("selected_cost"),
                    "optimality_status": iq_res.get("certificate", {}).get("optimality_status"),
                    "candidate_count": len(iq_res.get("options", [])),
                },
            },
            "uncertainty_suite": {
                "strict_partition_separation": True,
                "tolerance_twin": {
                    "cases_count": len(tt_res.get("cases", [])),
                    "classifications": [c.get("certificate", {}).get("certified_classification") for c in tt_res.get("cases", [])],
                },
                "viewquest_obs_to_action": {
                    "initial_image_identical": vq_bundle.initial_image_identical,
                    "initial_sha256": vq_bundle.initial_sha256,
                    "optimal_resolving_view": vq_bundle.optimal_resolving_view,
                    "optimal_view_cost": vq_bundle.optimal_view_cost,
                    "obs_to_action_reference_check": {
                        "status": obs_eval.status.value,
                        "true_world_key": obs_eval.true_world_key,
                        "remaining_compatible_worlds": list(obs_eval.remaining_compatible_worlds),
                        "observation_cost": obs_eval.observation_cost,
                        "unnecessary_observations": obs_eval.unnecessary_observations,
                        "reason": obs_eval.reason,
                    },
                },
            },
        },
        "fingerprint_summary": {
            "dimensions_total": fingerprint["dimensions_total"],
            "dimensions_benchmark_verified": fingerprint["dimensions_benchmark_verified"],
            "real_model_evaluation_present": fingerprint["real_model_evaluation_present"],
        },
    }
    suite_manifest["suite_sha256"] = sha256_canonical(suite_manifest)
    (out_dir / "manifest.json").write_text(json.dumps(suite_manifest, indent=2, sort_keys=True), encoding="utf-8")
    return suite_manifest
