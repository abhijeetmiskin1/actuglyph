"""Tests for v1.5.0-rc.17 Hackathon-Winning Showcase: Beat-the-AI, v3.1-Debiased Cohort & HF/Evals Export."""

from __future__ import annotations

import json
from pathlib import Path
from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin.hackathon_showcase import (
    build_hf_eval_export,
    generate_debiased_v31_cohort,
    load_beat_the_ai_challenges,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def test_beat_the_ai_challenge_serves_real_archived_cases() -> None:
    res = load_beat_the_ai_challenges(REPO_ROOT, limit=5)
    assert res["available"] is True
    assert res["evidence_tier"] == "ARCHIVED_MODEL_EVIDENCE"
    assert res["case_count"] == 5
    for c in res["cases"]:
        assert c["image_data_url"].startswith("data:image/png;base64,")
        assert c["reveal"]["reference_answer"] in ("A", "B", "C", "D")

    r = client.get("/v1/twin/challenge/cases?limit=4")
    assert r.status_code == 200
    assert r.json()["case_count"] == 4


def test_v31_debiased_cohort_eliminates_option_shortcut() -> None:
    out = generate_debiased_v31_cohort(REPO_ROOT)
    m = out["manifest"]
    sa = out["shortcut_audit"]
    assert m["benchmark_id"] == "actuglyph-compositional-physics-v3.1-debiased"
    assert m["accepted_tasks"] == 80
    assert m["blindshield_failures"] == 0
    assert m["answer_letter_balance"] == {"A": 40, "B": 40}
    assert sa["no_vision_majority_baseline"] == 0.5
    assert sa["visual_necessity_anti_shortcut_score"] >= 0.95
    assert sa["classification"] == "STRONG_VISUAL_NECESSITY"


def test_hf_eval_jsonl_export_is_blindshield_clean() -> None:
    exp = build_hf_eval_export(REPO_ROOT, "structural-generalization")
    assert exp["blindshield_sanitized"] is True
    assert exp["private_answers_included"] is False
    assert exp["record_count"] == 92
    first = json.loads(exp["jsonl_content"].splitlines()[0])
    assert "reference_answer" not in first
    assert first["id"].startswith("pub-")

    r = client.get("/v1/twin/export/hf-eval-pack/structural-generalization")
    assert r.status_code == 200
    assert r.json()["record_count"] == 92


def test_phase_transition_sweep_locates_boundary_with_dual_engine_agreement() -> None:
    r = client.post("/v1/twin/stress-sweep?template=battery_bay&seed=42&steps=10")
    assert r.status_code == 200
    body = r.json()
    assert body["steps"] == 10
    assert body["all_dual_engine_agreed"] is True
    assert body["dual_engine_agreement_rate"] == 1.0
    assert body["blocked_count"] >= 4
    assert body["feasible_count"] >= 4
    lo, hi = body["phase_transition_bracket_mm"]
    assert lo is not None and hi is not None and lo < hi
