"""Integration tests for Structural Generalization Cohort, Mechanism Necessity, 3-tier Fingerprint, and 10-stage Demo."""

from __future__ import annotations

from pathlib import Path

from actuglyph.datasets import build_structural_generalization_cohort, verify_dataset
from actuglyph.metrics import build_physical_intelligence_fingerprint
from actuglyph.worlds.structural_catalog import verify_composed_mechanism_necessity


def test_structural_generalization_cohort_and_necessity(tmp_path: Path) -> None:
    out_dir = tmp_path / "sg"
    report = build_structural_generalization_cohort(out_dir, master_seed=3001)

    assert report["accepted_tasks"] == 92
    assert report["families"] == 23
    div = report["diversity_audit"]
    assert div["unique_core_physical_structures"] >= 18
    assert div["unique_dependency_graphs"] >= 6
    assert div["signature_inflation_from_auxiliary_components"] == 0
    assert div["composed_multi_mechanism_tasks"] == 8

    ver = verify_dataset(out_dir)
    assert ver.passed, f"Verification failed: {ver.errors}"
    assert ver.checked_tasks == 92
    assert ver.checked_certificates == 92

    assert all(r["both_mechanisms_necessary"] for r in report["mechanism_necessity_ablations"])


def test_mechanism_necessity_ablation_standalone() -> None:
    rep = verify_composed_mechanism_necessity(seed=4242)
    assert rep.both_mechanisms_necessary is True
    assert rep.original_decision == "BLOCKED"
    assert rep.ablation_a_decision == "FEASIBLE"
    assert rep.ablation_b_decision == "BLOCKED"
    assert rep.classification == "VERIFIED_COMPOSITIONAL_NECESSARY"


def test_fingerprint_3_tier_reporting_separation() -> None:
    fp = build_physical_intelligence_fingerprint(
        capability_coverage={"translational_feasibility": {"verified_items": 8, "status": "VERIFIED"}},
        real_model_metrics=None,
    )
    assert "BENCHMARK_COVERAGE" in fp["reporting_tiers"]
    assert "REFERENCE_VERIFICATION" in fp["reporting_tiers"]
    assert "MODEL_CAPABILITY_MEASUREMENT" in fp["reporting_tiers"]
    assert fp["dimensions_model_measured"] == 0
    assert fp["real_model_evaluation_present"] is False
