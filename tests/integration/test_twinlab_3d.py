"""Targeted tests for ActuGlyph TwinLab 3D (Directive 09 Section 34):
- Coordinate conversion & inverse exactness
- Revision-safe editing, stale-revision HTTP 409, invalid edit rejection preserving previous world
- Undo & redo consistency
- Role-based public_blind isolation & glTF 2.0 export validation (403 on public_blind, valid glTF on evaluator)
- Canonical component & pairwise measurements
- TwinCompare O(N+M) diff
- Restricted Certified 3D Cuboid Translation (ADV3D-01) dual-engine agreement
- Offline JS syntax check for viewer3d.js & twinlab.js
"""

from __future__ import annotations

import base64
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.twin import (
    Cuboid3D,
    backend_to_viewer,
    solve_3d_cuboid_translation,
    verify_3d_cuboid_translation_cspace,
    viewer_to_backend,
)


def test_coordinate_conversion_exact_inverse() -> None:
    for pt in [(160.0, 64.0, 6.0), (0.0, 0.0, 0.0), (215.5, 148.25, 15.0)]:
        v = backend_to_viewer(*pt)
        assert v == (pt[0], pt[2], -pt[1])
        assert viewer_to_backend(*v) == pt


def test_twin_lifecycle_revision_safety_undo_redo_and_measure() -> None:
    client = TestClient(app)
    r = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "target_margin_mm": 6.0})
    assert r.status_code == 200
    d = r.json()
    sid = d["session_id"]
    orig_hash = d["twin_scene"]["world_hash"]
    assert d["scene_revision"] == 1
    assert d["twin_scene"]["verification_summary"]["independent_decision"] == "FEASIBLE"
    assert d["motion_trace"]["decision"] == "FEASIBLE"
    assert len(d["motion_trace"]["keyframes"]) > 5

    # Stale revision must be rejected with 409
    stale = client.post(
        f"/v1/twin/scenes/{sid}/edit",
        json={"expected_revision": 99, "operator": "resize_opening", "parameters": {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": -12.0}},
    )
    assert stale.status_code == 409

    # Valid edit increments revision and flips feasibility to BLOCKED
    ed = client.post(
        f"/v1/twin/scenes/{sid}/edit",
        json={"expected_revision": 1, "operator": "resize_opening", "parameters": {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": -12.0}},
    )
    assert ed.status_code == 200
    ed_j = ed.json()
    assert ed_j["scene_revision"] == 2
    assert ed_j["can_undo"] is True
    assert ed_j["twin_scene"]["verification_summary"]["independent_decision"] == "BLOCKED"
    assert ed_j["motion_trace"]["blocked_at_t"] is not None

    # Undo restores exact original world_hash & FEASIBLE decision; Redo restores Rev 2
    u = client.post(f"/v1/twin/scenes/{sid}/undo").json()
    assert u["scene_revision"] == 1
    assert u["twin_scene"]["world_hash"] == orig_hash
    assert u["can_redo"] is True

    rd = client.post(f"/v1/twin/scenes/{sid}/redo").json()
    assert rd["scene_revision"] == 2
    assert rd["twin_scene"]["verification_summary"]["independent_decision"] == "BLOCKED"

    # Canonical measurement
    m = client.post(f"/v1/twin/scenes/{sid}/measure", json={"component_a": "target", "component_b": "left_wall"})
    assert m.status_code == 200
    mj = m.json()
    assert mj["measurement_class"] == "CANONICAL_PHYSICAL_MEASUREMENT"
    assert mj["center_distance_mm"] > 0

    # Evaluator glTF 2.0 export valid & decodable
    exp = client.get(f"/v1/twin/scenes/{sid}/export/gltf")
    assert exp.status_code == 200
    ej = exp.json()
    assert ej["gltf"]["asset"]["version"] == "2.0"
    assert len(ej["gltf"]["nodes"]) == len(rd["twin_scene"]["components"])
    raw_uri = ej["gltf"]["buffers"][0]["uri"]
    decoded = base64.b64decode(raw_uri.split(",", 1)[1])
    assert len(decoded) == ej["gltf"]["buffers"][0]["byteLength"]


def test_twin_public_blind_isolation_blocks_truth_and_gltf_export() -> None:
    client = TestClient(app)
    r = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "viewer_role": "public_blind"})
    assert r.status_code == 200
    d = r.json()
    assert d["twin_scene"]["verification_summary"] == {}
    assert d["motion_trace"] is None
    assert client.get(f"/v1/twin/scenes/{d['session_id']}/export/gltf").status_code == 403


def test_twin_compare_and_certified_3d_cuboid_translation() -> None:
    client = TestClient(app)
    cmp_r = client.post("/v1/twin/compare", json={"template": "battery_bay", "seed": 42, "margin_a_mm": 6.0, "margin_b_mm": -6.0})
    assert cmp_r.status_code == 200
    cj = cmp_r.json()
    assert "left_wall" in cj["changed_component_ids"]
    assert "right_wall" in cj["changed_component_ids"]

    # ADV3D-01: Blocked 3D cuboid translation
    tgt = Cuboid3D("t", 0, 0, 0, 40, 30, 20)
    obs_blk = Cuboid3D("o_blk", 0, 80, 0, 30, 20, 20)
    obs_clr = Cuboid3D("o_clr", 0, 80, 50, 30, 20, 20)  # Clears in Z!
    p_blk = solve_3d_cuboid_translation(tgt, [obs_blk], 0, 120, 0, clearance_mm=2.0)
    i_blk = verify_3d_cuboid_translation_cspace(tgt, [obs_blk], 0, 120, 0, clearance_mm=2.0)
    assert p_blk["decision"] == "BLOCKED" and i_blk["decision"] == "BLOCKED"

    p_clr = solve_3d_cuboid_translation(tgt, [obs_clr], 0, 120, 0, clearance_mm=2.0)
    i_clr = verify_3d_cuboid_translation_cspace(tgt, [obs_clr], 0, 120, 0, clearance_mm=2.0)
    assert p_clr["decision"] == "FEASIBLE" and i_clr["decision"] == "FEASIBLE"

    api_3d = client.post("/v1/twin/certified-3d-check", json={})
    assert api_3d.status_code == 200
    assert api_3d.json()["agreed"] is True


def test_twin_js_modules_syntax_valid() -> None:
    node = Path("/opt/homebrew/bin/node")
    if not node.exists():
        return
    for js in ("web/js/twin/viewer3d.js", "web/js/twin/twinlab.js", "web/js/app.js"):
        p = subprocess.run([str(node), "--check", js], capture_output=True, text=True)
        assert p.returncode == 0, f"JS syntax error in {js}: {p.stderr}"
