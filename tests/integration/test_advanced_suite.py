"""Integration tests for the 8-capability Advanced Physical Intelligence Suite and Diversity Auditor."""

from __future__ import annotations

import json
from pathlib import Path

from actuglyph.datasets import build_advanced_benchmark_suite
from actuglyph.metrics import audit_structural_diversity


def test_advanced_benchmark_suite_all_8_capabilities(tmp_path: Path) -> None:
    suite_dir = tmp_path / "adv"
    manifest = build_advanced_benchmark_suite(suite_dir, master_seed=2026)

    assert manifest["fingerprint_summary"]["dimensions_total"] == 10
    assert manifest["fingerprint_summary"]["dimensions_benchmark_verified"] == 10
    assert manifest["fingerprint_summary"]["real_model_evaluation_present"] is False

    det = manifest["partitions"]["determinate_suite"]
    assert det["core_factorial"]["verified"] is True
    assert det["composed_multi_mechanism"]["accepted_tasks"] == 4
    assert det["composed_multi_mechanism"]["feasible_count"] == 2
    assert det["composed_multi_mechanism"]["blocked_count"] == 2
    assert det["composed_multi_mechanism"]["all_independently_verified"] is True
    assert det["boundary_atlas"]["sweep_tasks"] > 0
    assert det["intervention_iq"]["candidate_count"] > 0

    unc = manifest["partitions"]["uncertainty_suite"]
    assert unc["strict_partition_separation"] is True
    assert unc["tolerance_twin"]["cases_count"] >= 3
    assert unc["viewquest_obs_to_action"]["initial_image_identical"] is True

    fp = json.loads((suite_dir / "physical_intelligence_fingerprint.json").read_text(encoding="utf-8"))
    assert fp["dimensions_benchmark_verified"] == 10
    assert all(d["model_status"] == "AWAITING_REAL_MODEL_EVALUATION" for d in fp["dimensions"])


def test_diversity_auditor_separates_core_and_auxiliary(tmp_path: Path) -> None:
    suite_dir = tmp_path / "adv"
    build_advanced_benchmark_suite(suite_dir, master_seed=2027)
    div = audit_structural_diversity(suite_dir / "determinate_suite" / "core_factorial")
    assert div["total_tasks"] == 16
    assert div["unique_core_physical_structures"] >= 4
    assert div["unique_parameter_geometries"] >= 8
    assert div["appearance_only_variations"] >= 8
