"""Independent verifier AST isolation, DisagreementArtifact, and certificate fault-injection tests."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from actuglyph.domain import ClearInterval, Pose, SolverDecision, ValidationResult
from actuglyph.geometry import solve_action
from actuglyph.verifier import build_certificate, check_agreement, verify_action, verify_certificate
from actuglyph.worlds import generate_battery_bay


class TestVerifierAndCertificateAudit(unittest.TestCase):
    def test_verifier_never_imports_geometry_or_shapely(self):
        verifier_dir = Path(__file__).resolve().parents[2] / "src" / "actuglyph" / "verifier"
        for py_file in verifier_dir.glob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertFalse(alias.name.startswith(("shapely", "actuglyph.geometry")), f"{py_file} imports {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertFalse(node.module.startswith(("shapely", "actuglyph.geometry")), f"{py_file} imports from {node.module}")

    def test_disagreement_artifact_generated_on_mismatch(self):
        w, _ = generate_battery_bay(seed=11, target_margin_mm=+6.0)
        p = ValidationResult(checker_name="primary", decision=SolverDecision.FEASIBLE, passed=True)
        i = ValidationResult(checker_name="independent", decision=SolverDecision.BLOCKED, passed=True)
        ok, msg, art = check_agreement(p, i, world=w, action_id="extract_up")
        self.assertFalse(ok)
        self.assertIn("SOLVER_DISAGREEMENT", msg)
        self.assertIsNotNone(art)
        self.assertEqual(art.discrepancy_class, "terminal_verdict_disagreement")

    def test_certificate_fault_injection_all_corruptions_rejected(self):
        world, question = generate_battery_bay(seed=101, target_margin_mm=+8.0)
        p, i = solve_action(world, "extract_up"), verify_action(world, "extract_up")
        yes_id = next(o.id for o in question.options if o.text == "Yes")
        no_id = next(o.id for o in question.options if o.text == "No")
        cert = build_certificate(world, question, yes_id, "extract_up", p, i)
        self.assertTrue(verify_certificate(world, question, cert).passed)

        # 1. Tampered answer without re-hashing
        self.assertFalse(verify_certificate(world, question, cert.with_updates(reference_answer=no_id)).passed)
        # 2. Wrong answer EVEN WITH recomputed hash (hash != truth!)
        self.assertFalse(verify_certificate(world, question, cert.with_updates(reference_answer=no_id).with_hash()).passed)
        # 3. Missing obstacle in checked_obstacles
        self.assertFalse(verify_certificate(world, question, cert.with_updates(checked_obstacles=()).with_hash()).passed)
        # 4. Incomplete clear interval partition
        gap = cert.with_updates(clear_interval_partition=(ClearInterval(start=0.0, end=0.5, min_distance_mm=10.0),)).with_hash()
        self.assertFalse(verify_certificate(world, question, gap).passed)
        # 5. Modified clearance policy
        bad_clr = cert.with_updates(applicable_tolerances={"clearance_mm": 0.0, "tolerance_mm": 0.05}).with_hash()
        self.assertFalse(verify_certificate(world, question, bad_clr).passed)
        # 6. Modified motion endpoint
        bad_end = cert.with_updates(motion_assumptions={**cert.motion_assumptions, "dy_mm": 5.0}).with_hash()
        self.assertFalse(verify_certificate(world, question, bad_end).passed)
        # 7. Stale scene hash after scene edit
        moved = world.with_updates(
            components=tuple(c.with_updates(pose=Pose(x=c.pose.x + 2.0, y=c.pose.y)) if c.id == "left_wall" else c for c in world.components)
        )
        self.assertFalse(verify_certificate(moved, question, cert).passed)

        # 8. Blocked certificate with invalid obstacle_id
        wb, qb = generate_battery_bay(seed=102, target_margin_mm=-6.0)
        pb, ib = solve_action(wb, "extract_up"), verify_action(wb, "extract_up")
        no_b = next(o.id for o in qb.options if o.text == "No")
        cert_b = build_certificate(wb, qb, no_b, "extract_up", pb, ib)
        self.assertTrue(verify_certificate(wb, qb, cert_b).passed)
        bad_obs = cert_b.with_updates(collision_witness=cert_b.collision_witness.with_updates(obstacle_id="ghost")).with_hash()
        self.assertFalse(verify_certificate(wb, qb, bad_obs).passed)


if __name__ == "__main__":
    unittest.main()
