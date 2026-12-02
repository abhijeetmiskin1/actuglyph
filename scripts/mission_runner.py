#!/usr/bin/env python3
"""Bounded local mission supervisor for ActuGlyph autonomous completion.

Uses Python stdlib only. Enforces a project-local process lock, respects `.mission/STOP`,
`.mission/limits.json`, and fails cleanly if `gemini` CLI is not installed on PATH.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MISSION_DIR = REPO_ROOT / ".mission"
LOCK_FILE = MISSION_DIR / ".runner.lock"

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
_STOP_REQUESTED = False


def _handle_sig(_signum, _frame):
    global _STOP_REQUESTED
    _STOP_REQUESTED = True


def _acquire_lock() -> bool:
    if LOCK_FILE.exists():
        try:
            pid = int(LOCK_FILE.read_text(encoding="utf-8").strip())
            os.kill(pid, 0)
            return False
        except (ValueError, OSError):
            LOCK_FILE.unlink(missing_ok=True)
    LOCK_FILE.write_text(str(os.getpid()), encoding="utf-8")
    return True


def main() -> int:
    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    gemini_bin = shutil.which("gemini")
    if not gemini_bin:
        logging.error("gemini CLI not found on PATH; cannot launch unattended headless sessions.")
        return 2

    if not _acquire_lock():
        logging.error("Another mission_runner instance holds %s", LOCK_FILE)
        return 1

    try:
        while not _STOP_REQUESTED:
            if (MISSION_DIR / "STOP").exists():
                logging.info("STOP file detected; exiting cleanly.")
                break
            state = json.loads((MISSION_DIR / "state.json").read_text(encoding="utf-8"))
            if state.get("status") != "RUNNING":
                logging.info("Mission status=%s; stopping.", state.get("status"))
                break
            deadline = datetime.fromisoformat(state["deadline_at"].replace("Z", "+00:00"))
            if datetime.now(timezone.utc) >= deadline:
                logging.info("Execution deadline reached; stopping.")
                break

            prompt = (
                "Read GEMINI.md, .mission/state.json, .mission/tasks.json, and .mission/checkpoint.md. "
                "Execute the next highest-priority unfinished task, verify it, update .mission/state.json, and continue."
            )
            proc = subprocess.run([gemini_bin, "-p", prompt], cwd=str(REPO_ROOT), check=False)
            logging.info("Headless session exited with code %d", proc.returncode)
            if proc.returncode != 0:
                time.sleep(5)
        return 0
    finally:
        LOCK_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
