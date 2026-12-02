"""Physical Intelligence Fingerprint (upgraded FrontierMap) with explicit 3-tier reporting separation.

Strictly separates:
- BENCHMARK_COVERAGE (deterministic task generation coverage)
- REFERENCE_VERIFICATION (deterministic dual-engine / certificate verification)
- MODEL_CAPABILITY_MEASUREMENT (actual non-mock vision model inference scores ONLY)
"""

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

    Never fabricates model scores or conflates benchmark coverage with AI model capability.
    """
    has_real_eval = bool(real_model_metrics and not real_model_metrics.get("contains_mock", False))
    dimensions_out: List[Dict[str, Any]] = []

    for dim in FINGERPRINT_DIMENSIONS:
        did = dim["id"]
        cov = capability_coverage.get(did, {"verified_items": 0, "status": "NOT_COVERED"})
        v_items = int(cov.get("verified_items", 0))
        ref_status = cov.get("status", "VERIFIED" if v_items > 0 else "NOT_COVERED")
        entry: Dict[str, Any] = {
            "dimension_id": did,
            "label": dim["label"],
            "suite_partition": dim["suite"],
            "BENCHMARK_COVERAGE": {"covered": v_items > 0, "items": v_items},
            "REFERENCE_VERIFICATION": {"status": ref_status, "verified_items": v_items},
            "MODEL_CAPABILITY_MEASUREMENT": {
                "status": "AWAITING_REAL_MODEL_EVALUATION",
                "score": None,
                "note": "Requires actual non-mock vision model inference; benchmark coverage is not a model score.",
            },
            # Legacy flat aliases preserved for backward compatibility
            "benchmark_status": ref_status,
            "verified_items": v_items,
            "model_score": None,
            "model_status": "AWAITING_REAL_MODEL_EVALUATION",
        }
        if has_real_eval and real_model_metrics is not None:
            per_mech = real_model_metrics.get("per_mechanism_accuracy", {})
            score = None
            if did in per_mech:
                score = per_mech[did].get("accuracy")
            elif did == "physical_mutation_sensitivity" and real_model_metrics.get("physical_mutation_pairs_n", 0) > 0:
                score = real_model_metrics.get("physical_mutation_pair_accuracy")
            elif did == "appearance_invariance" and real_model_metrics.get("appearance_pairs_n", 0) > 0:
                score = real_model_metrics.get("appearance_pair_accuracy")
            if score is not None:
                entry["MODEL_CAPABILITY_MEASUREMENT"] = {"status": "MEASURED", "score": score}
                entry["model_score"] = score
                entry["model_status"] = "MEASURED"
        dimensions_out.append(entry)

    covered = sum(1 for d in dimensions_out if d["BENCHMARK_COVERAGE"]["covered"])
    ref_verified = sum(1 for d in dimensions_out if d["REFERENCE_VERIFICATION"]["status"] == "VERIFIED")
    model_measured = sum(1 for d in dimensions_out if d["MODEL_CAPABILITY_MEASUREMENT"]["status"] == "MEASURED")
    return {
        "schema": "actuglyph.physical_intelligence_fingerprint.v2",
        "reporting_tiers": {
            "BENCHMARK_COVERAGE": f"{covered}/{len(dimensions_out)} dimensions covered by generated tasks",
            "REFERENCE_VERIFICATION": f"{ref_verified}/{len(dimensions_out)} dimensions independently verified",
            "MODEL_CAPABILITY_MEASUREMENT": (
                f"{model_measured}/{len(dimensions_out)} dimensions measured on real models"
                if has_real_eval
                else "0/10 dimensions measured (AWAITING_REAL_MODEL_EVALUATION — no real model evaluated yet)"
            ),
        },
        "dimensions_total": len(dimensions_out),
        "dimensions_benchmark_verified": ref_verified,
        "dimensions_model_measured": model_measured,
        "real_model_evaluation_present": has_real_eval,
        "model_ids": real_model_metrics.get("model_ids", []) if has_real_eval and real_model_metrics else [],
        "dimensions": dimensions_out,
    }


def write_fingerprint_json(fingerprint: Dict[str, Any], out_path: Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(fingerprint, indent=2, sort_keys=True), encoding="utf-8")
    return out_path
