"""Targeted tests for Directive 15 Discovery Intelligence (Gates D01-D10) and UI control binding."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin import compute_discovery_comparison_metrics, verify_partition_isolation


def test_discovery_campaign_lifecycle_fingerprints_synthesis_and_isolation() -> None:
    client = TestClient(app)

    # D04 & D05: Real archived pilot failure fingerprints (separates HTTP 429 transport from valid failures)
    fp = client.get("/v1/twin/campaigns/fingerprints")
    assert fp.status_code == 200
    fpd = fp.json()
    assert fpd["evidence_type"] == "RECORDED_REAL_INFERENCE"
    assert fpd["available"] is True
    assert fpd["total_requested"] == 24
    assert fpd["transport_failures_excluded_from_reasoning"] >= 0
    assert fpd["valid_responses"] + fpd["transport_failures_excluded_from_reasoning"] == 24

    # D01, D02, D03: Create & persist frozen campaign with budget enforcement
    c = client.post(
        "/v1/twin/campaigns",
        json={
            "name": "Directive 15 Boundary Discovery",
            "scientific_objective": "Probe clearance boundary and spatial detour weaknesses",
            "request_budget": 24,
            "generation_limit": 8,
        },
    )
    assert c.status_code == 200
    cd = c.json()
    cid = cd["campaign_id"]
    assert cd["frozen_config_hash"]
    assert cd["usage"]["remaining_budget"] == 24

    # D06 & D07: Synthesize verified tasks into DISCOVERY and CONFIRMATION partitions with zero family overlap
    s_disc = client.post(
        f"/v1/twin/campaigns/{cid}/synthesize",
        json={"weakness_type": "clearance_boundary", "partition": "DISCOVERY", "count": 4},
    )
    assert s_disc.status_code == 200
    assert s_disc.json()["accepted_count"] == 4
    assert s_disc.json()["partition_isolation"]["isolated"] is True

    s_conf = client.post(
        f"/v1/twin/campaigns/{cid}/synthesize",
        json={"weakness_type": "spatial_planning_detour", "partition": "CONFIRMATION", "count": 3},
    )
    assert s_conf.status_code == 200
    assert s_conf.json()["accepted_count"] == 3
    assert s_conf.json()["partition_isolation"]["isolated"] is True

    # FIXED partition must be locked (rejected with 400)
    assert client.post(
        f"/v1/twin/campaigns/{cid}/synthesize",
        json={"weakness_type": "clearance_boundary", "partition": "FIXED", "count": 2},
    ).status_code == 400

    # D10: Reproducible campaign evidence export
    exp = client.get(f"/v1/twin/campaigns/{cid}/export")
    assert exp.status_code == 200
    assert exp.json()["partition_isolation"]["isolated"] is True
    assert exp.json()["campaign"]["campaign_id"] == cid

    # D09: Fair discovery comparison metrics
    cmp_m = compute_discovery_comparison_metrics(
        [{"task_id": "t1", "verified_failure": True}, {"task_id": "t2", "transport_error": True}],
        [{"task_id": "r1", "verified_failure": False}, {"task_id": "r2", "verified_failure": True}],
    )
    assert cmp_m["targeted_discovery"]["transport_failure_rate"] == 0.5
    assert cmp_m["random_baseline"]["verified_distinct_failures_per_request"] == 0.5


def test_twinlab_ui_all_buttons_and_tabs_bound() -> None:
    root = Path(__file__).resolve().parents[2]
    tl = (root / "web" / "js" / "twin" / "twinlab.js").read_text(encoding="utf-8")
    btn_ids = re.findall(r'<button[^>]*\sid="([^"]+)"', tl)
    unbound = [bid for bid in btn_ids if f'getElementById("{bid}")' not in tl]
    assert unbound == [], f"Unbound button IDs: {unbound}"

    tab_btns = re.findall(r'data-tab="([^"]+)"', tl)
    tab_handlers = re.findall(r'activeTab === "([^"]+)"', tl)
    missing = [t for t in tab_btns if t not in tab_handlers]
    assert missing == [], f"Missing tab handlers: {missing}"
    assert "discovery" in tab_btns
