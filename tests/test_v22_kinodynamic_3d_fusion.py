"""Regression tests for ActuGlyph v2.2.0 KinodynamicShield 2.0 (3D Hyperplane + Multi-Frame Fusion + Torque Envelope)."""

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin.kinodynamic_shield import (
    certify_vla_action_chunk,
    run_v20_vs_v21_kinodynamic_benchmark,
)


def test_v22_3d_hyperplane_and_fusion_boosts_productivity_with_zero_crashes():
    # Compare 1D conservative vs 3D oblique (45 deg) + multi-frame sensor fusion
    r1d = certify_vla_action_chunk(
        initial_clearance_mm=50.0,
        proposed_velocities_mps=[0.80, 0.80, 0.70, 0.60],
        vla_latency_ms=120.0,
        sensor_uncertainty_mm=10.0,
        approach_angle_deg=0.0,
        multi_frame_fusion_gain=0.0,
    )
    r3d = certify_vla_action_chunk(
        initial_clearance_mm=50.0,
        proposed_velocities_mps=[0.80, 0.80, 0.70, 0.60],
        vla_latency_ms=120.0,
        sensor_uncertainty_mm=10.0,
        approach_angle_deg=45.0,
        multi_frame_fusion_gain=1.5,
    )
    assert r1d["dual_engine_exact_agreement"] is True
    assert r3d["dual_engine_exact_agreement"] is True
    assert r3d["productivity_metrics"]["retained_progress_pct"] > r1d["productivity_metrics"]["retained_progress_pct"] + 40.0
    assert r3d["steps"][-1]["fused_uncertainty_mm"] < r3d["steps"][0]["fused_uncertainty_mm"]
    assert r3d["steps"][0]["preserved_tangential_velocity_mps"] > 0.5


def test_v22_articulated_torque_envelope_downrates_impossible_braking():
    # Heavy 15 kg payload on 0.5 m arm with 80 Nm torque cap -> max torque-feasible decel = 80/(15*0.5) - 9.81 = 0.857 m/s^2 < 2.5
    r = certify_vla_action_chunk(
        initial_clearance_mm=100.0,
        proposed_velocities_mps=[0.70, 0.70],
        vla_latency_ms=100.0,
        max_decel_mps2=2.5,
        effective_mass_kg=15.0,
        joint_torque_limit_nm=80.0,
        lever_arm_m=0.50,
    )
    assert r["parameters"]["torque_limited_braking"] is True
    assert r["parameters"]["effective_decel_mps2"] < 1.0
    assert r["dual_engine_exact_agreement"] is True


def test_v22_benchmark_beats_v21_on_retained_motion_with_zero_crashes():
    b = run_v20_vs_v21_kinodynamic_benchmark()
    assert b["v22_false_safe_crashes"] == 0
    assert b["v22_dual_engine_exact_agreement"] == "24/24"
    assert b["v22_avg_retained_motion_pct"] > b["avg_retained_motion_on_projected_pct"] + 45.0
    assert b["productivity_gain_v21_to_v22_pct_points"] > 45.0

    client = TestClient(app)
    resp = client.post(
        "/v1/twin/kinodynamic/certify-chunk",
        json={"initial_clearance_mm": 55.0, "approach_angle_deg": 45.0, "multi_frame_fusion_gain": 1.5},
    )
    assert resp.status_code == 200
    assert resp.json()["dual_engine_exact_agreement"] is True
