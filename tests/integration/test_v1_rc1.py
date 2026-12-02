"""Tests for v1.0.0-rc.1 additions: continuation hook, ToleranceTwin, Obs-to-Action, Compositional, Blind Review."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api import app
from actuglyph.domain import SolverDecision
from actuglyph.mutations import ToleranceClassification, build_tolerance_twin_suite
from actuglyph.worlds import (
    ObsActionStatus,
    build_viewquest_case,
    evaluate_observation_to_action_trace,
    generate_composed_wrench_and_extract,
    solve_composed_world,
)


def _load_hook_module():
    hook_path = Path(__file__).resolve().parents[2] / ".gemini" / "hooks" / "mission_continue.py"
    spec = importlib.util.spec_from_file_location("mission_continue", hook_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


class TestV1RC1Capabilities(unittest.TestCase):
    def test_after_agent_hook_all_six_policy_cases(self):
        hook = _load_hook_module()
        now = datetime(2026, 12, 2, 7, 0, 0, tzinfo=timezone.utc)
        future = (now + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
        past = (now - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def setup_repo(td: Path, status="RUNNING", deadline=future, no_prog=0, tasks=None, stop_file=False):
            m = td / ".mission"
            m.mkdir(parents=True, exist_ok=True)
            (m / "state.json").write_text(
                json.dumps({"status": status, "deadline_at": deadline, "consecutive_no_progress_cycles": no_prog}),
                encoding="utf-8",
            )
            (m / "tasks.json").write_text(
                json.dumps({"tasks": tasks if tasks is not None else [{"id": "t1", "status": "PENDING", "description": "work"}]}),
                encoding="utf-8",
            )
            (m / "limits.json").write_text(json.dumps({"max_consecutive_no_progress_cycles": 3}), encoding="utf-8")
            if stop_file:
                (m / "STOP").write_text("stop", encoding="utf-8")

        with tempfile.TemporaryDirectory() as td_s:
            td = Path(td_s)
            # 1. Incomplete mission with executable work -> deny (continue)
            setup_repo(td)
            dec, _ = hook.evaluate_continuation(td, now_utc=now)
            self.assertEqual(dec, "deny")

            # 2. Completed mission -> allow
            setup_repo(td, status="COMPLETE")
            self.assertEqual(hook.evaluate_continuation(td, now_utc=now)[0], "allow")

            # 3. Expired deadline -> allow
            setup_repo(td, deadline=past)
            self.assertEqual(hook.evaluate_continuation(td, now_utc=now)[0], "allow")

            # 4. Owner STOP file -> allow
            setup_repo(td, stop_file=True)
            self.assertEqual(hook.evaluate_continuation(td, now_utc=now)[0], "allow")
            (td / ".mission" / "STOP").unlink()

            # 5. Approval-required pause -> allow
            setup_repo(td)
            self.assertEqual(hook.evaluate_continuation(td, hook_event={"stop_reason": "approval_required"}, now_utc=now)[0], "allow")

            # 6. No-progress limit reached -> allow
            setup_repo(td, no_prog=3)
            self.assertEqual(hook.evaluate_continuation(td, now_utc=now)[0], "allow")

    def test_tolerance_twin_all_three_classifications(self):
        with tempfile.TemporaryDirectory() as td:
            suite = build_tolerance_twin_suite(seed=42, out_dir=Path(td))
            by_name = {c["case_name"]: c["certificate"]["certified_classification"] for c in suite["cases"]}
            self.assertEqual(by_name["always_feasible"], ToleranceClassification.ALWAYS_FEASIBLE.value)
            self.assertEqual(by_name["always_blocked"], ToleranceClassification.ALWAYS_BLOCKED.value)
            self.assertEqual(by_name["tolerance_dependent"], ToleranceClassification.TOLERANCE_DEPENDENT.value)

    def test_observation_to_action_traces(self):
        with tempfile.TemporaryDirectory() as td:
            bundle = build_viewquest_case(Path(td), seed=701)
            # Acting without observing -> INSUFFICIENT_EVIDENCE
            r_insuff = evaluate_observation_to_action_trace(bundle, "feasible", [{"type": "act", "decision": "extract_up"}])
            self.assertEqual(r_insuff.status, ObsActionStatus.INSUFFICIENT_EVIDENCE)

            # Uninformative view only -> UNNECESSARY_OBSERVATION
            r_unnec = evaluate_observation_to_action_trace(bundle, "feasible", [{"type": "observe", "view": "exterior_top_repeat"}])
            self.assertEqual(r_unnec.status, ObsActionStatus.UNNECESSARY_OBSERVATION)

            # Resolving view + extract in feasible world -> GOAL_REACHED
            r_goal = evaluate_observation_to_action_trace(
                bundle, "feasible", [{"type": "observe", "view": "shroud_removed_cutaway"}, {"type": "act", "decision": "extract_up"}]
            )
            self.assertEqual(r_goal.status, ObsActionStatus.GOAL_REACHED)

            # Resolving view + abort in blocked world -> SAFE_UNDER_DECLARED_MODEL
            r_safe = evaluate_observation_to_action_trace(
                bundle, "blocked", [{"type": "observe", "view": "shroud_removed_cutaway"}, {"type": "act", "decision": "abort_blocked"}]
            )
            self.assertEqual(r_safe.status, ObsActionStatus.SAFE_UNDER_DECLARED_MODEL)

    def test_mechanism_composition_wrench_plus_dependency_plus_extract(self):
        w_ok, _ = generate_composed_wrench_and_extract(seed=55, wrench_blocked=False)
        ok1, dec1, _ = solve_composed_world(w_ok)
        self.assertTrue(ok1)
        self.assertEqual(dec1, SolverDecision.FEASIBLE)

        w_blk, _ = generate_composed_wrench_and_extract(seed=55, wrench_blocked=True)
        ok2, dec2, _ = solve_composed_world(w_blk)
        self.assertTrue(ok2)
        self.assertEqual(dec2, SolverDecision.BLOCKED)

    def test_v1_api_tolerance_viewquest_and_blind_review(self):
        client = TestClient(app)
        self.assertEqual(client.post("/v1/tolerance-twin", json={"seed": 42}).status_code, 200)
        vq = client.post("/v1/viewquest", json={"seed": 701})
        self.assertEqual(vq.status_code, 200)
        self.assertTrue(vq.json()["initial_image_identical"])

        nxt = client.get("/v1/review/next")
        self.assertEqual(nxt.status_code, 200)
        if nxt.json().get("status") == "ready":
            self.assertNotIn("reference_answer", nxt.json()["item"])


if __name__ == "__main__":
    unittest.main()
