#!/usr/bin/env python3
"""Gemini CLI AfterAgent continuation hook for ActuGlyph autonomous mission.

Contract:
- Reads optional JSON hook event on stdin.
- Emits valid JSON ONLY on stdout; diagnostics go to stderr.
- Returns {"decision": "allow"} when mission is complete, stopped, expired,
  awaiting security/approval pause, out of executable tasks, or hit no-progress cap.
- Returns {"decision": "deny", "reason": "..."} to request another turn when
  executable work remains within authorized limits.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple


def evaluate_continuation(repo_root: Path, hook_event: Dict[str, Any] | None = None, now_utc: datetime | None = None) -> Tuple[str, str]:
    """Pure decision function returning (decision, reason) where decision is 'allow' or 'deny'."""
    mission_dir = repo_root / ".mission"
    if not mission_dir.exists():
        return ("allow", "No .mission directory found")

    # 1. User STOP file takes immediate precedence
    if (mission_dir / "STOP").exists():
        return ("allow", "Owner STOP file detected; terminating safely")

    # 2. Never intercept genuine security or approval pauses
    event = hook_event or {}
    if event.get("stop_reason") in ("security_policy", "approval_required", "user_cancelled"):
        return ("allow", f"Preserving safe pause for stop_reason={event.get('stop_reason')}")

    state_path = mission_dir / "state.json"
    tasks_path = mission_dir / "tasks.json"
    limits_path = mission_dir / "limits.json"
    if not (state_path.exists() and tasks_path.exists()):
        return ("allow", "Missing mission state.json or tasks.json")

    state = json.loads(state_path.read_text(encoding="utf-8"))
    tasks_doc = json.loads(tasks_path.read_text(encoding="utf-8"))
    limits = json.loads(limits_path.read_text(encoding="utf-8")) if limits_path.exists() else {}

    # 3. Completed or non-running mission allows termination
    if state.get("status") != "RUNNING":
        return ("allow", f"Mission status is {state.get('status')}")

    # 4. Deadline check
    now = now_utc or datetime.now(timezone.utc)
    deadline_str = state.get("deadline_at")
    if deadline_str:
        deadline = datetime.fromisoformat(deadline_str.replace("Z", "+00:00"))
        if now >= deadline:
            return ("allow", "Execution deadline expired; checkpoint and stop")

    # 5. No-progress retry limit check
    max_no_prog = int(limits.get("max_consecutive_no_progress_cycles", 3))
    if int(state.get("consecutive_no_progress_cycles", 0)) >= max_no_prog:
        return ("allow", f"Consecutive no-progress limit ({max_no_prog}) reached")

    # 6. Check whether any executable (PENDING or IN_PROGRESS) task remains
    executable = [
        t for t in tasks_doc.get("tasks", [])
        if t.get("status") in ("PENDING", "IN_PROGRESS")
    ]
    if not executable:
        return ("allow", "No remaining executable tasks")

    next_task = executable[0]
    return (
        "deny",
        f"Mission incomplete ({len(executable)} executable task(s) remaining). "
        f"Read .mission/state.json and tasks.json and continue with '{next_task['id']}': {next_task['description']}.",
    )


def main() -> int:
    raw = sys.stdin.read().strip()
    event: Dict[str, Any] = {}
    if raw:
        try:
            event = json.loads(raw)
        except json.JSONDecodeError as exc:
            print(f"[mission_continue] Invalid stdin JSON: {exc}", file=sys.stderr)
    repo_root = Path(__file__).resolve().parents[2]
    decision, reason = evaluate_continuation(repo_root, hook_event=event)
    print(json.dumps({"decision": decision, "reason": reason}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
