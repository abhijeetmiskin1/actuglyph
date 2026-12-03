"""Host-side Playwright visual verification & screenshot capture runner for Research Studio Pro.

Run on the macOS host (outside restricted sandboxes) with Playwright installed:
    .venv/bin/python scripts/verify_browser_ui.py
Captures all 14 representative screenshots into verification/screenshots/ and verifies
zero console errors across all 5 themes, Jury Presentation Mode, and mobile viewport.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCREENSHOTS = [
    ("01-overview-white.png", "overview", "white", (1440, 900)),
    ("02-world-lab-gold.png", "world-lab", "gold", (1440, 900)),
    ("03-proof-lab-silver.png", "proof-lab", "silver", (1440, 900)),
    ("04-model-arena-classic.png", "model-arena", "classic", (1440, 900)),
    ("05-failure-microscope-rgb.png", "failure-lab", "rgb", (1440, 900)),
    ("06-causal-matrix.png", "causal-matrix", "white", (1440, 900)),
    ("07-boundary-atlas.png", "boundary-atlas", "white", (1440, 900)),
    ("08-intervention-iq.png", "intervention-iq", "white", (1440, 900)),
    ("09-advanced-intelligence.png", "advanced", "white", (1440, 900)),
    ("10-dataset-hub.png", "dataset-hub", "white", (1440, 900)),
    ("11-human-review.png", "human-review", "white", (1440, 900)),
    ("12-settings.png", "settings", "white", (1440, 900)),
    ("13-jury-mode.png", "jury", "white", (1440, 900)),
    ("14-mobile.png", "overview", "white", (390, 844)),
]


def _run_interactive_twinlab_checks(page, out_dir: Path) -> dict:
    """Exercise P09 (3D drag/orbit), P10 (camera preset + picking), P12 (motion playback), and SVG visuals."""
    checks = {
        "twinlab_loaded": False,
        "p09_orbit_drag_ok": False,
        "p10_camera_and_pick_ok": False,
        "p12_motion_playback_ok": False,
        "svg_intervention_graph_ok": False,
        "svg_adaptive_2d_ok": False,
        "evidence_graph_2_ok": False,
        "pacer_demo_card_ok": False,
        "errors": [],
    }
    page.set_viewport_size({"width": 1440, "height": 900})
    page.select_option("#themeSelect", "white")
    if page.locator("#juryOverlay.open").count():
        page.click("#juryClose")

    nav_btn = page.locator('[data-nav="twinlab"]')
    if nav_btn.count() == 0:
        checks["errors"].append("TwinLab nav button [data-nav='twinlab'] not found")
        return checks

    nav_btn.click()
    page.wait_for_selector("#tlCanvas", timeout=8000)
    page.wait_for_timeout(600)
    checks["twinlab_loaded"] = True

    box = page.locator("#tlCanvas").bounding_box()
    if box and box["width"] > 100 and box["height"] > 100:
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(cx, cy)
        page.mouse.down()
        page.mouse.move(cx + 80, cy - 35, steps=8)
        page.mouse.up()
        page.wait_for_timeout(200)
        checks["p09_orbit_drag_ok"] = True
    else:
        checks["errors"].append("3D canvas bounding box invalid")

    page.click('[data-cam="top"]')
    page.wait_for_timeout(150)
    page.click('[data-cam="isometric"]')
    page.wait_for_timeout(150)
    tree_btns = page.locator("#tlTree [data-cid]")
    if tree_btns.count() > 0:
        tree_btns.first.click()
        page.click("#tlFitSel")
        page.wait_for_timeout(150)
        checks["p10_camera_and_pick_ok"] = True
    else:
        checks["errors"].append("No component tree buttons found for picking")

    page.click("#tlPlay")
    page.wait_for_timeout(350)
    page.click("#tlPause")
    play_lbl_mid = page.locator("#tlPlayLbl").inner_text()
    page.click("#tlResetPlay")
    play_lbl_reset = page.locator("#tlPlayLbl").inner_text()
    checks["p12_motion_playback_ok"] = (play_lbl_reset == "t=0.00" and play_lbl_mid.startswith("t="))

    page.click('[data-tab="discovery"]')
    page.wait_for_selector("#dcIntGraphBtn", timeout=5000)
    page.click("#dcIntGraphBtn")
    page.wait_for_selector('svg[aria-label="Constraint Intervention Graph"]', timeout=8000)
    ig_html = page.locator('svg[aria-label="Constraint Intervention Graph"]').inner_html()
    checks["svg_intervention_graph_ok"] = ("circle" in ig_html and "NaN" not in ig_html)

    page.click("#dcRefine2dBtn")
    page.wait_for_selector('svg[aria-label="Adaptive 2D Boundary Map"]', timeout=8000)
    a2d_html = page.locator('svg[aria-label="Adaptive 2D Boundary Map"]').inner_html()
    checks["svg_adaptive_2d_ok"] = ("circle" in a2d_html and "NaN" not in a2d_html)
    page.screenshot(path=str(out_dir / "15-twinlab-interactive-3d.png"), full_page=False)

    page.click('[data-tab="evidence"]')
    page.wait_for_selector("#evGraphBtn", timeout=5000)
    page.click("#evGraphBtn")
    page.wait_for_timeout(400)
    ev_txt = page.locator("#evOut").inner_text()
    checks["evidence_graph_2_ok"] = ("all_semantically_valid" in ev_txt and "true" in ev_txt.lower())

    page.wait_for_selector("#evPacerDemoBtn", timeout=5000)
    page.click("#evPacerDemoBtn")
    page.wait_for_selector("#evPacerCard .sci-badge", timeout=10000)
    card_txt = page.locator("#evPacerCard").inner_text()
    checks["pacer_demo_card_ok"] = ("A_physical_world_valid" in card_txt and "DETERMINISTIC_FIXTURE" in card_txt)
    return checks


def main(base_url: str = "http://127.0.0.1:8000") -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(json.dumps({"status": "BLOCKED", "reason": "playwright is not installed in this Python environment"}))
        return 2

    out_dir = Path("verification/screenshots")
    out_dir.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.goto(base_url, wait_until="networkidle")

        captured = []
        for fname, view, theme, (w, h) in SCREENSHOTS:
            page.set_viewport_size({"width": w, "height": h})
            page.select_option("#themeSelect", theme)
            if view == "jury":
                page.click("#juryBtnTop")
                page.wait_for_timeout(400)
            else:
                if page.locator("#juryOverlay.open").count():
                    page.click("#juryClose")
                page.click(f'[data-nav="{view}"]')
                page.wait_for_timeout(500)
            page.screenshot(path=str(out_dir / fname), full_page=False)
            captured.append(fname)

        interactive_3d_checks = _run_interactive_twinlab_checks(page, out_dir)
        if interactive_3d_checks.get("twinlab_loaded"):
            captured.append("15-twinlab-interactive-3d.png")

        browser.close()

    interactive_ok = all(
        bool(interactive_3d_checks.get(k))
        for k in (
            "twinlab_loaded",
            "p09_orbit_drag_ok",
            "p10_camera_and_pick_ok",
            "p12_motion_playback_ok",
            "svg_intervention_graph_ok",
            "svg_adaptive_2d_ok",
            "evidence_graph_2_ok",
            "pacer_demo_card_ok",
        )
    )
    passed = (not console_errors) and interactive_ok
    report = {
        "status": "PASS" if passed else "FAIL",
        "captured_count": len(captured),
        "captured": captured,
        "console_errors": console_errors,
        "interactive_3d_checks": interactive_3d_checks,
    }
    Path("verification/browser-ui-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"))
