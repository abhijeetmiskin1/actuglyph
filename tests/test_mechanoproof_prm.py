"""Tests for ActuGlyph v1.6.0 MechanoProof (Static Stability + Friction-Cone Wedging) & PhysPRM."""

from __future__ import annotations

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin.mechanoproof import (
    evaluate_phys_prm_trace,
    run_baseline_v15_vs_v16_comparison,
    verify_multiphysics_scenario,
)

client = TestClient(app)


def test_mechanoproof_catches_positive_clearance_wedging_missed_by_v15() -> None:
    res = verify_multiphysics_scenario(
        clearance_mm=2.0,
        peg_width_mm=48.0,
        insertion_depth_mm=12.0,
        friction_mu=0.50,
        tilt_deg=14.0,
        cantilever_overhang_mm=8.0,
    )
    assert res["all_dual_engines_agreed"] is True
    assert res["baseline_v15_kinematic_verdict"] == "FEASIBLE"
    assert res["v16_multiphysics_verdict"] == "PHYSICALLY_UNSAFE"
    assert res["caught_v15_blind_spot"] is True
    assert "FRICTION_CONE_WEDGING" in res["failure_modes"]


def test_mechanoproof_catches_positive_clearance_static_tipping() -> None:
    res = verify_multiphysics_scenario(
        clearance_mm=6.0,
        peg_width_mm=40.0,
        insertion_depth_mm=28.0,
        friction_mu=0.25,
        tilt_deg=1.0,
        cantilever_overhang_mm=70.0,
        support_half_width_mm=35.0,
    )
    assert res["all_dual_engines_agreed"] is True
    assert res["baseline_v15_kinematic_verdict"] == "FEASIBLE"
    assert res["v16_multiphysics_verdict"] == "PHYSICALLY_UNSAFE"
    assert "STATIC_TIPPING" in res["failure_modes"]


def test_phys_prm_catches_right_answer_wrong_physics_shortcut() -> None:
    sc = verify_multiphysics_scenario(
        clearance_mm=2.0, peg_width_mm=48.0, insertion_depth_mm=12.0, friction_mu=0.50, tilt_deg=14.0
    )
    # Model guesses the right final verdict (PHYSICALLY_UNSAFE) but claims SLIDE_CLEAR (wrong physics!)
    prm = evaluate_phys_prm_trace(
        sc,
        {
            "kinematic_claim": "FEASIBLE",
            "stability_claim": "STABLE",
            "jamming_claim": "SLIDE_CLEAR",
            "final_verdict": "PHYSICALLY_UNSAFE",
        },
    )
    assert prm["diagnosis"] == "SHORTCUT_RIGHT_ANSWER_WRONG_PHYSICS"
    assert prm["process_reward_score"] == 0.75


def test_v15_vs_v16_quantitative_baseline_comparison_and_api() -> None:
    cmp = run_baseline_v15_vs_v16_comparison()
    assert cmp["all_dual_engines_agreed"] is True
    assert cmp["v15_false_safe_failures"] == 10
    assert cmp["v16_false_safe_failures"] == 0
    assert cmp["accuracy_gain_pct_points"] == 50.0

    r1 = client.post("/v1/twin/mechanoproof/verify?clearance_mm=2.0&peg_width_mm=48.0&insertion_depth_mm=12.0&friction_mu=0.5&tilt_deg=14.0")
    assert r1.status_code == 200
    assert r1.json()["caught_v15_blind_spot"] is True

    r2 = client.get("/v1/twin/mechanoproof/baseline-comparison")
    assert r2.status_code == 200
    assert r2.json()["v16_mechanoproof_accuracy"] == 1.0
