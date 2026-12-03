"""Directive 25 (PACER 2.1) Independent Scientific Validation Tests (Workstreams A–F)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin import (
    audit_blindshield_all_channels,
    build_leakage_controlled_v3_benchmark,
    compute_sim_to_real_discrepancy,
    export_pacer_failure_certificate,
    run_five_strategy_worldforge_benchmark,
    verify_compositional_physics_benchmark,
    verify_pacer_21_certificate_strict,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_workstreams_a_and_b_zero_overlap_v3_clean_and_canonical_diversity(tmp_path: Path) -> None:
    mf = build_leakage_controlled_v3_benchmark(REPO_ROOT, tmp_path / "v3-clean")
    assert mf["accepted_tasks"] >= 40
    assert mf["overlap_with_v1_and_v2"] == 0
    assert mf["cross_partition_contamination_clean"] is True
    assert mf["all_outbound_payloads_blindshield_clean"] is True
    # Genuine canonical label-invariant action & dependency diversity >= 12 (up from 6 in v2)
    assert mf["canonical_label_invariant_action_structures"] >= 12
    assert mf["canonical_label_invariant_dependency_graphs"] >= 12

    ver = verify_compositional_physics_benchmark(tmp_path / "v3-clean")
    assert ver["valid"] is True
    assert ver["blindshield_failures"] == 0


def test_workstream_c_five_strategy_worldforge_with_95ci() -> None:
    res = run_five_strategy_worldforge_benchmark(budget=32, seeds=(11, 22, 33))
    assert res["state_space_size"] == 80
    assert len(res["results"]) == 5
    for st in (
        "uniform_random",
        "stratified_bracket",
        "latin_hypercube_strided",
        "coverage_guided_structure_first",
        "novelty_weighted_adaptive",
    ):
        assert len(res["results"][st]["ci95_accepted"]) == 2
    assert res["results"]["coverage_guided_structure_first"]["mean_duplicate_rate"] == 0.0
    assert res["results"]["coverage_guided_structure_first"]["mean_accepted"] > res["results"]["uniform_random"]["mean_accepted"]


def test_workstream_d_pacer21_strict_schema_rejects_incomplete_certificate() -> None:
    cert = export_pacer_failure_certificate(template="battery_bay", seed=42, base_margin_mm=6.0)
    ok = verify_pacer_21_certificate_strict(cert)
    assert ok["schema_complete"] is True
    assert ok["verified"] is True

    incomplete = dict(cert)
    incomplete.pop("held_out_confirmation")
    bad = verify_pacer_21_certificate_strict(incomplete)
    assert bad["schema_complete"] is False
    assert "held_out_confirmation" in bad["missing_required_fields"]
    assert bad["verified"] is False


def test_workstreams_e_and_f_blindshield_8_channels_and_sim_to_real() -> None:
    bs = audit_blindshield_all_channels()
    assert bs["all_channels_clean"] is True
    assert len(bs["channels"]) == 8
    assert bs["channels"]["8_telemetry_sanitization"]["clean"] is True

    no_rig = compute_sim_to_real_discrepancy(sim_clearance_mm=6.0, measured_clearance_mm=None, sim_decision="FEASIBLE", observed_hardware_decision=None)
    assert no_rig["hardware_validation_status"] == "NOT_EXECUTED_NO_PHYSICAL_RIG_ATTACHED"

    measured = compute_sim_to_real_discrepancy(sim_clearance_mm=6.0, measured_clearance_mm=5.85, sim_decision="FEASIBLE", observed_hardware_decision="FEASIBLE", evidence_tier="SENSOR")
    assert measured["hardware_validation_status"] == "MEASURED_DISCREPANCY_RECORDED"
    assert measured["clearance_discrepancy_mm"] == 0.15
    assert measured["decision_agreement"] is True


def test_overlap_48_forensics_behavioral_diversity_and_calibration() -> None:
    from actuglyph.twin import (
        evaluate_pacer_21_calibration,
        investigate_48_overlapping_scenes,
        measure_behavioral_and_causal_diversity,
    )

    ov = investigate_48_overlapping_scenes(REPO_ROOT)
    assert ov["available"] is True
    assert ov["overlap_count"] == 48

    bd = measure_behavioral_and_causal_diversity(REPO_ROOT)
    assert bd["cohorts"]["compositional-physics-v3-clean"]["canonical_action_structures"] == 32
    assert bd["cohorts"]["compositional-physics-v3-clean"]["canonical_dependency_graphs"] == 20

    cal = evaluate_pacer_21_calibration()
    assert cal["tamper_detection_precision"] == 1.0
    assert cal["tamper_detection_recall"] == 1.0


def test_pacer_v21_api_routes() -> None:
    client = TestClient(app)
    assert client.get("/v1/twin/pacer-v21/worldforge-5?budget=16").status_code == 200
    assert client.get("/v1/twin/pacer-v21/blindshield-channels").json()["all_channels_clean"] is True
    assert client.get("/v1/twin/compositional-v3-clean").json()["valid"] is True
