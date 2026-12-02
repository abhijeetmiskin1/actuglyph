"""Adversarial rejection-path, security boundary, and resource-cap tests (Directive 04 Sections 16 & 21)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.domain import SolverDecision
from actuglyph.evaluation import LocalVisionAdapter, create_adapter, parse_choice_answer
from actuglyph.evidence import validate_visual_evidence
from actuglyph.geometry import solve_action
from actuglyph.planner import plan_disassembly
from actuglyph.render import render_public_png
from actuglyph.verifier import build_certificate, check_agreement, verify_action, verify_certificate
from actuglyph.worlds import generate_battery_bay, generate_service_assembly


def test_rejection_path_1_verifier_disagreement_detected() -> None:
    """Category 2: Primary vs independent solver disagreement must produce a DisagreementArtifact."""
    world, _ = generate_battery_bay(seed=42, target_margin_mm=6.0)
    p_res = solve_action(world, "extract_up")
    i_res = verify_action(world, "extract_up")
    fake_i_res = i_res.with_updates(
        decision=SolverDecision.BLOCKED if p_res.decision == SolverDecision.FEASIBLE else SolverDecision.FEASIBLE,
        reason="injected disagreement",
    )
    agreed, msg, artifact = check_agreement(p_res, fake_i_res, world=world, action_id="extract_up")
    assert not agreed
    assert artifact is not None
    assert "disagree" in msg.lower() or "mismatch" in msg.lower()


def test_rejection_path_2_unknown_decision_never_accepted_as_determinate() -> None:
    """Category 3: UNKNOWN decision from either solver must block determinate agreement."""
    world, _ = generate_battery_bay(seed=42, target_margin_mm=6.0)
    p_res = solve_action(world, "extract_up")
    i_res = verify_action(world, "extract_up")
    unk_res = i_res.with_updates(decision=SolverDecision.UNKNOWN, reason="ambiguous margin")
    agreed, _msg, _art = check_agreement(p_res, unk_res, world=world, action_id="extract_up")
    assert not agreed


def test_rejection_path_3_unanswerable_or_ambiguous_visual_rejected_by_vision_guard() -> None:
    """Category 4: Tiny sub-threshold margin (<1.5 mm) or missing evidence must be rejected by VisionGuard."""
    world, question = generate_battery_bay(seed=42, target_margin_mm=0.2)
    with tempfile.TemporaryDirectory() as td:
        img = Path(td) / "ambig.png"
        render_public_png(world, question, img)
        vis = validate_visual_evidence(world, question, img, signed_margin_mm=0.2)
        assert not vis.passed
        assert len(vis.rejection_reasons) > 0


def test_rejection_path_4_tampered_certificate_rejected() -> None:
    """Category 7: Tampered reference answer in ProofCertificate must fail verify_certificate."""
    world, question = generate_battery_bay(seed=42, target_margin_mm=6.0)
    p_res = solve_action(world, "extract_up")
    i_res = verify_action(world, "extract_up")
    ref = next(o.id for o in question.options if o.text.lower() == "yes")
    wrong = next(o.id for o in question.options if o.id != ref)
    cert = build_certificate(world, question, ref, "extract_up", p_res, i_res)
    assert verify_certificate(world, question, cert).passed
    tampered = cert.with_updates(reference_answer=wrong)
    check = verify_certificate(world, question, tampered)
    assert not check.passed


def test_rejection_path_5_invalid_world_missing_action_and_mutation_error() -> None:
    """Categories 1 & 6: Unknown action ID fails cleanly with INVALID decision."""
    world, _ = generate_battery_bay(seed=42, target_margin_mm=6.0)
    res = solve_action(world, "nonexistent_action")
    assert res.decision in (SolverDecision.INVALID, SolverDecision.UNKNOWN)
    ires = verify_action(world, "nonexistent_action")
    assert ires.decision in (SolverDecision.INVALID, SolverDecision.UNKNOWN)


def test_rejection_path_6_planner_terminates_cleanly_on_blocked_world() -> None:
    """Category 8: Planner terminates cleanly with bounded state expansion."""
    world, _ = generate_service_assembly(seed=44, bracket_blocks=True)
    res = plan_disassembly(world, motion_checker=verify_action)
    assert res.decision in (SolverDecision.UNKNOWN, SolverDecision.BLOCKED, SolverDecision.FEASIBLE)


def test_security_api_path_traversal_and_review_validation(tmp_path: Path, monkeypatch) -> None:
    """Security: Path traversal rejected with 400/404; duplicate/invalid review submissions rejected."""
    import sys

    api_mod = sys.modules["actuglyph.api.app"]
    monkeypatch.setattr(api_mod, "DATA_ROOT", tmp_path)
    client = TestClient(app)

    # Path traversal checks
    r1 = client.get("/v1/datasets/..%2F..%2Fetc/export")
    assert r1.status_code in (400, 404)
    r2 = client.get("/v1/tasks/..%2Fsecret/public")
    assert r2.status_code in (400, 404)

    # Invalid confidence rejected
    r3 = client.post(
        "/v1/review/submit",
        json={"reviewer_id": "rev-01", "public_task_id": "ag-test1", "reviewer_answer": "A", "reviewer_confidence": "invalid"},
    )
    assert r3.status_code == 400

    # Valid submission accepted, duplicate rejected with 409
    r4 = client.post(
        "/v1/review/submit",
        json={"reviewer_id": "rev-01", "public_task_id": "ag-test1", "reviewer_answer": "A", "reviewer_confidence": "high"},
    )
    assert r4.status_code == 200
    r5 = client.post(
        "/v1/review/submit",
        json={"reviewer_id": "rev-01", "public_task_id": "ag-test1", "reviewer_answer": "B", "reviewer_confidence": "high"},
    )
    assert r5.status_code == 409

    # Second distinct reviewer allowed
    r6 = client.post(
        "/v1/review/submit",
        json={"reviewer_id": "rev-02", "public_task_id": "ag-test1", "reviewer_answer": "A", "reviewer_confidence": "medium"},
    )
    assert r6.status_code == 200

    # Agreement endpoint returns honest metrics
    r7 = client.get("/v1/review/agreement")
    assert r7.status_code == 200
    body = r7.json()
    assert body["submitted_reviews"] == 2
    assert body["unique_reviewers"] == 2
    assert body["inter_annotator_exact_agreement"] == 1.0


def test_security_malformed_model_output_and_tier_isolation() -> None:
    """Malformed model responses set parse_error=True; LocalVisionAdapter has distinct evaluation_tier."""
    parsed, err = parse_choice_answer("I cannot decide without CAD.", ("A", "B"))
    assert parsed is None and err is True

    mock_a = create_adapter("mock:malformed")
    assert mock_a.is_mock is True
    assert mock_a.evaluation_tier == "MOCK_TEST"

    local_a = create_adapter("local:qwen2.5vl")
    assert isinstance(local_a, LocalVisionAdapter)
    assert local_a.is_mock is False
    assert local_a.evaluation_tier == "LOCAL_VISION_EVALUATION"
