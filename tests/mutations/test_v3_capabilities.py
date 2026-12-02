"""BoundaryAtlas, InterventionIQ, and ViewQuest v0.3.0 tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from actuglyph.domain import InterventionCandidate, MutationOperator, OptimalityStatus, SolverDecision
from actuglyph.mutations import (
    analyze_boundary_responses,
    build_intervention_iq_case,
    build_nonmonotonic_blocker_atlas,
    build_opening_width_atlas,
    solve_minimum_intervention,
)
from actuglyph.worlds import build_viewquest_case, generate_battery_bay


class TestV3Capabilities(unittest.TestCase):
    def test_boundary_atlas_monotonic_binary_search_and_o_m_analysis(self):
        with tempfile.TemporaryDirectory() as td:
            atlas = build_opening_width_atlas(seed=42, out_dir=Path(td))
            cert = atlas["certificate"]
            # Grid M=81 -> O(log M) binary search should execute far fewer than 81 queries (<= 12)
            self.assertEqual(cert["search_algorithm"], "monotonic_binary_search_O_log_M")
            self.assertLessEqual(cert["reference_queries_executed"], 12)
            self.assertIsNotNone(cert["nearest_verified_blocked"])
            self.assertIsNotNone(cert["nearest_verified_feasible"])
            self.assertEqual(len(atlas["sweep_tasks"]), 6)
            self.assertTrue(all(t["visual_passed"] for t in atlas["sweep_tasks"]))

        # Test O(M) response analysis: monotonic vs nonmonotonic predictions
        good_rows = [
            {"parameter_value": 80, "reference_feasible": False, "model_feasible": False, "margin_mm": -8},
            {"parameter_value": 88, "reference_feasible": False, "model_feasible": False, "margin_mm": -4},
            {"parameter_value": 100, "reference_feasible": True, "model_feasible": True, "margin_mm": +2},
            {"parameter_value": 108, "reference_feasible": True, "model_feasible": True, "margin_mm": +6},
        ]
        rep_good = analyze_boundary_responses(good_rows)
        self.assertTrue(rep_good["complete_sweep_correct"])
        self.assertTrue(rep_good["well_defined_model_threshold"])
        self.assertEqual(rep_good["adjacent_monotonicity_violations"], 0)

        nonmono_rows = [
            {"parameter_value": 80, "reference_feasible": False, "model_feasible": True, "margin_mm": -8},
            {"parameter_value": 88, "reference_feasible": False, "model_feasible": False, "margin_mm": -4},
            {"parameter_value": 100, "reference_feasible": True, "model_feasible": True, "margin_mm": +2},
            {"parameter_value": 108, "reference_feasible": True, "model_feasible": False, "margin_mm": +6},
        ]
        rep_bad = analyze_boundary_responses(nonmono_rows)
        self.assertFalse(rep_bad["well_defined_model_threshold"])
        self.assertEqual(rep_bad["adjacent_monotonicity_violations"], 2)

    def test_boundary_atlas_nonmonotonic_blocker_enumeration(self):
        cert = build_nonmonotonic_blocker_atlas(seed=42)
        self.assertEqual(cert.search_algorithm, "finite_domain_enumeration_O_M")
        decisions = [iv["decision"] for iv in cert.reference_intervals]
        # Must capture FEASIBLE -> BLOCKED -> FEASIBLE
        self.assertEqual(decisions, ["FEASIBLE", "BLOCKED", "FEASIBLE"])

    def test_intervention_iq_optimal_ties_and_cheaper_unknown(self):
        # Unique optimal candidate C (cost 3)
        res = build_intervention_iq_case(seed=42, allow_tie=False)
        self.assertEqual(res["certificate"]["optimality_status"], OptimalityStatus.PROVEN_OPTIMAL.value)
        self.assertEqual(res["certificate"]["selected_candidate_id"], "C")
        self.assertEqual(res["certificate"]["selected_cost"], 3.0)

        # Equal-cost tie between C and D (both cost 3)
        res_tie = build_intervention_iq_case(seed=42, allow_tie=True)
        self.assertEqual(res_tie["certificate"]["optimality_status"], OptimalityStatus.PROVEN_TIED_OPTIMAL.value)
        self.assertEqual(set(res_tie["certificate"]["equal_cost_alternatives"]), {"C", "D"})

        # Cheaper candidate lands in UNKNOWN tolerance band -> BEST_KNOWN_UNPROVEN
        base_w, _ = generate_battery_bay(seed=42, target_margin_mm=-6.0, structural_variant=0)
        cands = (
            InterventionCandidate(
                candidate_id="U",
                label="Near-boundary 6.02mm shift (UNKNOWN)",
                operator=MutationOperator.RESIZE_OPENING,
                parameters={"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 6.02},
                cost=1.0,
            ),
            InterventionCandidate(
                candidate_id="F",
                label="Clear 10mm shift (FEASIBLE)",
                operator=MutationOperator.RESIZE_OPENING,
                parameters={"left_id": "left_wall", "right_id": "right_wall", "axis": "x", "delta_each_mm": 10.0},
                cost=2.0,
            ),
        )
        cert_u, _ = solve_minimum_intervention(base_w, cands)
        self.assertEqual(cert_u.optimality_status, OptimalityStatus.BEST_KNOWN_UNPROVEN)
        self.assertEqual(cert_u.selected_candidate_id, "F")

    def test_viewquest_pixel_identical_initial_and_resolving_view(self):
        with tempfile.TemporaryDirectory() as td:
            bundle = build_viewquest_case(Path(td), seed=701)
            self.assertTrue(bundle.initial_image_identical)
            self.assertFalse(bundle.views["exterior_top_repeat"]["resolves_ambiguity"])
            self.assertTrue(bundle.views["shroud_removed_cutaway"]["resolves_ambiguity"])
            self.assertEqual(bundle.optimal_resolving_view, "shroud_removed_cutaway")
            self.assertEqual(bundle.optimal_view_cost, 2.0)


if __name__ == "__main__":
    unittest.main()
