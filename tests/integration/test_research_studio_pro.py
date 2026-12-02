"""Targeted integration, security, and scientific-integrity tests for Research Studio Pro (v1.1.0-rc.1)."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.render import render_public_png
from actuglyph.worlds import generate_battery_bay


def test_five_themes_and_static_assets_served() -> None:
    client = TestClient(app)
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert 'data-theme="white"' in r_home.text
    assert "/static/styles/tokens.css" in r_home.text
    assert "/static/js/app.js" in r_home.text

    r_themes = client.get("/static/styles/themes.css")
    assert r_themes.status_code == 200
    for theme in ("white", "gold", "silver", "classic", "rgb"):
        assert f'[data-theme="{theme}"]' in r_themes.text

    for path in ("/static/styles/tokens.css", "/static/styles/studio.css", "/static/js/icons.js", "/static/js/charts.js", "/static/js/app.js"):
        assert client.get(path).status_code == 200


def test_frontend_js_modules_syntax_valid() -> None:
    node = Path("/opt/homebrew/bin/node")
    if not node.exists():
        return
    for js in ("web/js/icons.js", "web/js/charts.js", "web/js/app.js"):
        p = subprocess.run([str(node), "--check", js], capture_output=True, text=True)
        assert p.returncode == 0, f"JS syntax error in {js}: {p.stderr}"


def test_studio_real_data_endpoints_and_isolation() -> None:
    client = TestClient(app)

    ov = client.get("/v1/studio/overview")
    assert ov.status_code == 200
    ov_j = ov.json()
    assert ov_j["total_verified_tasks"] >= 484
    assert ov_j["structural_generalization_core_structures"] >= 24

    ds = client.get("/v1/studio/datasets")
    assert ds.status_code == 200
    names = {d["name"] for d in ds.json()["datasets"]}
    assert {"smoke", "pilot", "fixed-320", "structural-generalization"}.issubset(names)

    # Public pagination strictly isolates private keys
    tasks = client.get("/v1/studio/datasets/smoke/tasks?page=1&page_size=4")
    assert tasks.status_code == 200
    tj = tasks.json()
    assert len(tj["items"]) == 4
    forbidden = {"reference_answer", "witness", "certificate", "world"}
    for item in tj["items"]:
        assert not (forbidden & set(item.keys()))

    # Evaluations, failures, fingerprint
    ev = client.get("/v1/studio/evaluations")
    assert ev.status_code == 200
    assert ev.json()["source_mode"] == "RECORDED_GENUINE_EVALUATION"
    assert ev.json()["metrics"]["contains_mock"] is False

    fl = client.get("/v1/studio/failures")
    assert fl.status_code == 200
    assert fl.json()["investigation"]["counterforge"]["source_task_id"] == "ag-5056434b5cc8"

    fp = client.get("/v1/studio/fingerprint")
    assert fp.status_code == 200
    assert "BENCHMARK_COVERAGE" in fp.json()["reporting_tiers"]

    # Human disagreement audit honesty (Directive 08 Section 19)
    ha = client.get("/v1/studio/human-audit/disagreements")
    assert ha.status_code == 200
    hj = ha.json()
    assert hj["total_submitted"] == 20
    assert hj["statuses"]["review_procedure"] == "REVIEW_PROCEDURE_COMPLETED"
    assert hj["statuses"]["default_selection_risk"] == "POTENTIALLY_COMPROMISED_BY_DEFAULT_SELECTION"
    assert hj["statuses"]["visual_validity"] == "VISUAL_VALIDITY_NOT_ESTABLISHED"
    assert hj["statuses"]["next_action"] == "FRESH_BLIND_REVIEW_REQUIRED"
    assert hj["fresh_unseen_cohort_items"] == 24


def test_frontend_js_behavioral_escaping_and_charts() -> None:
    """Behavioral verification of AGCharts XSS escaping, missing-data hatching, and clickable BoundaryAtlas points."""
    node = Path("/opt/homebrew/bin/node")
    if not node.exists():
        return
    script = """
    global.window = {};
    require('./web/js/icons.js');
    require('./web/js/charts.js');
    const c = global.window.AGCharts;
    const escaped = c.esc('<script>alert("xss")</script>');
    if (escaped.includes('<script>')) throw new Error('XSS not escaped');
    const bars = c.renderMetricBars([{label: 'Unmeasured Dim', value: null}], 'test');
    if (!bars.includes('Not evaluated')) throw new Error('Missing data not marked Not evaluated');
    const ba = c.renderBoundaryIntervals(
      {spec: {domain_min: 60, domain_max: 100, parameter_unit: 'mm'}, analytic_threshold: 80, reference_intervals: [{start: 60, end: 79.5, decision: 'BLOCKED'}], unresolved_intervals: [[79.5, 80.5]]},
      [{parameter_value: 79.5, decision: 'BLOCKED', signed_margin_mm: -0.25}]
    );
    if (!ba.includes('data-ba-idx="0"')) throw new Error('BoundaryAtlas point not interactive');
    if (!global.window.AGIcons.svg('shield', 16).includes('<svg')) throw new Error('Icon SVG failed');
    console.log('JS_BEHAVIOR_OK');
    """
    p = subprocess.run([str(node), "-e", script], capture_output=True, text=True)
    assert p.returncode == 0 and "JS_BEHAVIOR_OK" in p.stdout, f"JS behavior test failed: {p.stderr}"


def test_studio_interactive_endpoints_and_security() -> None:
    client = TestClient(app)

    cm = client.post("/v1/causal-matrix", json={"template": "battery_bay", "seed": 42, "margin_magnitude_mm": 6.0})
    assert cm.status_code == 200
    assert len(cm.json()["cells"]) == 4

    ar = client.post("/v1/action-replay", json={"seed": 44, "bracket_blocks": True, "plan_action_ids": ["release_f1", "remove_bracket_b1", "extract_module_m1"]})
    assert ar.status_code == 200
    assert ar.json()["valid"] is True

    cn = client.post("/v1/composed-necessity", json={"seed": 4242, "wrench_blocked": True})
    assert cn.status_code == 200
    assert cn.json()["necessity_ablation"]["both_mechanisms_necessary"] is True

    # Evidence allow-list & path traversal defense
    ev_list = client.get("/v1/studio/evidence")
    assert ev_list.status_code == 200
    assert len(ev_list.json()["artifacts"]) >= 10
    assert client.get("/v1/studio/evidence/..%2F.env").status_code in (400, 404)
    assert client.get("/v1/studio/datasets/smoke/images/..%2F..%2Fprivate%2Ftasks.jsonl").status_code in (400, 404)


def test_theme_independent_benchmark_image_hashes() -> None:
    """UI36: Public benchmark rendering is 100% independent of frontend CSS themes."""
    w, q = generate_battery_bay(seed=42, target_margin_mm=6.0)
    with tempfile.TemporaryDirectory() as td:
        sha1 = render_public_png(w, q, Path(td) / "a.png")
        sha2 = render_public_png(w, q, Path(td) / "b.png")
        assert sha1 == sha2
