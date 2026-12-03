"""Directive 19 tests: Physical Regression Engine, Physics Mutation Compiler, 2D Boundary Map & Crash-Safe Timeout Accounting."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin import (
    compose_and_verify_mutation_chain,
    create_regression_case,
    create_research_campaign,
    discover_2d_boundary_map,
    evaluate_regression_case,
    list_regression_cases,
    record_dispatch_outcome,
    reserve_campaign_budget,
)

client = TestClient(app)


def test_d19_physical_regression_engine_lifecycle_and_tamper_guard(tmp_path: Path):
    """Sec 23: Capsule-backed regression cases classify all 5 outcomes and reject tampered capsules."""
    reg = create_regression_case(
        tmp_path,
        source_model_id="gemini:gemini-3.5-flash-lite",
        template="battery_bay",
        seed=42,
        target_margin_mm=6.0,
        failure_signature="clearance_misunderstanding",
        original_model_answer="B",
    )
    rid = reg["regression_id"]
    assert reg["partition"] == "REGRESSION_SUITE_SEPARATE_FROM_HELDOUT"
    assert len(list_regression_cases(tmp_path)) == 1

    assert evaluate_regression_case(tmp_path, rid, candidate_model_id="m1", candidate_answer="B")["classification"] == "FAILURE_REPRODUCED"
    assert evaluate_regression_case(tmp_path, rid, candidate_model_id="m2", candidate_answer="A")["classification"] == "BEHAVIOR_IMPROVED"
    assert evaluate_regression_case(tmp_path, rid, candidate_model_id="m3", candidate_answer="C")["classification"] == "BEHAVIOR_CHANGED"
    assert evaluate_regression_case(tmp_path, rid, candidate_model_id="m4", transport_error=True)["classification"] == "INCONCLUSIVE"
    assert evaluate_regression_case(tmp_path, rid, candidate_model_id="m5", candidate_answer=None)["classification"] == "NOT_EVALUATED"

    # Tamper stored capsule and verify evaluation rejects it
    rpath = tmp_path / f"{rid}.json"
    data = json.loads(rpath.read_text(encoding="utf-8"))
    data["capsule"]["private_proof"]["primary_decision"] = "BLOCKED"
    rpath.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="failed independent verification"):
        evaluate_regression_case(tmp_path, rid, candidate_model_id="m6", candidate_answer="A")


def test_d19_physics_mutation_compiler_and_2d_boundary_map():
    """Sec 15 & 18: Mutation chain verifies actual dual-solver flips and SceneDNA lineage; 2D map stays bounded & honest."""
    chain = compose_and_verify_mutation_chain(
        template="battery_bay",
        seed=42,
        target_margin_mm=6.0,
        mutations=[
            {"operator": "recolor", "parameters": {"palette_index": 2}},
            {"operator": "resize_opening", "parameters": {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": -12.0}},
        ],
    )
    assert chain["steps_applied"] == 2
    assert chain["lineage"][1]["scene_dna_preserved_vs_prev"] is True
    assert chain["lineage"][1]["answer_flipped_vs_prev"] is False
    assert chain["lineage"][2]["answer_flipped_vs_prev"] is True
    assert chain["net_answer_flipped"] is True

    bmap = discover_2d_boundary_map(template="battery_bay", seed=42, margins_mm=[-6.0, 6.0], shift_dx_mm=[-2.0, 2.0])
    assert bmap["grid_shape"] == [2, 2]
    assert bmap["empirical_model_boundary"] == "NOT_EVALUATED"
    assert "not an exhaustive continuous-space proof" in bmap["scope_note"]
    assert len(bmap["cells"]) == 4


def test_d19_ambiguous_timeout_never_refunds_budget(tmp_path: Path):
    """Sec 9: AMBIGUOUS_TIMEOUT after budget reservation records transport error and NEVER restores remaining_budget."""
    camp = create_research_campaign(tmp_path, "Crash Audit", "Timeout accounting", request_budget=3)
    cid = camp["campaign_id"]

    r = reserve_campaign_budget(tmp_path, cid, count=1, idempotency_key="req-crash-1", payload_signature="t1")
    assert r["remaining_budget"] == 2

    out = record_dispatch_outcome(tmp_path, cid, "req-crash-1", "AMBIGUOUS_TIMEOUT")
    assert out["recorded"] is True
    assert out["outcome"]["budget_refunded"] is False
    assert out["remaining_budget"] == 2  # Budget MUST NOT be refunded to 3

    dup = record_dispatch_outcome(tmp_path, cid, "req-crash-1", "AMBIGUOUS_TIMEOUT")
    assert dup["duplicate_outcome"] is True


def test_d19_api_routes_end_to_end():
    """API integration check for mutation compiler and 2D boundary map routes."""
    r_mut = client.post(
        "/v1/twin/mutations/compose",
        json={
            "template": "battery_bay",
            "seed": 42,
            "target_margin_mm": 6.0,
            "mutations": [{"operator": "recolor", "parameters": {"palette_index": 1}}],
        },
    )
    assert r_mut.status_code == 200 and r_mut.json()["net_scene_dna_preserved"] is True

    r_2d = client.post("/v1/twin/boundary/map-2d", json={"template": "battery_bay", "seed": 42, "margins_mm": [-6.0, 6.0], "shift_dx_mm": [0.0]})
    assert r_2d.status_code == 200 and r_2d.json()["empirical_model_boundary"] == "NOT_EVALUATED"
