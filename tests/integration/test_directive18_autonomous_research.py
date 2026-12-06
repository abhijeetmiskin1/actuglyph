"""Directive 18 tests: Discovery Autopilot, Adaptive Frontier Search, Structural Difficulty Intelligence & 78-Gate Matrix Integrity."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin import (
    AdaptiveFrontierBandit,
    compute_structural_difficulty,
    run_adaptive_vs_random_fixture_comparison,
    run_discovery_autopilot,
)
from actuglyph.worlds import TEMPLATE_REGISTRY

client = TestClient(app)


def test_d18_structural_difficulty_separation_and_boundary_sensitivity():
    """Sec 19: Structural complexity is strictly separated from empirical model difficulty and sensitive to boundary proximity."""
    w_wide, _ = TEMPLATE_REGISTRY["motor_cradle"](42, target_margin_mm=14.0)
    w_tight, _ = TEMPLATE_REGISTRY["motor_cradle"](42, target_margin_mm=1.5)

    d_wide = compute_structural_difficulty(w_wide)
    d_tight = compute_structural_difficulty(w_tight)

    assert d_wide["empirical_model_difficulty"] == "NOT_EVALUATED_UNTIL_GENUINE_MODEL_RESPONSES"
    assert d_tight["features"]["boundary_proximity_factor"] > d_wide["features"]["boundary_proximity_factor"]
    assert d_tight["structural_score"] > d_wide["structural_score"]
    assert d_tight["features"]["independent_verified"] is True


def test_d18_adaptive_frontier_bandit_matched_budget_fixture(tmp_path: Path):
    """Sec 16: UCB1 + SceneDNA novelty bandit discovers >= unique failures per request vs uniform baseline on matched-budget fixture."""
    res = run_adaptive_vs_random_fixture_comparison(tmp_path, budget=9)
    assert res["evidence_type"] == "DETERMINISTIC_FIXTURE_ALGORITHM_VALIDATION_NOT_REAL_MODEL_DATA"
    t_rate = res["comparison"]["targeted_discovery"]["verified_distinct_failures_per_request"]
    r_rate = res["comparison"]["random_baseline"]["verified_distinct_failures_per_request"]
    assert t_rate >= r_rate
    assert res["bandit_summary"]["total_pulls"] == 9


def test_d18_discovery_autopilot_offline_pause_and_fixture_completion(tmp_path: Path):
    """Sec 14 & 15: Autopilot pauses truthfully when no live VLM is configured and completes end-to-end with explicit fixture."""
    repo_root = Path(__file__).resolve().parents[2]
    spec = {
        "name": "Autopilot D18",
        "weakness_type": "clearance_boundary",
        "partition": "DISCOVERY",
        "request_budget": 10,
        "generation_count": 4,
        "margin_mm": 4.0,
    }

    offline = run_discovery_autopilot(tmp_path, repo_root, spec=spec, fixture_evaluator=None)
    assert offline["autopilot_status"] == "PAUSED_AWAITING_AUTHORIZED_LIVE_INFERENCE"
    assert offline["partition_isolated"] is True
    assert offline["capsule_verified"] is True

    fix = run_discovery_autopilot(tmp_path, repo_root, spec=spec, fixture_evaluator=lambda t: True)
    assert fix["autopilot_status"] == "COMPLETED_FIXTURE_VALIDATION_ONLY"
    assert fix["evidence_type"] == "DETERMINISTIC_FIXTURE_NOT_REAL_MODEL_DATA"
    assert fix["hypothesis_status"] == "SUPPORTED"
    assert fix["capsule_verified"] is True


def test_d18_api_routes_and_78_gate_matrix_integrity():
    """API integration check + programmatic audit verifying all 78 unique gate IDs (E01-E15, P01-P20, S01-S10, C01-C08, D01-D10, N01-N15)."""
    r_diff = client.post("/v1/twin/difficulty", json={"template": "battery_bay", "seed": 42, "target_margin_mm": 3.0})
    assert r_diff.status_code == 200 and r_diff.json()["empirical_model_difficulty"] == "NOT_EVALUATED_UNTIL_GENUINE_MODEL_RESPONSES"

    r_auto = client.post(
        "/v1/twin/autopilot/run",
        json={"spec": {"name": "API Autopilot", "weakness_type": "clearance_boundary", "partition": "DISCOVERY", "request_budget": 8, "generation_count": 2}},
    )
    assert r_auto.status_code == 200
    assert r_auto.json()["autopilot_status"] == "PAUSED_AWAITING_AUTHORIZED_LIVE_INFERENCE"

    # Verify all 78 unique gate IDs exist in SPATIAL_ACCEPTANCE_MATRIX.md
    matrix_txt = (Path(__file__).resolve().parents[2] / "docs" / "submission" / "historical" / "SPATIAL_ACCEPTANCE_MATRIX.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*\*\*([EPSCDN]\d{2}(?:–[EPSCDN]\d{2})?)\*\*\s*\|", matrix_txt, flags=re.M)
    expanded = []
    for gid in rows:
        if "–" in gid:
            a, b = gid.split("–")
            prefix = a[0]
            for num in range(int(a[1:]), int(b[1:]) + 1):
                expanded.append(f"{prefix}{num:02d}")
        else:
            expanded.append(gid)
    assert len(expanded) == 78
    assert len(set(expanded)) == 78
