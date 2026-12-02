"""Comprehensive integration & mathematical correctness tests for ActuGlyph v1.3.0-rc.1 Spatial Intelligence Workstation."""

from __future__ import annotations

import base64
import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin import (
    Cuboid3D,
    EVENT_COLLISION_INTERVAL,
    EVENT_FIRST_CONTACT_CERTIFIED,
    EVENT_MOTION_COMPLETE,
    EVENT_UNKNOWN,
    MovingBodyExtents,
    POLICY_PENETRATION_FORBIDDEN,
    POLICY_TOUCHING_FORBIDDEN,
    STATUS_NO_PATH_GRAPH,
    STATUS_OPTIMAL_IN_GRAPH,
    STATUS_SEARCH_LIMIT,
    STATUS_VERIFIED_FEASIBLE,
    compute_clearance_slice,
    expand_obstacle_cspace,
    plan_certified_3d_path,
    solve_3d_cuboid_translation,
    validate_glb_bytes,
    validate_gltf_export,
    verify_3d_cuboid_translation_cspace,
    verify_path_certificate,
)


def test_certified_3d_comprehensive_fixtures_and_earliest_event() -> None:
    tgt = Cuboid3D("t", 0, 0, 0, 20, 20, 20)
    # Two obstacles in reverse order: obs_near at y=50, obs_far at y=90
    obs_far = Cuboid3D("obs_far", 0, 90, 0, 20, 20, 20)
    obs_near = Cuboid3D("obs_near", 0, 50, 0, 20, 20, 20)

    # Multi-obstacle earliest event MUST pick obs_near regardless of list order
    p = solve_3d_cuboid_translation(tgt, [obs_far, obs_near], 0, 120, 0, clearance_mm=2.0)
    i = verify_3d_cuboid_translation_cspace(tgt, [obs_far, obs_near], 0, 120, 0, clearance_mm=2.0)
    assert p["decision"] == i["decision"] == "BLOCKED"
    assert p["obstacle_id"] == i["obstacle_id"] == "obs_near"
    assert p["event_type"] == EVENT_COLLISION_INTERVAL
    assert p["infimum_is_touching_boundary"] is True
    assert abs(p["first_contact_t"] - i["first_contact_t"]) < 1e-6

    # Tangential touching: allowed under penetration_forbidden, blocked under touching_forbidden
    # tgt half_x=10, obs half_x=10, clearance=2 -> touching at x_dist = 22
    obs_tang = Cuboid3D("tang", 22, 40, 0, 20, 20, 20)
    p_allow = solve_3d_cuboid_translation(tgt, [obs_tang], 0, 80, 0, clearance_mm=2.0, contact_policy=POLICY_PENETRATION_FORBIDDEN)
    i_allow = verify_3d_cuboid_translation_cspace(tgt, [obs_tang], 0, 80, 0, clearance_mm=2.0, contact_policy=POLICY_PENETRATION_FORBIDDEN)
    assert p_allow["decision"] == i_allow["decision"] == "FEASIBLE"
    assert p_allow["event_type"] == EVENT_MOTION_COMPLETE

    p_forbid = solve_3d_cuboid_translation(tgt, [obs_tang], 0, 80, 0, clearance_mm=2.0, contact_policy=POLICY_TOUCHING_FORBIDDEN)
    i_forbid = verify_3d_cuboid_translation_cspace(tgt, [obs_tang], 0, 80, 0, clearance_mm=2.0, contact_policy=POLICY_TOUCHING_FORBIDDEN)
    assert p_forbid["decision"] == i_forbid["decision"] == "BLOCKED"
    assert p_forbid["event_type"] == EVENT_FIRST_CONTACT_CERTIFIED
    assert p_forbid["first_contact_attained"] is True

    # Unsupported rotation -> UNKNOWN in both engines
    p_rot = solve_3d_cuboid_translation(tgt, [obs_near], 0, 20, 0, rotation_deg=15.0)
    i_rot = verify_3d_cuboid_translation_cspace(tgt, [obs_near], 0, 20, 0, rotation_deg=15.0)
    assert p_rot["decision"] == i_rot["decision"] == "UNKNOWN"
    assert p_rot["event_type"] == EVENT_UNKNOWN

    # Invalid cuboid dimensions & NaN rejected
    with pytest.raises(ValueError):
        solve_3d_cuboid_translation(Cuboid3D("bad", 0, 0, 0, -5, 10, 10), [], 10, 0, 0)
    with pytest.raises(ValueError):
        solve_3d_cuboid_translation(tgt, [], math.nan, 0, 0)


def test_pathforge_planning_simplification_and_corruption_rejection() -> None:
    bounds = ((-40.0, 180.0), (-100.0, 100.0), (-20.0, 80.0))
    ext = MovingBodyExtents.centered(24.0, 24.0, 16.0)
    wall = [Cuboid3D("wall", 60.0, 0.0, 10.0, 24.0, 60.0, 40.0)]

    # Required detour with A* vs Dijkstra agreement
    cert_a = plan_certified_3d_path("p", ext, (0, 0, 10), (120, 0, 10), wall, bounds, step_mm=20.0, algorithm="astar", simplify=False)
    cert_d = plan_certified_3d_path("p", ext, (0, 0, 10), (120, 0, 10), wall, bounds, step_mm=20.0, algorithm="dijkstra", simplify=False)
    assert cert_a["optimality_classification"] == STATUS_OPTIMAL_IN_GRAPH
    assert cert_d["optimality_classification"] == STATUS_OPTIMAL_IN_GRAPH
    assert abs(cert_a["total_declared_cost_mm"] - cert_d["total_declared_cost_mm"]) < 1e-6
    assert cert_a["expanded_nodes"] <= cert_d["expanded_nodes"]

    audit = verify_path_certificate(cert_a, ext, wall, bounds)
    assert audit["verified"] is True

    # SP-ADV03: Simplification strictly reduces cost and honestly drops grid-optimality label
    cert_simp = plan_certified_3d_path("p", ext, (0, 0, 10), (120, 0, 10), wall, bounds, step_mm=20.0, algorithm="astar", simplify=True)
    assert cert_simp["total_declared_cost_mm"] < cert_a["total_declared_cost_mm"]
    assert cert_simp["optimality_classification"] == STATUS_VERIFIED_FEASIBLE
    assert verify_path_certificate(cert_simp, ext, wall, bounds)["verified"] is True

    # Corrupted certificate rejection (tampered cost & colliding waypoint)
    bad_cost = dict(cert_a)
    bad_cost["total_declared_cost_mm"] = 1.0
    assert verify_path_certificate(bad_cost, ext, wall, bounds)["verified"] is False

    bad_path = dict(cert_a)
    bad_path["path_positions"] = [[0, 0, 10], [120, 0, 10]]  # straight through wall
    assert verify_path_certificate(bad_path, ext, wall, bounds)["verified"] is False

    # Sealed bulkhead -> NO_PATH_IN_DECLARED_GRAPH
    sealed = [Cuboid3D("seal", 60.0, 0.0, 30.0, 24.0, 260.0, 140.0)]
    no_path = plan_certified_3d_path("p", ext, (0, 0, 10), (120, 0, 10), sealed, bounds, step_mm=20.0)
    assert no_path["optimality_classification"] == STATUS_NO_PATH_GRAPH

    # Tight expansion cap -> SEARCH_LIMIT_REACHED
    limited = plan_certified_3d_path("p", ext, (0, 0, 10), (120, 0, 10), wall, bounds, step_mm=20.0, max_expansions=2)
    assert limited["optimality_classification"] == STATUS_SEARCH_LIMIT

    # Asymmetric reference-point C-space expansion check
    asym = MovingBodyExtents(-5.0, 25.0, -10.0, 10.0, -4.0, 4.0)
    lo, hi = expand_obstacle_cspace(Cuboid3D("o", 100.0, 0.0, 0.0, 20.0, 20.0, 20.0), asym, clearance_mm=2.0)
    # obs_x in [90, 110], body x in [-5, +25], c=2 -> ref_x in [90-25-2, 110-(-5)+2] = [63, 117]
    assert float(lo[0]) == 63.0 and float(hi[0]) == 117.0


def test_clearance_field_and_spatial_api_endpoints() -> None:
    client = TestClient(app)

    # Clearance Field API
    cf = client.post("/v1/twin/clearance-field", json={"slice_axis": "z", "slice_value_mm": 10.0, "resolution": 10})
    assert cf.status_code == 200
    cfd = cf.json()
    assert cfd["total_samples"] == 100
    assert cfd["feasible_samples"] > 0 and cfd["blocked_samples"] > 0
    assert len(cfd["forbidden_regions"]) == 1

    # PathForge API
    pf = client.post("/v1/twin/pathforge/plan", json={"step_mm": 20.0, "simplify": True})
    assert pf.status_code == 200
    pfd = pf.json()
    assert pfd["independent_audit"]["verified"] is True
    assert len(pfd["certificate"]["path_positions"]) >= 2

    # Evaluator Twin session: GLB + glTF meter validation + Motion Composer + Experiment CRUD
    cr = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "target_margin_mm": -6.0, "viewer_role": "evaluator"})
    assert cr.status_code == 200
    sid = cr.json()["session_id"]

    # glTF 2.0 meter conversion & structural validation
    g_resp = client.get(f"/v1/twin/scenes/{sid}/export/gltf")
    assert g_resp.status_code == 200
    gd = g_resp.json()
    assert gd["sidecar_manifest"]["export_unit"] == "m"
    assert gd["sidecar_manifest"]["scale_factor_mm_to_m"] == 0.001
    assert gd["sidecar_manifest"]["structural_validation"]["valid"] is True
    # Confirm exported coordinates are in meters (< 2.0 m, not > 100 mm raw)
    assert all(abs(v) < 2.0 for n in gd["gltf"]["nodes"] for v in n["translation"])
    assert validate_gltf_export(gd["gltf"])["valid"] is True

    # GLB 2.0 binary container validation (SP-ADV02)
    glb_resp = client.get(f"/v1/twin/scenes/{sid}/export/glb")
    assert glb_resp.status_code == 200
    glb_bytes = base64.b64decode(glb_resp.json()["glb_base64"])
    assert glb_bytes[:4] == b"glTF"
    assert validate_glb_bytes(glb_bytes)["valid"] is True

    # Motion Composer: cumulative state validation (widen opening -> goal action succeeds!)
    comp_ok = client.post(
        f"/v1/twin/scenes/{sid}/compose",
        json={
            "steps": [
                {"type": "resize_opening", "parameters": {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 12}},
                {"type": "execute_world_action", "parameters": {}},
            ]
        },
    )
    assert comp_ok.status_code == 200
    assert comp_ok.json()["all_valid"] is True
    assert comp_ok.json()["goal_reached"] is True

    # Motion Composer: blocked first step halts and leaves second step UNEXECUTED
    comp_halt = client.post(
        f"/v1/twin/scenes/{sid}/compose",
        json={
            "steps": [
                {"type": "execute_world_action", "parameters": {}},
                {"type": "resize_opening", "parameters": {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 12}},
            ]
        },
    )
    assert comp_halt.status_code == 200
    assert comp_halt.json()["halted"] is True
    assert comp_halt.json()["steps"][0]["status"] == "COLLISION"
    assert comp_halt.json()["steps"][1]["status"] == "UNEXECUTED"

    # Public blind isolation: blocks glTF, GLB, edit, measure, compose, and experiment save
    pb = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "viewer_role": "public_blind"})
    assert pb.status_code == 200
    pb_sid = pb.json()["session_id"]
    assert client.get(f"/v1/twin/scenes/{pb_sid}/export/gltf").status_code == 403
    assert client.get(f"/v1/twin/scenes/{pb_sid}/export/glb").status_code == 403
    assert client.post(f"/v1/twin/scenes/{pb_sid}/compose", json={"steps": []}).status_code == 403
    assert client.post(f"/v1/twin/scenes/{pb_sid}/measure", json={"component_a": "battery"}).status_code == 403

    # TwinCompare 2.0 separated diffs
    cmp_r = client.post("/v1/twin/compare", json={"template": "battery_bay", "seed": 42, "margin_a_mm": 6.0, "margin_b_mm": -6.0})
    assert cmp_r.status_code == 200
    cmp_d = cmp_r.json()
    assert "physical_differences" in cmp_d and "appearance_differences" in cmp_d and "verification_differences" in cmp_d
    assert cmp_d["verification_differences"]["decision_flipped"] is True

    # Experiment save, rename, confirm-gated delete
    sv = client.post("/v1/twin/experiments", json={"name": "Spatial Test Exp", "scene_id": sid})
    assert sv.status_code == 200
    eid = sv.json()["experiment_id"]
    assert client.delete(f"/v1/twin/experiments/{eid}").status_code == 400
    assert client.patch(f"/v1/twin/experiments/{eid}", json={"name": "Renamed Exp"}).status_code == 200
    assert client.delete(f"/v1/twin/experiments/{eid}?confirm=true").status_code == 200


def test_spatial_benchmark_cohort_and_frontend_integrity() -> None:
    root = Path(__file__).resolve().parents[2]
    manifest = json.loads((root / "runs" / "spatial-benchmark" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["task_count"] == 28
    assert manifest["all_independently_verified"] is True

    viewer_js = (root / "web" / "js" / "twin" / "viewer3d.js").read_text(encoding="utf-8")
    assert "NEAR_PLANE" in viewer_js and "ResizeObserver" in viewer_js and "visibilitychange" in viewer_js
    assert "setPathOverlay" in viewer_js and "setClearanceSlice" in viewer_js and "setGhostScene" in viewer_js
    assert viewer_js.count("{") == viewer_js.count("}")

    tl_js = (root / "web" / "js" / "twin" / "twinlab.js").read_text(encoding="utf-8")
    assert "/v1/twin/pathforge/plan" in tl_js and "/v1/twin/clearance-field" in tl_js and "/export/glb" in tl_js
    assert tl_js.count("{") == tl_js.count("}")
