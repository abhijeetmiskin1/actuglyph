"""Targeted mathematical & integration tests for ActuGlyph v1.4.0-rc.1 Spatial Intelligence & Active Perception Studio."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin import (
    COUNTEREXAMPLE_REALIZATION_FOUND,
    Cuboid3D,
    MovingBodyExtents,
    OUTCOME_GOAL_REACHED,
    OUTCOME_INFORMATIVE_OBS,
    OUTCOME_INSUFFICIENT_EVIDENCE,
    OUTCOME_UNJUSTIFIED_CONFIDENT,
    OUTCOME_UNNECESSARY_OBS,
    ObstacleUncertainty,
    ROBUST_PATH_VERIFIED,
    ROBUST_UNKNOWN,
    STATUS_NO_PATH_GRAPH,
    STATUS_OPTIMAL_IN_GRAPH,
    UncertaintyContract,
    VERIF_OPTIMALITY_INDEPENDENT,
    analyze_path_robustness,
    body_in_workspace_bounds,
    build_standard_ambiguous_pair,
    compare_certified_routes,
    evaluate_active_perception_step,
    find_max_guaranteed_clearance,
    plan_certified_3d_path,
    plan_robust_3d_path,
    select_min_informative_observation,
    verify_observational_equivalence,
    verify_path_optimality_independent,
    verify_robust_path_certificate,
)


def test_whole_body_containment_and_independent_dijkstra_optimality() -> None:
    ext = MovingBodyExtents(-5.0, 25.0, -10.0, 10.0, -5.0, 5.0)
    bounds = ((0.0, 100.0), (-60.0, 60.0), (-20.0, 40.0))

    assert body_in_workspace_bounds((90.0, 0.0, 0.0), ext, bounds) is False
    assert body_in_workspace_bounds((70.0, 0.0, 0.0), ext, bounds) is True

    out_of_bounds = plan_certified_3d_path("asym", ext, (10.0, 0.0, 0.0), (90.0, 0.0, 0.0), [], bounds, step_mm=20.0)
    assert out_of_bounds["optimality_classification"] == STATUS_NO_PATH_GRAPH
    assert "OUT_OF_WORKSPACE_BOUNDS" in out_of_bounds["termination_reason"]

    ext_c = MovingBodyExtents.centered(20.0, 20.0, 14.0)
    bounds_c = ((-40.0, 160.0), (-80.0, 80.0), (-20.0, 60.0))
    wall = [Cuboid3D("w", 60.0, 0.0, 10.0, 20.0, 50.0, 30.0)]
    cert = plan_certified_3d_path("c", ext_c, (0.0, 0.0, 10.0), (120.0, 0.0, 10.0), wall, bounds_c, step_mm=20.0, algorithm="astar")
    assert cert["optimality_classification"] == STATUS_OPTIMAL_IN_GRAPH

    opt_check = verify_path_optimality_independent(cert, ext_c, wall, bounds_c)
    assert opt_check["optimality_verified"] is True
    assert opt_check["verification_classification"] == VERIF_OPTIMALITY_INDEPENDENT


def test_route_intelligence_binary_search_and_comparison() -> None:
    ext = MovingBodyExtents.centered(20.0, 20.0, 14.0)
    bounds = ((-40.0, 160.0), (-100.0, 100.0), (-20.0, 80.0))
    wall = [Cuboid3D("w", 60.0, 0.0, 10.0, 20.0, 60.0, 30.0)]

    max_clr = find_max_guaranteed_clearance("p", ext, (0, 0, 10), (120, 0, 10), wall, bounds, [2.0, 6.0, 10.0, 16.0, 24.0])
    assert max_clr["best_verified_clearance_mm"] is not None
    assert max_clr["best_verified_clearance_mm"] >= 6.0
    assert max_clr["search_calls"] <= 3

    cmp_res = compare_certified_routes("p", ext, (0, 0, 10), (120, 0, 10), wall, bounds)
    assert len(cmp_res["routes"]) == 4
    assert len(cmp_res["non_dominated_objectives"]) >= 1


def test_robust_twin_enclosure_counterexample_and_tampered_rejection() -> None:
    ext = MovingBodyExtents.centered(24.0, 24.0, 16.0)
    bounds = ((-40.0, 180.0), (-100.0, 100.0), (-20.0, 80.0))
    obs = [Cuboid3D("side_wall", 60.0, 28.0, 10.0, 24.0, 20.0, 30.0)]
    nominal_path = [[0.0, 0.0, 10.0], [120.0, 0.0, 10.0]]

    contract = UncertaintyContract(
        moving_dim_tol_x_mm=2.0,
        moving_dim_tol_y_mm=2.0,
        moving_dim_tol_z_mm=2.0,
        obstacle_tolerances=(ObstacleUncertainty("side_wall", pos_tol_y_mm=8.0, dim_tol_y_mm=2.0),),
    )
    analysis = analyze_path_robustness("p", ext, nominal_path, obs, bounds, contract, clearance_mm=2.0)
    assert analysis["nominal_feasible"] is True
    assert analysis["robust_enclosure_clear"] is False
    assert analysis["classification"] == COUNTEREXAMPLE_REALIZATION_FOUND
    assert analysis["counterexample_realization"] is not None

    bad_contract = UncertaintyContract(independence_model="correlated_gaussian")
    unk = analyze_path_robustness("p", ext, nominal_path, obs, bounds, bad_contract)
    assert unk["classification"] == ROBUST_UNKNOWN

    rcert = plan_robust_3d_path("p", ext, (0, 0, 10), (120, 0, 10), obs, bounds, contract, step_mm=20.0, clearance_mm=2.0)
    assert rcert["verification_classification"] == ROBUST_PATH_VERIFIED
    assert verify_robust_path_certificate(rcert, "p", ext, obs, bounds, contract)["verified"] is True

    tighter_contract = UncertaintyContract(
        moving_dim_tol_y_mm=20.0,
        obstacle_tolerances=(ObstacleUncertainty("side_wall", pos_tol_y_mm=25.0),),
    )
    assert verify_robust_path_certificate(rcert, "p", ext, obs, bounds, tighter_contract)["verified"] is False


def test_viewforge_pixel_equivalence_active_perception_and_api() -> None:
    w_clear, w_block = build_standard_ambiguous_pair(0)
    eq = verify_observational_equivalence(w_clear, w_block, "top")
    assert eq["pixels_identical"] is True
    assert eq["genuinely_ambiguous"] is True
    assert eq["answer_a"] == "FEASIBLE" and eq["answer_b"] == "BLOCKED"

    sel = select_min_informative_observation([w_clear, w_block], ["top", "front", "side", "isometric"])
    assert sel["status"] == OUTCOME_INFORMATIVE_OBS
    assert sel["recommended_view"] == "front"

    assert evaluate_active_perception_step([w_clear, w_block], "top", "decide", proposed_answer="FEASIBLE")["outcome"] == OUTCOME_UNJUSTIFIED_CONFIDENT
    assert evaluate_active_perception_step([w_clear, w_block], "top", "request_view", requested_view="front")["outcome"] == OUTCOME_INFORMATIVE_OBS
    assert evaluate_active_perception_step([w_clear, w_block], "top", "request_view", requested_view="top")["outcome"] == OUTCOME_INSUFFICIENT_EVIDENCE
    assert evaluate_active_perception_step([w_clear], "front", "request_view", requested_view="side")["outcome"] == OUTCOME_UNNECESSARY_OBS
    assert evaluate_active_perception_step([w_clear], "front", "decide", proposed_answer="FEASIBLE")["outcome"] == OUTCOME_GOAL_REACHED

    client = TestClient(app)
    assert client.post("/v1/twin/pathforge/compare-routes", json={}).status_code == 200
    r_rb = client.post("/v1/twin/robust/plan", json={})
    assert r_rb.status_code == 200 and r_rb.json()["independent_audit"]["verified"] is True
    r_vf = client.get("/v1/twin/viewforge/demo?seed_idx=0")
    assert r_vf.status_code == 200 and r_vf.json()["observational_equivalence"]["genuinely_ambiguous"] is True

    cr = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "viewer_role": "evaluator"})
    b = client.get(f"/v1/twin/scenes/{cr.json()['session_id']}/export/experiment-bundle")
    assert b.status_code == 200
    assert "public_task_package" in b.json() and "evaluator_evidence_package" in b.json()

    pb = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "viewer_role": "public_blind"})
    assert client.get(f"/v1/twin/scenes/{pb.json()['session_id']}/export/experiment-bundle").status_code == 403

    root = Path(__file__).resolve().parents[2]
    mv_manifest = json.loads((root / "runs" / "multiview-spatial-v1" / "manifest.json").read_text(encoding="utf-8"))
    assert mv_manifest["task_count"] == 24 and mv_manifest["ambiguous_pixel_identical_tasks"] == 16
    vjs = (root / "web" / "js" / "twin" / "viewer3d.js").read_text(encoding="utf-8")
    assert "clipPolyNearPlane" in vjs and "setUncertaintyEnvelopes" in vjs
    assert vjs.count("{") == vjs.count("}")
