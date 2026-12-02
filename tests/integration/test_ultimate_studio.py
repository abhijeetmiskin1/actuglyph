"""Targeted regression & integration tests for ActuGlyph v1.5.0-rc.1 Physical Intelligence Studio Ultimate."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin import (
    Cuboid3D,
    MovingBodyExtents,
    audit_multiview_cohort_zero_leakage,
    compute_protocol_metrics,
    plan_certified_3d_path,
    recommend_next_action,
)


def test_deterministic_next_action_guidance_state_machine() -> None:
    assert recommend_next_action({"has_world": False})["stage"] == "CREATE_SCENARIO"
    assert recommend_next_action({"has_world": True, "verification_status": "DRAFT"})["stage"] == "VERIFY_WORLD"
    assert recommend_next_action({"has_world": True, "verification_status": "VERIFIED", "observation_ambiguous": True, "observation_resolved": False})["stage"] == "RESOLVE_OBSERVATION"
    assert recommend_next_action({"has_world": True, "verification_status": "VERIFIED", "direct_decision": "BLOCKED", "has_verified_path": False})["stage"] == "DISCOVER_ROUTE"
    assert recommend_next_action({"has_world": True, "verification_status": "VERIFIED", "has_verified_path": True, "has_robust_check": False})["stage"] == "ANALYZE_ROBUSTNESS"
    assert recommend_next_action({"has_world": True, "verification_status": "VERIFIED", "has_verified_path": True, "has_robust_check": True, "has_motion_plan": False})["stage"] == "COMPOSE_MOTION"
    assert recommend_next_action({"has_world": True, "verification_status": "VERIFIED", "has_verified_path": True, "has_robust_check": True, "has_motion_plan": True, "has_recorded_failure": True, "inspected_failure": False})["stage"] == "INSPECT_FAILURE"
    assert recommend_next_action({"has_world": True, "verification_status": "VERIFIED", "has_verified_path": True, "has_robust_check": True, "has_motion_plan": True, "has_recorded_failure": False})["stage"] == "EXPORT_EVIDENCE"


def test_path_to_motion_integration_and_stale_certificate_invalidation() -> None:
    client = TestClient(app)
    cr = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "target_margin_mm": 6.0, "viewer_role": "evaluator"})
    assert cr.status_code == 200
    sid = cr.json()["session_id"]
    wh = cr.json()["twin_scene"]["world_hash"]

    bounds = ((-40.0, 180.0), (-100.0, 100.0), (-20.0, 80.0))
    ext = MovingBodyExtents.centered(24.0, 24.0, 16.0)
    obs = [Cuboid3D("wall", 60.0, 0.0, 10.0, 24.0, 60.0, 30.0)]
    cert = plan_certified_3d_path("p", ext, (0, 0, 10), (120, 0, 10), obs, bounds, step_mm=20.0)
    obs_dicts = [{"id": o.id, "cx": o.cx, "cy": o.cy, "cz": o.cz, "wx": o.wx, "wy": o.wy, "wz": o.wz} for o in obs]

    # Valid follow_verified_path step succeeds
    ok = client.post(
        f"/v1/twin/scenes/{sid}/compose",
        json={
            "steps": [
                {
                    "type": "follow_verified_path",
                    "parameters": {
                        "certificate": cert,
                        "obstacles": obs_dicts,
                        "workspace_bounds": [list(b) for b in bounds],
                        "moving_extents": [ext.x_min, ext.x_max, ext.y_min, ext.y_max, ext.z_min, ext.z_max],
                    },
                },
                {"type": "execute_world_action", "parameters": {}},
            ]
        },
    )
    assert ok.status_code == 200
    assert ok.json()["all_valid"] is True
    assert ok.json()["goal_reached"] is True

    # Upstream physical mutation invalidates a path certificate bound to the prior world hash!
    stale = client.post(
        f"/v1/twin/scenes/{sid}/compose",
        json={
            "steps": [
                {"type": "resize_opening", "parameters": {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 4}},
                {
                    "type": "follow_verified_path",
                    "parameters": {
                        "certificate": cert,
                        "obstacles": obs_dicts,
                        "workspace_bounds": [list(b) for b in bounds],
                        "bound_world_hash": wh,
                    },
                },
            ]
        },
    )
    assert stale.status_code == 200
    assert stale.json()["halted"] is True
    assert stale.json()["steps"][1]["status"] == "INVALIDATED_STALE_CERTIFICATE"


def test_active_perception_arena_blind_isolation_and_protocol_metrics() -> None:
    client = TestClient(app)

    # Start blind arena session -> MUST NOT expose evaluator_evidence before submission
    s = client.post("/v1/twin/arena/sessions", json={"seed_idx": 0, "hidden_world_variant": "blocked", "budget": 2.5})
    assert s.status_code == 200
    sd = s.json()
    assert sd["locked"] is False
    assert "evaluator_evidence" not in sd
    aid = sd["arena_id"]

    # Request informative front view within budget
    v = client.post(f"/v1/twin/arena/sessions/{aid}/request-view", json={"view": "front"})
    assert v.status_code == 200
    assert len(v.json()["observations"]) == 2
    assert "evaluator_evidence" not in v.json()

    # Submit decision -> locks session and reveals evaluator_evidence
    sub = client.post(f"/v1/twin/arena/sessions/{aid}/submit", json={"decision": "BLOCKED"})
    assert sub.status_code == 200
    sub_d = sub.json()
    assert sub_d["locked"] is True
    assert sub_d["evaluator_evidence"]["verified_physical_decision"] == "BLOCKED"
    assert sub_d["evaluator_evidence"]["submission"]["outcome"] == "GOAL_REACHED"

    # Separate denominators in Protocol Metrics (10 requested: 2 transport err, 1 parse err, 7 valid, 5 correct)
    records = (
        [{"transport_error": True}] * 2
        + [{"parse_error": True}]
        + [{"correct": True, "observation_cost": 1.0}] * 5
        + [{"correct": False, "outcome": "UNJUSTIFIED_CONFIDENT_DECISION", "observation_cost": 0.0}] * 2
    )
    m = compute_protocol_metrics(records, "Protocol_C_Active_Observation")
    assert m["requested_tasks"] == 10
    assert m["valid_responses"] == 7
    assert m["completion_aware_accuracy"] == 0.5
    assert abs(m["valid_response_accuracy"] - round(5 / 7, 4)) < 1e-6
    assert m["unjustified_confidence_count"] == 2


def test_multiview_audit_recorded_failure_scenarios_and_human_cohort() -> None:
    client = TestClient(app)
    # Multiview cohort zero-leakage & pixel-equivalence audit
    aud = client.get("/v1/twin/audit/multiview-cohort")
    assert aud.status_code == 200
    assert aud.json()["valid"] is True
    assert aud.json()["ambiguous_pairs_pixel_and_answer_verified"] == 8

    # Recorded failure evidence clearly labeled RECORDED_REAL_INFERENCE
    rec = client.get("/v1/twin/evidence/recorded-failure")
    assert rec.status_code == 200
    assert rec.json()["evidence_type"] == "RECORDED_REAL_INFERENCE"

    # Guidance & Scenario persistence APIs
    assert client.post("/v1/twin/guidance", json={"has_world": False}).status_code == 200
    sc = client.post("/v1/twin/scenarios", json={"name": "Ultimate Test Scenario", "template": "battery_bay", "seed": 42})
    assert sc.status_code == 200
    assert client.get("/v1/twin/scenarios").status_code == 200

    # Fresh balanced human review cohort exists and preserves earlier records
    root = Path(__file__).resolve().parents[2]
    assert (root / "runs" / "human-audit" / "blind_review_fresh_v3.jsonl").exists()
    rows = [json.loads(x) for x in (root / "runs" / "human-audit" / "blind_review_fresh_v3.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    assert len(rows) >= 15
    assert all("reference_answer" not in r for r in rows)  # strict blind isolation
