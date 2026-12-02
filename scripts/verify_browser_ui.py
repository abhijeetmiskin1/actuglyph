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

        browser.close()

    report = {
        "status": "PASS" if not console_errors else "FAIL",
        "captured_count": len(captured),
        "captured": captured,
        "console_errors": console_errors,
    }
    Path("verification/browser-ui-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if not console_errors else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"))
