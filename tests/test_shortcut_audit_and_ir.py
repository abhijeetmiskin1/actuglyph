"""Tests for 2026 Frontier Shortcut Resistance, Visual-Necessity Audit & Two-Stage Physical IR Verifier."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin.shortcut_audit import (
    audit_dataset_shortcut_resistance,
    build_factorized_diagnostic_battery,
    evaluate_physical_ir_submission,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def test_cohorts_shortcut_resistance_and_real_shortcut_detection() -> None:
    # Balanced cohorts achieve STRONG_VISUAL_NECESSITY (no-vision text-only ceiling ~50%)
    sg = audit_dataset_shortcut_resistance(REPO_ROOT / "runs" / "structural-generalization")
    assert sg["available"] is True
    assert sg["tasks_audited"] == 92
    assert sg["no_vision_majority_baseline"] == 0.5
    assert sg["task_id_keyword_leaks"] == 0
    assert sg["visual_necessity_anti_shortcut_score"] >= 0.95
    assert sg["classification"] == "STRONG_VISUAL_NECESSITY"

    v2 = audit_dataset_shortcut_resistance(REPO_ROOT / "runs" / "compositional-physics-v2")
    assert v2["available"] is True
    assert v2["classification"] == "STRONG_VISUAL_NECESSITY"

    # Real adversarial catch: historical v3-clean accidentally aligned option-order flips with FEASIBLE/BLOCKED (A=80/80)
    v3 = audit_dataset_shortcut_resistance(REPO_ROOT / "runs" / "compositional-physics-v3-clean")
    assert v3["available"] is True
    assert v3["tasks_audited"] == 80
    assert v3["no_vision_majority_baseline"] == 1.0
    assert v3["classification"] == "SHORTCUT_RISK"


def test_factorized_4_condition_battery_invariants() -> None:
    bat = build_factorized_diagnostic_battery(template="battery_bay", seed=42, base_margin_mm=6.0)
    assert bat["all_dual_engine_verified"] is True
    assert len(bat["conditions"]) == 4
    conds = {c["condition_id"]: c for c in bat["conditions"]}
    assert conds["C0_NO_VISION_TEXT_ONLY"]["image_supplied"] is False
    assert len(conds["C1_VISUAL_OPAQUE_LABELS"]["opaque_label_map"]) >= 4
    assert conds["C2_MINIMAL_PHYSICAL_COUNTERFACTUAL"]["geometry_changed"] is True
    assert conds["C2_MINIMAL_PHYSICAL_COUNTERFACTUAL"]["verdict_flipped"] is True
    assert conds["C3_COSMETIC_INVARIANCE_CONTROL"]["geometry_hash_preserved"] is True
    assert conds["C3_COSMETIC_INVARIANCE_CONTROL"]["verdict_preserved"] is True


def test_physical_ir_three_stage_diagnosis() -> None:
    bat = build_factorized_diagnostic_battery(template="battery_bay", seed=42, base_margin_mm=6.0)
    gt = bat["ground_truth_ir"]

    ok = evaluate_physical_ir_submission(
        gt,
        {
            "component_count": gt["component_count"],
            "blocking_obstacle_id": gt["blocking_obstacle_id"],
            "estimated_signed_margin_mm": gt["base_signed_margin_mm"],
            "predicted_decision": gt["base_decision"],
        },
    )
    assert ok["diagnosis"] == "GROUNDED_PHYSICAL_REASONING"
    assert ok["cognitive_loop_scores"]["1_perception_score"] == 1.0
    assert ok["cognitive_loop_scores"]["2_geometric_reasoning_score"] == 1.0
    assert ok["cognitive_loop_scores"]["3_verdict_assessment_score"] == 1.0

    shortcut = evaluate_physical_ir_submission(
        gt,
        {
            "component_count": 1,
            "blocking_obstacle_id": "wrong_wall",
            "estimated_signed_margin_mm": -10.0,
            "predicted_decision": gt["base_decision"],
        },
    )
    assert shortcut["diagnosis"] == "RIGHT_FOR_WRONG_REASONS_SHORTCUT_SUSPECTED"


def test_shortcut_audit_api_endpoints() -> None:
    r1 = client.get("/v1/twin/shortcut-audit/dataset/structural-generalization")
    assert r1.status_code == 200
    assert r1.json()["classification"] == "STRONG_VISUAL_NECESSITY"

    r2 = client.post("/v1/twin/shortcut-audit/battery?template=battery_bay&seed=42")
    assert r2.status_code == 200
    bat = r2.json()
    assert bat["all_dual_engine_verified"] is True

    r3 = client.post(
        "/v1/twin/shortcut-audit/ir-verify",
        json={
            "ground_truth_ir": bat["ground_truth_ir"],
            "predicted_ir": {
                "component_count": 1,
                "blocking_obstacle_id": "none",
                "estimated_signed_margin_mm": -5.0,
                "predicted_decision": bat["ground_truth_ir"]["base_decision"],
            },
        },
    )
    assert r3.status_code == 200
    assert r3.json()["diagnosis"] == "RIGHT_FOR_WRONG_REASONS_SHORTCUT_SUSPECTED"
