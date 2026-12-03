"""Tests for v1.5.0-rc.21 Future-Tech Engine: VLA Safety Shield, RLHF/DPO Preference Pairs & Proof Cache Benchmark."""

from __future__ import annotations

import json
from fastapi.testclient import TestClient

from actuglyph.api.app import app

client = TestClient(app)


def test_vla_safety_shield_intercepts_collision_and_allows_safe_margin() -> None:
    r_block = client.post("/v1/twin/future/vla-shield?template=battery_bay&seed=42&target_margin_mm=-4.0&min_safety_buffer_mm=2.0")
    assert r_block.status_code == 200
    b = r_block.json()
    assert b["shield_verdict"] == "INTERCEPT_AND_BLOCK"
    assert b["actuation_allowed"] is False
    assert b["dual_engine"]["agreed"] is True
    assert b["safe_recovery_plan"] is not None
    assert len(b["safety_certificate_sha256"]) == 64

    r_allow = client.post("/v1/twin/future/vla-shield?template=battery_bay&seed=42&target_margin_mm=6.0&min_safety_buffer_mm=2.0")
    assert r_allow.status_code == 200
    a = r_allow.json()
    assert a["shield_verdict"] == "ALLOW_ACTUATION"
    assert a["actuation_allowed"] is True
    assert a["safe_recovery_plan"] is None


def test_rlhf_dpo_preference_pairs_export_from_v31_debiased() -> None:
    r = client.get("/v1/twin/future/rlhf-pairs/compositional-physics-v3.1-debiased?limit=20")
    assert r.status_code == 200
    body = r.json()
    assert body["export_format"] == "ACTUGLYPH_RLHF_DPO_PREFERENCE_PAIRS_v1"
    assert body["pair_count"] == 20
    first = json.loads(body["jsonl_content"].splitlines()[0])
    assert "prompt" in first and "chosen" in first and "rejected" in first
    assert first["reward_signal"]["chosen"] == 1.0
    assert first["reward_signal"]["rejected"] == 0.0


def test_verification_efficiency_benchmark_demonstrates_cache_speedup() -> None:
    r = client.post("/v1/twin/future/perf-benchmark?iterations=12")
    assert r.status_code == 200
    body = r.json()
    assert body["tasks_evaluated"] == 12
    assert body["cache_hit_rate"] == 1.0
    assert body["measured_speedup_x"] >= 1.5
    assert body["warm_tasks_per_sec"] > body["cold_tasks_per_sec"]
