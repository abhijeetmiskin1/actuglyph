"""Physical Intelligence Fingerprint (upgraded FrontierMap) across 10 physical reasoning dimensions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

FINGERPRINT_DIMENSIONS: List[Dict[str, str]] = [
    {"id": "translational_feasibility", "label": "Translational Feasibility", "suite": "determinate"},
    {"id": "rotational_clearance", "label": "Rotational Clearance", "suite": "determinate"},
    {"id": "dependency_planning", "label": "Dependency-Ordered Planning", "suite": "determinate"},
    {"id": "composed_multi_mechanism", "label": "Composed Multi-Mechanism Reasoning", "suite": "determinate"},
    {"id": "physical_mutation_sensitivity", "label": "Physical Mutation Sensitivity (PMS)", "suite": "determinate"},
    {"id": "appearance_invariance", "label": "Appearance Invariance", "suite": "determinate"},
    {"id": "boundary_localization", "label": "Decision Boundary Localization (BoundaryAtlas)", "suite": "determinate"},
    {"id": "minimum_cost_intervention", "label": "Minimum-Cost Intervention (InterventionIQ)", "suite": "determinate"},
    {"id": "tolerance_uncertainty_abstention", "label": "Tolerance & Uncertainty Abstention (ToleranceTwin)", "suite": "uncertainty"},
    {"id": "active_observation_voi", "label": "Active Observation & Value of Information (ViewQuest)", "suite": "uncertainty"},
]


def build_physical_intelligence_fingerprint(
    capability_coverage: Dict[str, Dict[str, Any]],
    real_model_metrics: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Assemble the 10-dimension Physical Intelligence Fingerprint.

    Never fabricates model scores. If `real_model_metrics` is None or contains mock data,
    model performance fields remain explicitly marked AWAITING_REAL_MODEL_EVALUATION.
    """
    has_real_eval = bool(real_model_metrics and not real_model_metrics.get("contains_mock", False))
    dimensions_out: List[Dict[str, Any]] = []

    for dim in FINGERPRINT_DIMENSIONS:
        did = dim["id"]
        cov = capability_coverage.get(did, {"verified_items": 0, "status": "NOT_COVERED"})
        entry: Dict[str, Any] = {
            "dimension_id": did,
            "label": dim["label"],
            "suite_partition": dim["suite"],
            "benchmark_status": cov.get("status", "VERIFIED" if cov.get("verified_items", 0) > 0 else "NOT_COVERED"),
            "verified_items": int(cov.get("verified_items", 0)),
            "model_score": None,
            "model_status": "AWAITING_REAL_MODEL_EVALUATION",
        }
        if has_real_eval and real_model_metrics is not None:
            per_mech = real_model_metrics.get("per_mechanism_accuracy", {})
            if did in per_mech:
                entry["model_score"] = per_mech[did].get("accuracy")
                entry["model_status"] = "MEASURED"
            elif did == "physical_mutation_sensitivity" and real_model_metrics.get("physical_mutation_pairs_n", 0) > 0:
                entry["model_score"] = real_model_metrics.get("physical_mutation_pair_accuracy")
                entry["model_status"] = "MEASURED"
            elif did == "appearance_invariance" and real_model_metrics.get("appearance_pairs_n", 0) > 0:
                entry["model_score"] = real_model_metrics.get("appearance_pair_accuracy")
                entry["model_status"] = "MEASURED"
        dimensions_out.append(entry)

    covered = sum(1 for d in dimensions_out if d["verified_items"] > 0)
    return {
        "schema": "actuglyph.physical_intelligence_fingerprint.v1",
        "dimensions_total": len(dimensions_out),
        "dimensions_benchmark_verified": covered,
        "real_model_evaluation_present": has_real_eval,
        "model_ids": real_model_metrics.get("model_ids", []) if has_real_eval and real_model_metrics else [],
        "dimensions": dimensions_out,
    }


def write_fingerprint_json(fingerprint: Dict[str, Any], out_path: Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(fingerprint, indent=2, sort_keys=True), encoding="utf-8")
    return out_path
