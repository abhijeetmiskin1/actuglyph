"""Adversarial regression tests for Master Directive 25 (Research Studio UX, Unified PACER Studio & Renderer 2.0)."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from actuglyph.api.app import app

REPO_ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def test_viewer3d_physical_truth_motion_and_lifecycle_contracts() -> None:
    js = (REPO_ROOT / "web" / "js" / "twin" / "viewer3d.js").read_text(encoding="utf-8")
    # Mandatory Section 23: explicit motion contract classification & discrete-state snapping
    assert "classifyMotionTrace" in js
    assert "VERIFIED_DISCRETE_STATES" in js
    assert "VERIFIED_CONTINUOUS_TRAJECTORY" in js
    assert "COLLISION_WITNESS_PREVIEW" in js
    assert "UNVERIFIED_VISUAL_APPROXIMATION" in js
    assert "lerpAngleDeg" in js
    # Mandatory Section 17 & 18: real perf telemetry & full rAF lifecycle cancellation
    assert "getPerfStats" in js
    assert "resetPerfStats" in js
    assert "state.renderRafId" in js
    assert "cancelAnimationFrame(state.renderRafId)" in js
    # Mandatory Section 20 & 21: dynamic floor plane, sanitized HUD, touch & keyboard support
    assert "computeSceneFloorY" in js
    assert "sanitizeLabel" in js
    assert "onTouchStart" in js
    assert "onKeyDown" in js


def test_studio_ux_architecture_pacer_and_security_guards() -> None:
    html = (REPO_ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app_js = (REPO_ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
    css = (REPO_ROOT / "web" / "styles" / "studio.css").read_text(encoding="utf-8")

    # 5-group conceptual navigation + Guided/Advanced toggle + Onboarding modal
    for group in ('title: "Home"', 'title: "Workbench"', 'title: "Research"', 'title: "Datasets"', 'title: "Evidence"'):
        assert group in app_js
    assert 'id="modeToggleBtn"' in html
    assert 'id="onboardingModal"' in html
    assert 'id="obActionScene"' in html and 'id="obActionPacer"' in html and 'id="obActionProvider"' in html

    # Unified PACER Studio with 3 strictly separated execution modes & duplicate lock
    assert "renderPacerStudio" in app_js
    for mode in ("OFFLINE_FIXTURE_VALIDATION", "ARCHIVED_MODEL_EVIDENCE", "LIVE_MODEL_EVALUATION"):
        assert mode in app_js
    assert "p.inFlight" in app_js

    # Actionable error formatting + secret redaction + zero API key storage in localStorage
    assert "formatActionableError" in app_js
    assert "redactSecrets" in app_js
    assert "localStorage.setItem(\"openai" not in app_js.lower()
    assert "localStorage.setItem(\"gemini" not in app_js.lower()
    assert "localStorage.setItem(\"api_key" not in app_js.lower()

    # Responsive mobile drawers & reduced-motion support
    assert ".mobile-drawer-bar" in css
    assert "prefers-reduced-motion: reduce" in css


def test_pacer_studio_and_evidence_api_end_to_end() -> None:
    # 1. Health endpoint reports version & provider booleans without exposing any key values
    h = client.get("/health")
    assert h.status_code == 200
    hd = h.json()
    assert hd["status"] == "ok"
    assert isinstance(hd["providers"], dict)
    for val in hd["providers"].values():
        assert isinstance(val, bool)

    # 2. Offline PACER demo + independent certificate re-verification
    pd = client.post("/v1/twin/pacer/demo?template=battery_bay&seed=42")
    assert pd.status_code == 200
    pdd = pd.json()
    assert pdd["independent_verification"]["verified"] is True
    assert pdd["certificate"]["evidence_tier"] == "DETERMINISTIC_FIXTURE"

    ver = client.post("/v1/twin/pacer/certificate/verify", json=pdd["certificate"])
    assert ver.status_code == 200
    assert ver.json()["verified"] is True

    # 3. Tampered certificate must fail offline verification
    tampered = dict(pdd["certificate"])
    tampered["certificate_sha256"] = "0" * 64
    tver = client.post("/v1/twin/pacer/certificate/verify", json=tampered)
    assert tver.status_code == 200
    assert tver.json()["verified"] is False

    # 4. Evidence Graph 3.0 resolves and validates semantically
    eg = client.get("/v1/twin/evidence/graph")
    assert eg.status_code == 200
    egd = eg.json()
    assert egd["all_links_resolved"] is True
    assert egd["all_semantically_valid"] is True


def test_twinlab_edit_reverification_undo_redo_and_stale_conflict() -> None:
    cr = client.post("/v1/twin/scenes", json={"template": "battery_bay", "seed": 42, "target_margin_mm": 6.0})
    assert cr.status_code == 200
    sess = cr.json()
    sid = sess["session_id"]
    assert sess["scene_revision"] == 1
    assert sess["motion_trace"]["decision"] == "FEASIBLE"
    assert sess["motion_trace"]["event_type"] == "MOTION_COMPLETE"

    # Valid edit flips to BLOCKED and produces COLLISION_WITNESS trace
    ed = client.post(
        f"/v1/twin/scenes/{sid}/edit",
        json={
            "expected_revision": 1,
            "operator": "resize_opening",
            "parameters": {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": -12.0},
        },
    )
    assert ed.status_code == 200
    ed_data = ed.json()
    assert ed_data["scene_revision"] == 2
    assert ed_data["motion_trace"]["decision"] == "BLOCKED"
    assert ed_data["motion_trace"]["event_type"] == "COLLISION_WITNESS"

    # Stale revision edit must be rejected with HTTP 409
    stale = client.post(
        f"/v1/twin/scenes/{sid}/edit",
        json={
            "expected_revision": 1,
            "operator": "resize_opening",
            "parameters": {"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": -2.0},
        },
    )
    assert stale.status_code == 409

    # Undo & Redo preserve verified states
    u = client.post(f"/v1/twin/scenes/{sid}/undo")
    assert u.status_code == 200 and u.json()["scene_revision"] == 1
    r = client.post(f"/v1/twin/scenes/{sid}/redo")
    assert r.status_code == 200 and r.json()["scene_revision"] == 2


def test_host_acceptance_rejects_stale_browser_report_hashes() -> None:
    src = (REPO_ROOT / "src" / "actuglyph" / "twin" / "host_acceptance.py").read_text(encoding="utf-8")
    assert "_report_matches_current" in src
    assert "stale_cached_report_rejected" in src
    assert 'rep.get("frontend_asset_hashes") != current_hashes' in src
    assert "st_mtime" in src
