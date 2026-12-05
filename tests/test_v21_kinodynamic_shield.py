"""Regression & baseline-comparison tests for ActuGlyph v2.1.0 KinodynamicShield."""

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.mcp_server import handle_mcp_request
from actuglyph.twin.kinodynamic_shield import (
    certify_vla_action_chunk,
    run_v20_vs_v21_kinodynamic_benchmark,
)


def test_kinodynamic_catches_v20_high_latency_crash_and_projects_safe_chunk():
    # Static clearance +50 mm looks safe to v2.0.0, but at 0.85 m/s + 130 ms latency
    # braking distance exceeds 250 mm -> guaranteed crash without KinodynamicShield.
    res = certify_vla_action_chunk(
        initial_clearance_mm=50.0,
        proposed_velocities_mps=[0.85, 0.85, 0.75, 0.65],
        vla_latency_ms=130.0,
        effective_mass_kg=4.0,
        iso_max_force_n=220.0,
        sensor_uncertainty_mm=6.0,
    )
    assert res["v20_static_baseline_verdict"] == "ALLOW_ACTUATION"
    assert res["v21_kinodynamic_verdict"] == "PROJECT_SAFE_CHUNK"
    assert res["caught_v20_dynamic_blind_spot"] is True
    assert res["dual_engine_exact_agreement"] is True
    assert res["violations_in_nominal_chunk"]["ssm_braking_latency"] is True
    assert res["productivity_metrics"]["certified_safe_travel_mm"] > 0.0
    assert all(s["projected_certified_safe"] and s["dual_engine_agreed"] for s in res["steps"])
    assert len(res["kinodynamic_certificate_sha256"]) == 64


def test_kinodynamic_enforces_iso_pfl_contact_force_cap():
    # Plenty of distance (320 mm), but 14 kg payload at 0.65 m/s exceeds 140 N ISO PFL limit.
    res = certify_vla_action_chunk(
        initial_clearance_mm=320.0,
        proposed_velocities_mps=[0.65, 0.65, 0.65],
        vla_latency_ms=50.0,
        effective_mass_kg=14.0,
        iso_max_force_n=140.0,
    )
    assert res["violations_in_nominal_chunk"]["pfl_contact_force"] is True
    assert res["v21_kinodynamic_verdict"] == "PROJECT_SAFE_CHUNK"
    assert res["dual_engine_exact_agreement"] is True
    assert all(s["safe_peak_force_n"] <= 140.0 + 1e-6 for s in res["steps"])
    assert res["steps"][0]["binding_constraint"] == "ISO_PFL_CONTACT_FORCE"


def test_v20_vs_v21_24_scenario_benchmark_and_routes_and_mcp():
    bench = run_v20_vs_v21_kinodynamic_benchmark()
    assert bench["total_scenarios"] == 24
    assert bench["v20_false_safe_crashes"] == 14
    assert bench["v21_false_safe_crashes"] == 0
    assert bench["v21_kinodynamic_accuracy"] == 1.0
    assert bench["v21_dual_engine_exact_agreement"] == "24/24"
    assert bench["v21_productive_safe_projections"] == 14
    assert bench["avg_retained_motion_on_projected_pct"] > 0.0

    # Verify FastAPI routes
    client = TestClient(app)
    r_chunk = client.post("/v1/twin/kinodynamic/certify-chunk", json={"initial_clearance_mm": 60.0})
    assert r_chunk.status_code == 200
    assert r_chunk.json()["dual_engine_exact_agreement"] is True

    r_bench = client.get("/v1/twin/kinodynamic/benchmark")
    assert r_bench.status_code == 200
    assert r_bench.json()["v21_false_safe_crashes"] == 0

    # Verify 6th MCP Physics Oracle tool
    tools_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert "certify_vla_kinodynamic_chunk" in names
    assert len(names) == 6

    call_resp = handle_mcp_request({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": "certify_vla_kinodynamic_chunk", "arguments": {"initial_clearance_mm": 50.0, "vla_latency_ms": 130.0}},
    })
    assert call_resp["result"]["structuredContent"]["dual_engine_exact_agreement"] is True
