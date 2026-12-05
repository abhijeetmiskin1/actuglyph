"""Tests for ActuGlyph v2.0.0 Phase 2: MCP Physics Oracle Server & Certified URDF ROS 2 Exporter."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.mcp_server import handle_mcp_request

client = TestClient(app)


def test_mcp_server_initialize_list_and_call_physics_oracles() -> None:
    init_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_resp["result"]["serverInfo"]["name"] == "actuglyph-physics-oracle"

    list_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {t["name"] for t in list_resp["result"]["tools"]}
    assert "verify_multiphysics_mechanoproof" in names
    assert "evaluate_vla_safety_shield" in names
    assert "score_phys_prm_trace" in names

    call_resp = handle_mcp_request({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "verify_multiphysics_mechanoproof",
            "arguments": {"clearance_mm": 2.0, "peg_width_mm": 48.0, "insertion_depth_mm": 12.0, "friction_mu": 0.5, "tilt_deg": 14.0},
        },
    })
    structured = call_resp["result"]["structuredContent"]
    assert structured["caught_v15_blind_spot"] is True
    assert structured["v16_multiphysics_verdict"] == "PHYSICALLY_UNSAFE"

    r = client.get("/v1/twin/mcp/tools")
    assert r.status_code == 200
    assert r.json()["tool_count"] == 5


def test_certified_urdf_export_valid_xml_for_ros2_and_isaac() -> None:
    cr = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "target_margin_mm": 6.0})
    assert cr.status_code == 200
    sid = cr.json()["session_id"]

    ur = client.get(f"/v1/twin/scenes/{sid}/export/urdf")
    assert ur.status_code == 200
    body = ur.json()
    assert body["units"] == "meters"
    assert body["link_count"] >= 4
    root = ET.fromstring(body["urdf_xml"])
    assert root.tag == "robot"
    assert len(root.findall("link")) == body["link_count"] + 1  # + world_base
    assert len(root.findall("joint")) == body["link_count"]
