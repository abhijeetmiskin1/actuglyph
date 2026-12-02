"""Planner parent-pointer telemetry, topological sort, ActionReplay, VisionGuard invalid suite, and API/CLI integration tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, PngImagePlugin

from actuglyph.api import app
from actuglyph.cli import main as cli_main
from actuglyph.datasets import export_blind_human_audit, generate_dataset
from actuglyph.diagnostics import reduce_counterexample, run_faulttrace_probes, world_complexity
from actuglyph.domain import AnswerOption, PlanReplayStatus, Pose, PrivateTaskRecord, PublicTaskRecord, QuestionContract, SolverDecision
from actuglyph.evaluation import MockVisionAdapter, run_evaluation
from actuglyph.evidence import validate_visual_evidence
from actuglyph.metrics import compute_evaluation_metrics
from actuglyph.planner import plan_disassembly, replay_plan, topological_dependency_order
from actuglyph.render import render_public_png
from actuglyph.verifier import verify_action
from actuglyph.worlds import generate_battery_bay, generate_service_assembly


class TestSystemIntegrationAndAdversarialVisual(unittest.TestCase):
    def test_planner_stats_topological_sort_and_replay(self):
        world, _ = generate_service_assembly(seed=7, bracket_blocks=True)
        acyclic, topo, _ = topological_dependency_order(world)
        self.assertTrue(acyclic)
        self.assertLess(topo.index("release_f1"), topo.index("remove_bracket_b1"))

        plan = plan_disassembly(world, motion_checker=verify_action)
        self.assertEqual(plan.decision, SolverDecision.FEASIBLE)
        self.assertEqual(plan.optimal_plan, ("release_f1", "remove_bracket_b1", "extract_module_m1"))
        self.assertGreater(plan.stats.expanded_states, 0)
        self.assertEqual(plan.stats.termination_reason, "optimal_found")

        # Node limit returns UNKNOWN with telemetry
        lim = plan_disassembly(world, motion_checker=verify_action, max_nodes=1)
        self.assertEqual(lim.decision, SolverDecision.UNKNOWN)
        self.assertEqual(lim.stats.termination_reason, "node_limit_reached")

        # Replay checks
        self.assertEqual(
            replay_plan(world, '{"actions":[{"action_id":"remove_bracket_b1"}]}', motion_checker=verify_action).status,
            PlanReplayStatus.INVALID_PRECONDITION,
        )
        self.assertEqual(
            replay_plan(world, '{"actions":[{"action_id":"release_f1"},{"action_id":"extract_module_m1"}]}', motion_checker=verify_action).status,
            PlanReplayStatus.GEOMETRIC_COLLISION,
        )

    def test_adversarial_visual_invalid_candidates_all_rejected(self):
        world, question = generate_battery_bay(seed=33, target_margin_mm=+6.0)
        with tempfile.TemporaryDirectory() as td:
            # 1. Leaky filename
            p_leak = Path(td) / "task_feasible_01.png"
            render_public_png(world, question, p_leak)
            self.assertFalse(validate_visual_evidence(world, question, p_leak, signed_margin_mm=6.0).passed)

            # 2. Unstripped PNG text metadata
            p_meta = Path(td) / "ag-meta.png"
            render_public_png(world, question, p_meta)
            im = Image.open(p_meta)
            info = PngImagePlugin.PngInfo()
            info.add_text("secret", "Yes")
            im.save(p_meta, pnginfo=info)
            self.assertFalse(validate_visual_evidence(world, question, p_meta, signed_margin_mm=6.0).passed)

            # 3. Duplicate option text
            dup_q = question.with_updates(options=(AnswerOption(id="A", text="Yes"), AnswerOption(id="B", text="Yes")))
            p_ok = Path(td) / "ag-ok.png"
            render_public_png(world, question, p_ok)
            self.assertFalse(validate_visual_evidence(world, dup_q, p_ok, signed_margin_mm=6.0).passed)

            # 4. Clipped target outside camera frame
            clipped = world.with_updates(
                components=tuple(c.with_updates(pose=Pose(x=-400, y=50)) if c.id == "target" else c for c in world.components)
            )
            p_clip = Path(td) / "ag-clip.png"
            render_public_png(clipped, question, p_clip)
            self.assertFalse(validate_visual_evidence(clipped, question, p_clip, signed_margin_mm=6.0).passed)

            # 5. Sub-pixel margin (rasterization uncertainty)
            self.assertFalse(validate_visual_evidence(world, question, p_ok, signed_margin_mm=0.2).passed)

    def test_trial_aware_evaluation_cache_and_blind_human_audit(self):
        with tempfile.TemporaryDirectory() as td:
            ds = Path(td) / "smoke"
            generate_dataset(ds, master_seed=77, num_families=4)
            eval_path = ds / "evaluation.jsonl"
            adapter = MockVisionAdapter(mode="always_yes")

            # Trial 0 writes 16 records
            r0 = run_evaluation(ds, adapter, eval_path, budget_requests=16, trial_id="trial-0")
            self.assertEqual(len(r0), 16)
            # Re-running same trial-0 hits cache (0 new requests)
            r0_again = run_evaluation(ds, adapter, eval_path, budget_requests=16, trial_id="trial-0")
            self.assertEqual(len(r0_again), 16)
            # Fresh trial-1 bypasses trial-0 cache!
            r1 = run_evaluation(ds, adapter, eval_path, budget_requests=4, trial_id="trial-1")
            self.assertEqual(len(r1), 20)

            # Blind human audit export has ZERO reference_answer fields
            audit_path = Path(td) / "blind.jsonl"
            cnt = export_blind_human_audit(ds, audit_path, max_items=10)
            self.assertEqual(cnt, 10)
            for line in audit_path.read_text(encoding="utf-8").splitlines():
                obj = json.loads(line)
                self.assertNotIn("reference_answer", obj)
                self.assertNotIn("signed_margin_mm", obj)

            # CounterForge & FaultTrace verification
            privs = [PrivateTaskRecord(**json.loads(l)) for l in (ds / "private" / "tasks.jsonl").read_text().splitlines() if l.strip()]
            pubs = {r["task_id"]: PublicTaskRecord(**r) for r in (json.loads(l) for l in (ds / "public" / "tasks.jsonl").read_text().splitlines() if l.strip())}
            failed_bb = next(p for p in privs if p.world and p.world.template == "battery_bay" and p.cell_label == "A2")
            pub = pubs[failed_bb.task_id]
            q = QuestionContract(question_id="cf-q", mechanism=pub.mechanism, prompt_text=pub.question, answer_type=pub.answer_type, options=pub.options, required_evidence_ids=("target", "left_wall", "right_wall"))
            orig_c = world_complexity(failed_bb.world)
            red_w, cf_rec = reduce_counterexample(failed_bb.world, q, pub, failed_bb.reference_answer, adapter, Path(td) / "cf", max_requests=12, repeats=2)
            self.assertLess(world_complexity(red_w), orig_c)
            self.assertTrue(cf_rec.repeatable_failure_confirmed)
            ft = run_faulttrace_probes(failed_bb.world, pub, ds / "public" / pub.image_relpath, failed_bb.reference_answer, adapter, max_requests=4)
            self.assertEqual(ft.requests_consumed, 4)

    def test_fastapi_v3_endpoints_and_cli(self):
        client = TestClient(app)
        self.assertEqual(client.get("/health").status_code, 200)
        self.assertEqual(client.post("/v1/boundary-atlas", json={"seed": 42, "include_nonmonotonic": True}).status_code, 200)
        iq = client.post("/v1/intervention-iq", json={"seed": 42, "allow_tie": False})
        self.assertEqual(iq.status_code, 200)
        self.assertEqual(iq.json()["certificate"]["optimality_status"], "PROVEN_OPTIMAL")

        sc = client.post("/v1/scenes", json={"template": "battery_bay", "seed": 42, "target_margin_mm": 6.0})
        self.assertEqual(sc.status_code, 200)
        sid = sc.json()["scene_id"]
        self.assertEqual(client.get(f"/v1/tasks/{sid}/witness").status_code, 200)

        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(cli_main(["doctor"]), 0)
            self.assertEqual(cli_main(["boundary-atlas", "--seed", "42", "--out", str(Path(td) / "ba")]), 0)
            self.assertEqual(cli_main(["intervention-iq", "--seed", "42", "--out", str(Path(td) / "iq")]), 0)
            self.assertEqual(cli_main(["viewquest", "--seed", "701", "--out", str(Path(td) / "vq")]), 0)


if __name__ == "__main__":
    unittest.main()
