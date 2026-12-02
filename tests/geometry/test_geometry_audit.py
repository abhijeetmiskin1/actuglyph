"""Adversarial geometry & mathematical correctness tests for CertiMotion primary solver."""

from __future__ import annotations

import math
import unittest

from actuglyph.domain import (
    ActionPrimitive,
    ActionType,
    CapsuleShape,
    CircleShape,
    Component,
    Constraints,
    ContactPolicy,
    ContactRule,
    Point2D,
    PolygonShape,
    Pose,
    ReasoningMechanism,
    RectShape,
    SolverDecision,
    World,
)
from actuglyph.geometry import solve_action
from actuglyph.verifier import check_agreement, verify_action


def _w(components, actions, constraints=None):
    return World(
        world_id="test-geom",
        seed=1,
        template="unit",
        mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY,
        components=tuple(components),
        allowed_actions=tuple(actions),
        constraints=constraints or Constraints(clearance_mm=2.0, tolerance_mm=0.05),
    )


class TestGeometryAudit(unittest.TestCase):
    def test_zero_negative_and_diagonal_translation(self):
        # Zero displacement: clear at start
        w0 = _w(
            [
                Component(id="t", label="T", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=100, y=100), movable=True),
                Component(id="o", label="O", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=130, y=100)),
            ],
            [ActionPrimitive(id="stay", type=ActionType.TRANSLATE, component_id="t", dx_mm=0, dy_mm=0)],
        )
        p0, i0 = solve_action(w0, "stay"), verify_action(w0, "stay")
        ok0, _, _ = check_agreement(p0, i0, w0, "stay")
        self.assertTrue(ok0)
        self.assertEqual(p0.decision, SolverDecision.FEASIBLE)

        # Negative displacement blocked by obstacle below
        wn = _w(
            [
                Component(id="t", label="T", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=100, y=100), movable=True),
                Component(id="o", label="O", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=100, y=60)),
            ],
            [ActionPrimitive(id="down", type=ActionType.TRANSLATE, component_id="t", dx_mm=0, dy_mm=-80)],
        )
        pn, in_ = solve_action(wn, "down"), verify_action(wn, "down")
        okn, _, _ = check_agreement(pn, in_, wn, "down")
        self.assertTrue(okn)
        self.assertEqual(pn.decision, SolverDecision.BLOCKED)

        # Diagonal displacement crossing obstacle between clear endpoints
        wd = _w(
            [
                Component(id="t", label="T", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=20, y=20), movable=True),
                Component(id="mid", label="M", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=80, y=80)),
            ],
            [ActionPrimitive(id="diag", type=ActionType.TRANSLATE, component_id="t", dx_mm=120, dy_mm=120)],
        )
        pd, id_ = solve_action(wd, "diag"), verify_action(wd, "diag")
        okd, _, _ = check_agreement(pd, id_, wd, "diag")
        self.assertTrue(okd)
        self.assertEqual(pd.decision, SolverDecision.BLOCKED)

    def test_initial_overlap_allowed_contact_and_near_threshold(self):
        # Initial overlap -> INVALID in both
        w_ov = _w(
            [
                Component(id="t", label="T", shape=RectShape(width_mm=40, height_mm=40), pose=Pose(x=100, y=100), movable=True),
                Component(id="o", label="O", shape=RectShape(width_mm=40, height_mm=40), pose=Pose(x=110, y=100)),
            ],
            [ActionPrimitive(id="up", type=ActionType.TRANSLATE, component_id="t", dx_mm=0, dy_mm=80)],
        )
        self.assertEqual(solve_action(w_ov, "up").decision, SolverDecision.INVALID)
        self.assertEqual(verify_action(w_ov, "up").decision, SolverDecision.INVALID)

        # Near-threshold within tolerance_mm -> UNKNOWN in both
        w_unk = _w(
            [
                Component(id="t", label="T", shape=RectShape(width_mm=40, height_mm=20), pose=Pose(x=100, y=50), movable=True),
                Component(id="o", label="O", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=132.02, y=100)),
            ],
            [ActionPrimitive(id="up", type=ActionType.TRANSLATE, component_id="t", dx_mm=0, dy_mm=100)],
            Constraints(clearance_mm=2.0, tolerance_mm=0.05),
        )
        self.assertEqual(solve_action(w_unk, "up").decision, SolverDecision.UNKNOWN)
        self.assertEqual(verify_action(w_unk, "up").decision, SolverDecision.UNKNOWN)

        # Allowed contact vs forbidden contact
        comps = [
            Component(id="t", label="T", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=100, y=50), movable=True),
            Component(id="guide", label="G", shape=RectShape(width_mm=20, height_mm=100), pose=Pose(x=120, y=80)),
        ]
        acts = [ActionPrimitive(id="up", type=ActionType.TRANSLATE, component_id="t", dx_mm=0, dy_mm=60)]
        w_strict = _w(comps, acts, Constraints(clearance_mm=2.0, contact_policy=ContactPolicy.STRICT))
        self.assertEqual(solve_action(w_strict, "up").decision, SolverDecision.BLOCKED)
        w_allow = _w(
            comps,
            acts,
            Constraints(
                clearance_mm=2.0,
                contact_policy=ContactPolicy.STRICT_EXCEPT_DECLARED,
                allowed_contacts=(ContactRule(component_a="t", component_b="guide", allowed_contact=True),),
            ),
        )
        self.assertEqual(solve_action(w_allow, "up").decision, SolverDecision.FEASIBLE)
        self.assertEqual(verify_action(w_allow, "up").decision, SolverDecision.FEASIBLE)

    def test_rotation_zero_sweep_full_revolution_wraparound_and_initial_overlap(self):
        # Zero sweep -> INVALID in both
        w_zero = _w(
            [Component(id="w", label="W", shape=CapsuleShape(length_mm=60, radius_mm=5), pose=Pose(x=100, y=100, angle_deg=0), movable=True)],
            [ActionPrimitive(id="rot", type=ActionType.ROTATE, component_id="w", pivot_x_mm=100, pivot_y_mm=100, start_angle_deg=0, sweep_angle_deg=0)],
        )
        self.assertEqual(solve_action(w_zero, "rot").decision, SolverDecision.INVALID)
        self.assertEqual(verify_action(w_zero, "rot").decision, SolverDecision.INVALID)

        # Full 360 revolution with obstacle at 180 deg -> BLOCKED in both
        w_360 = _w(
            [
                Component(id="w", label="W", shape=CapsuleShape(length_mm=60, radius_mm=5), pose=Pose(x=100, y=100, angle_deg=0), movable=True),
                Component(id="p", label="P", shape=CircleShape(radius_mm=10), pose=Pose(x=50, y=100)),
            ],
            [ActionPrimitive(id="rot", type=ActionType.ROTATE, component_id="w", pivot_x_mm=100, pivot_y_mm=100, start_angle_deg=0, sweep_angle_deg=360)],
        )
        p360, i360 = solve_action(w_360, "rot"), verify_action(w_360, "rot")
        ok, _, _ = check_agreement(p360, i360, w_360, "rot")
        self.assertTrue(ok)
        self.assertEqual(p360.decision, SolverDecision.BLOCKED)

        # Initial overlap at start_angle_deg=0 -> INVALID in both
        w_init = _w(
            [
                Component(id="w", label="W", shape=CapsuleShape(length_mm=60, radius_mm=5), pose=Pose(x=100, y=100, angle_deg=0), movable=True),
                Component(id="p", label="P", shape=CircleShape(radius_mm=10), pose=Pose(x=140, y=100)),
            ],
            [ActionPrimitive(id="rot", type=ActionType.ROTATE, component_id="w", pivot_x_mm=100, pivot_y_mm=100, start_angle_deg=0, sweep_angle_deg=60)],
        )
        self.assertEqual(solve_action(w_init, "rot").decision, SolverDecision.INVALID)
        self.assertEqual(verify_action(w_init, "rot").decision, SolverDecision.INVALID)

        # Wraparound 340 -> +60 deg with obstacle at 10 deg -> BLOCKED in both
        rad = math.radians(10.0)
        w_wrap = _w(
            [
                Component(id="w", label="W", shape=CapsuleShape(length_mm=60, radius_mm=5), pose=Pose(x=100, y=100, angle_deg=340), movable=True),
                Component(id="p", label="P", shape=CircleShape(radius_mm=8), pose=Pose(x=100 + 50 * math.cos(rad), y=100 + 50 * math.sin(rad))),
            ],
            [ActionPrimitive(id="rot", type=ActionType.ROTATE, component_id="w", pivot_x_mm=100, pivot_y_mm=100, start_angle_deg=340, sweep_angle_deg=60)],
        )
        pw, iw = solve_action(w_wrap, "rot"), verify_action(w_wrap, "rot")
        okw, _, _ = check_agreement(pw, iw, w_wrap, "rot")
        self.assertTrue(okw)
        self.assertEqual(pw.decision, SolverDecision.BLOCKED)

    def test_z_layer_disjoint_and_boundary_contact(self):
        # Disjoint layers [0,10] vs [10,20] -> boundary touching only, no z-overlap -> FEASIBLE
        w = _w(
            [
                Component(id="t", label="T", shape=RectShape(width_mm=40, height_mm=20), pose=Pose(x=100, y=20), movable=True, layer_z_min_mm=0, layer_z_max_mm=10),
                Component(id="u", label="U", shape=RectShape(width_mm=20, height_mm=20), pose=Pose(x=100, y=80), layer_z_min_mm=10, layer_z_max_mm=20),
            ],
            [ActionPrimitive(id="up", type=ActionType.TRANSLATE, component_id="t", dx_mm=0, dy_mm=120)],
        )
        self.assertEqual(solve_action(w, "up").decision, SolverDecision.FEASIBLE)
        self.assertEqual(verify_action(w, "up").decision, SolverDecision.FEASIBLE)

    def test_invalid_polygon_rejected(self):
        bowtie = PolygonShape(vertices_mm=(Point2D(x=0, y=0), Point2D(x=20, y=20), Point2D(x=20, y=0), Point2D(x=0, y=20)))
        w = _w(
            [Component(id="t", label="T", shape=bowtie, pose=Pose(x=100, y=50), movable=True)],
            [ActionPrimitive(id="up", type=ActionType.TRANSLATE, component_id="t", dx_mm=0, dy_mm=40)],
        )
        self.assertEqual(solve_action(w, "up").decision, SolverDecision.INVALID)
        self.assertEqual(verify_action(w, "up").decision, SolverDecision.INVALID)


if __name__ == "__main__":
    unittest.main()
