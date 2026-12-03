"""Directive 23 adversarial & functional tests: MechanismGrammar, WorldForge efficiency benchmark,
InteractionProof, BlindShield adapter boundary enforcement, MotionSpace 2.0, Evidence Graph 3.0,
and strict acceptance scopes.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.domain import AnswerOption, AnswerType, PublicTaskRecord, ReasoningMechanism
from actuglyph.evaluation.adapters import GeminiVisionAdapter, OpenAIVisionAdapter
from actuglyph.twin import (
    Cuboid3D,
    MECHANISM_GRAMMAR,
    benchmark_generation_strategies,
    build_compositional_physics_v2,
    build_evidence_graph,
    plan_motionspace_pose_path,
    prove_mechanism_interaction,
    run_acceptance_evaluation,
    verify_compositional_physics_benchmark,
    verify_motionspace_certificate,
    verify_provenance_integrity,
)
from actuglyph.worlds.compositional import generate_composed_wrench_and_extract
from actuglyph.worlds.templates import generate_battery_bay

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_structure_first_worldforge_beats_legacy_at_matched_budget() -> None:
    assert len(MECHANISM_GRAMMAR) >= 6
    bench = benchmark_generation_strategies(budget=48)
    leg = bench["legacy_generate_and_reject"]
    sf = bench["structure_first_worldforge"]
    assert sf["accepted"] > leg["accepted"]
    assert sf["unique_core_structures"] > leg["unique_core_structures"]
    assert sf["duplicate_rejection_rate"] < leg["duplicate_rejection_rate"]


def test_interaction_proof_separates_true_composition_from_single_mechanism() -> None:
    w_comp, _ = generate_composed_wrench_and_extract(seed=50007, wrench_blocked=True)
    ip_comp = prove_mechanism_interaction(w_comp)
    assert ip_comp["classification"] == "INTERACTION_PROVEN"
    assert "dependency_removal_required_for_translation" in ip_comp["causal_couplings"]
    assert "rotational_clearance_gates_fastener_and_goal" in ip_comp["causal_couplings"]

    w_single, _ = generate_battery_bay(seed=42, target_margin_mm=6.0)
    ip_single = prove_mechanism_interaction(w_single)
    assert ip_single["classification"] == "NON_INTERACTING_METADATA_ONLY"


def test_blindshield_enforced_at_real_model_adapter_boundary() -> None:
    task = PublicTaskRecord(
        task_id="mv-clear-001",
        mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY,
        question="Is the target blocked from moving upward through the slot?",
        answer_type=AnswerType.CHOICE,
        options=(AnswerOption(id="A", text="Yes"), AnswerOption(id="B", text="No")),
        image_relpath="images/mv-clear-001.png",
        image_sha256="0" * 64,
    )
    for adapter in (OpenAIVisionAdapter("gpt-4o-mini"), GeminiVisionAdapter("gemini-3.5-flash-lite")):
        payload = adapter.prepare_public_payload(task, image_path=None, text_only=True)
        assert payload["blindshield_audited"] is True
        assert payload["public_task_id"].startswith("pub-")
        assert "clear" not in payload["public_task_id"].lower()
        # Neutral physical wording ('blocked') in question text MUST remain permitted
        assert "blocked" in payload["prompt"].lower()


def test_motionspace_2_rotation_before_extraction_and_tamper_rejection() -> None:
    # Rectangular payload wx=40, wy=16 must rotate from yaw=0 to yaw=90 to pass a 30mm-wide vertical slit
    # Wait: slit along X at x=40 with opening in Y from y=-20..+20 (gap=40mm) -> yaw=0 has wy=16 (passes),
    # whereas if we make wx=16, wy=40, at yaw=0 wy=40 cannot pass a 32mm Y-gap, so it MUST rotate to yaw=90 (wy'=16)!
    obs = [
        Cuboid3D("slit_top", cx=40.0, cy=36.0, cz=10.0, wx=12.0, wy=40.0, wz=30.0),
        Cuboid3D("slit_bot", cx=40.0, cy=-36.0, cz=10.0, wx=12.0, wy=40.0, wz=30.0),
    ]
    bounds = ((-40.0, 140.0), (-80.0, 80.0), (-20.0, 60.0))
    cert = plan_motionspace_pose_path(
        wx=16.0,
        wy=36.0,
        wz=16.0,
        start=(0.0, 0.0, 10.0, 0),
        goal=(80.0, 0.0, 10.0, 90),
        obstacles=obs,
        workspace_bounds=bounds,
        step_mm=20.0,
        clearance_mm=2.0,
    )
    assert cert["status"] == "VERIFIED_FEASIBLE_MOTION"
    assert cert["rotation_steps"] >= 1
    audit = verify_motionspace_certificate(cert, obstacles=obs, workspace_bounds=bounds)
    assert audit["verified"] is True

    # Deliberately tamper with trajectory to jump straight through slit at yaw=0 -> verifier MUST reject
    tampered = dict(cert)
    tampered["path_poses"] = [[0.0, 0.0, 10.0, 0], [80.0, 0.0, 10.0, 0]]
    tampered_audit = verify_motionspace_certificate(tampered, obstacles=obs, workspace_bounds=bounds)
    assert tampered_audit["verified"] is False


def test_evidence_graph_v3_and_swapped_provenance_rejection() -> None:
    eg = build_evidence_graph(REPO_ROOT)
    assert eg["evidence_graph_version"] == "3.0.0"
    assert eg["all_links_resolved"] is True
    assert eg["all_semantically_valid"] is True

    bad_swap = verify_provenance_integrity(
        task_record={"task_id": "task-A", "geometry_hash": "hash-1"},
        response_record={"task_id": "task-B"},
        certificate_record={"geometry_hash": "hash-1", "independent_verified": True},
    )
    assert bad_swap["provenance_valid"] is False

    bad_cert = verify_provenance_integrity(
        task_record={"task_id": "task-A", "geometry_hash": "hash-1"},
        response_record={"task_id": "task-A"},
        certificate_record={"geometry_hash": "hash-STALE", "independent_verified": True},
    )
    assert bad_cert["provenance_valid"] is False


def test_strict_acceptance_scopes_enforce_nonzero_on_blocked_full_declared() -> None:
    code_off, rep_off = run_acceptance_evaluation(REPO_ROOT, scope="offline_engineering", strict=True, write_report=False)
    assert code_off == 0
    assert rep_off["acceptance_summary"]["scope_passed"] is True
    assert rep_off["acceptance_summary"]["overall_acceptance_scope"] == "offline_engineering"

    code_full, rep_full = run_acceptance_evaluation(REPO_ROOT, scope="full_declared", strict=True, write_report=False)
    assert code_full == 1
    assert rep_full["acceptance_summary"]["scope_passed"] is False
    assert "live_model_evaluation" in rep_full["acceptance_summary"]["blocked_requirements"]
    assert "human_visual_validation" in rep_full["acceptance_summary"]["deferred_requirements"]


def test_directive23_api_routes_and_compositional_v2(tmp_path: Path) -> None:
    mf = build_compositional_physics_v2(tmp_path / "comp-v2", budget=48)
    assert mf["accepted_tasks"] >= 35
    assert mf["interaction_proven_composed_tasks"] >= 20
    ver = verify_compositional_physics_benchmark(tmp_path / "comp-v2")
    assert ver["valid"] is True

    client = TestClient(app)
    assert client.get("/v1/twin/mechanism-grammar").status_code == 200
    assert client.post("/v1/twin/interaction-proof?seed=50007&wrench_blocked=true").json()["classification"] == "INTERACTION_PROVEN"
    assert client.get("/v1/twin/worldforge/benchmark?budget=16").status_code == 200
    assert client.post("/v1/twin/motionspace/plan", json={}).status_code == 200
    assert client.get("/v1/twin/compositional-v2").json()["valid"] is True
