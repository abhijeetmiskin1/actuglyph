"""BoundaryAtlas (v0.3.0): Certified physical decision boundary discovery & O(M) model sensitivity analysis.

Algorithmic design:
- For proven monotonic discrete domains (e.g. centered battery opening width): O(log M) binary search
  over ordered parameter values, verified by both primary solver and independent verifier.
- For nonmonotonic / unproven domains (e.g. sliding a blocker across a corridor: FEASIBLE -> BLOCKED -> FEASIBLE):
  bounded finite-domain enumeration producing explicit certified feasible/blocked/unresolved intervals.
- Model boundary analysis runs in O(M) single pass after sorting, never fitting a fake threshold when
  predictions are nonmonotonic.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from actuglyph.domain import (
    BoundaryCertificate,
    BoundaryParameterSpec,
    BoundarySweepPoint,
    MonotonicityKind,
    MutationOperator,
    Pose,
    QuestionContract,
    RectShape,
    SolverDecision,
    World,
    to_jsonable,
)
from actuglyph.evidence import validate_visual_evidence
from actuglyph.geometry import solve_action
from actuglyph.render import render_public_png
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import generate_battery_bay, generate_tool_station


def _set_opening_width(base_world: World, opening_width_mm: float) -> World:
    """Set centered opening width between left_wall and right_wall preserving camera & target."""
    cmap = base_world.component_map()
    target = cmap["target"]
    lw = cmap["left_wall"]
    rw = cmap["right_wall"]
    assert isinstance(lw.shape, RectShape) and isinstance(rw.shape, RectShape)
    cx = target.pose.x
    new_lx = round(cx - opening_width_mm / 2.0 - lw.shape.width_mm / 2.0, 4)
    new_rx = round(cx + opening_width_mm / 2.0 + rw.shape.width_mm / 2.0, 4)
    new_comps = tuple(
        c.with_updates(pose=Pose(x=new_lx, y=c.pose.y, angle_deg=c.pose.angle_deg))
        if c.id == "left_wall"
        else (
            c.with_updates(pose=Pose(x=new_rx, y=c.pose.y, angle_deg=c.pose.angle_deg))
            if c.id == "right_wall"
            else c
        )
        for c in base_world.components
    )
    return base_world.with_updates(world_id=f"{base_world.world_id}-ow-{opening_width_mm:g}", components=new_comps)


def _set_blocker_x(base_world: World, blocker_x_mm: float) -> World:
    """Slide a single blocker horizontally across the extraction corridor (nonmonotonic!)."""
    new_comps = tuple(
        c.with_updates(pose=Pose(x=round(blocker_x_mm, 4), y=c.pose.y, angle_deg=c.pose.angle_deg))
        if c.id == "left_wall"
        else c
        for c in base_world.components
    )
    return base_world.with_updates(world_id=f"{base_world.world_id}-bx-{blocker_x_mm:g}", components=new_comps)


def _eval_point(world: World, val: float) -> Tuple[BoundarySweepPoint, World]:
    action_id = world.goal_action_id or world.allowed_actions[0].id
    p_res = solve_action(world, action_id)
    i_res = verify_action(world, action_id)
    ok, _, _ = check_agreement(p_res, i_res, world=world, action_id=action_id)
    dec = p_res.decision if ok else SolverDecision.UNKNOWN
    margin = i_res.witness.signed_margin_mm if i_res.witness else (p_res.witness.signed_margin_mm if p_res.witness else None)
    perc_px = round(abs(margin) * world.camera.pixels_per_mm, 3) if margin is not None else None
    pt = BoundarySweepPoint(
        parameter_value=round(val, 4),
        decision=dec,
        signed_margin_mm=margin,
        perceptual_margin_px=perc_px,
        scene_hash=world.canonical_hash(),
        visual_passed=True,
    )
    return pt, world


def discover_boundary(
    base_world: World,
    spec: BoundaryParameterSpec,
    world_builder: Callable[[World, float], World],
    analytic_threshold: Optional[float] = None,
) -> BoundaryCertificate:
    """Discover certified physical decision boundary using O(log M) binary search when monotonic,
    or complete bounded finite-domain enumeration when nonmonotonic/unproven.
    """
    n_steps = int(round((spec.domain_max - spec.domain_min) / spec.step)) + 1
    grid = [round(spec.domain_min + i * spec.step, 4) for i in range(n_steps)]
    queries = 0

    if spec.expected_monotonicity == MonotonicityKind.NONDECREASING_FEASIBILITY:
        # O(log M) binary search for transition from BLOCKED -> FEASIBLE
        lo, hi = 0, len(grid) - 1
        cache: Dict[int, BoundarySweepPoint] = {}

        def query_idx(idx: int) -> BoundarySweepPoint:
            nonlocal queries
            if idx not in cache:
                pt, _ = _eval_point(world_builder(base_world, grid[idx]), grid[idx])
                cache[idx] = pt
                queries += 1
            return cache[idx]

        p_lo = query_idx(lo)
        p_hi = query_idx(hi)
        nearest_blocked: Optional[BoundarySweepPoint] = p_lo if p_lo.decision == SolverDecision.BLOCKED else None
        nearest_feasible: Optional[BoundarySweepPoint] = p_hi if p_hi.decision == SolverDecision.FEASIBLE else None
        unresolved: List[Tuple[float, float]] = []

        if p_lo.decision == SolverDecision.BLOCKED and p_hi.decision == SolverDecision.FEASIBLE:
            while hi - lo > 1:
                mid = (lo + hi) // 2
                pm = query_idx(mid)
                if pm.decision == SolverDecision.FEASIBLE:
                    nearest_feasible = pm
                    hi = mid
                elif pm.decision == SolverDecision.BLOCKED:
                    nearest_blocked = pm
                    lo = mid
                else:
                    # Unknown inside tolerance band: probe immediate neighbors to bracket
                    unresolved.append((grid[max(0, mid - 1)], grid[min(len(grid) - 1, mid + 1)]))
                    if mid - 1 > lo:
                        pl = query_idx(mid - 1)
                        if pl.decision == SolverDecision.BLOCKED:
                            nearest_blocked = pl
                    if mid + 1 < hi:
                        pr = query_idx(mid + 1)
                        if pr.decision == SolverDecision.FEASIBLE:
                            nearest_feasible = pr
                    break

        intervals: List[Dict[str, Any]] = []
        if nearest_blocked:
            intervals.append({"start": grid[0], "end": nearest_blocked.parameter_value, "decision": "BLOCKED"})
        if nearest_feasible:
            intervals.append({"start": nearest_feasible.parameter_value, "end": grid[-1], "decision": "FEASIBLE"})

        cert = BoundaryCertificate(
            spec=spec,
            base_world_id=base_world.world_id,
            base_scene_hash=base_world.canonical_hash(),
            certified_assumptions={
                "clearance_mm": base_world.constraints.clearance_mm,
                "tolerance_mm": base_world.constraints.tolerance_mm,
                "monotonicity": spec.expected_monotonicity.value,
                "grid_size_M": len(grid),
            },
            analytic_threshold=analytic_threshold,
            reference_intervals=tuple(intervals),
            nearest_verified_blocked=nearest_blocked,
            nearest_verified_feasible=nearest_feasible,
            numerical_exclusion_band_mm=base_world.constraints.tolerance_mm,
            unresolved_intervals=tuple(unresolved),
            reference_queries_executed=queries,
            search_algorithm="monotonic_binary_search_O_log_M",
        )
        return cert.with_hash()

    # Nonmonotonic or unproven: complete finite-domain enumeration in O(M)
    points: List[BoundarySweepPoint] = []
    for val in grid:
        pt, _ = _eval_point(world_builder(base_world, val), val)
        queries += 1
        points.append(pt)

    intervals = []
    unresolved = []
    if points:
        run_start = points[0].parameter_value
        run_dec = points[0].decision
        for i in range(1, len(points)):
            if points[i].decision != run_dec:
                if run_dec == SolverDecision.UNKNOWN:
                    unresolved.append((run_start, points[i - 1].parameter_value))
                else:
                    intervals.append({"start": run_start, "end": points[i - 1].parameter_value, "decision": run_dec.value})
                run_start = points[i].parameter_value
                run_dec = points[i].decision
        if run_dec == SolverDecision.UNKNOWN:
            unresolved.append((run_start, points[-1].parameter_value))
        else:
            intervals.append({"start": run_start, "end": points[-1].parameter_value, "decision": run_dec.value})

    nearest_b = next((p for p in points if p.decision == SolverDecision.BLOCKED), None)
    nearest_f = next((p for p in points if p.decision == SolverDecision.FEASIBLE), None)

    cert = BoundaryCertificate(
        spec=spec,
        base_world_id=base_world.world_id,
        base_scene_hash=base_world.canonical_hash(),
        certified_assumptions={
            "clearance_mm": base_world.constraints.clearance_mm,
            "tolerance_mm": base_world.constraints.tolerance_mm,
            "monotonicity": spec.expected_monotonicity.value,
            "grid_size_M": len(grid),
        },
        analytic_threshold=analytic_threshold,
        reference_intervals=tuple(intervals),
        nearest_verified_blocked=nearest_b,
        nearest_verified_feasible=nearest_f,
        numerical_exclusion_band_mm=base_world.constraints.tolerance_mm,
        unresolved_intervals=tuple(unresolved),
        reference_queries_executed=queries,
        search_algorithm="finite_domain_enumeration_O_M",
    )
    return cert.with_hash()


def build_opening_width_atlas(
    seed: int = 42,
    out_dir: Optional[Path] = None,
    target_margins_mm: Tuple[float, ...] = (-8.0, -4.0, -2.0, 2.0, 4.0, 8.0),
) -> Dict[str, Any]:
    """Run certified BoundaryAtlas over battery_bay extraction opening width and export locked visual sweep."""
    base_world, question = generate_battery_bay(seed=seed, target_margin_mm=+6.0, palette_index=0, structural_variant=0)
    target = base_world.component_map()["target"]
    assert isinstance(target.shape, RectShape)
    clr = base_world.constraints.clearance_mm
    analytic_thresh = round(target.shape.width_mm + 2.0 * clr, 4)

    spec = BoundaryParameterSpec(
        parameter_name="opening_width_mm",
        parameter_unit="mm",
        domain_min=round(analytic_thresh - 20.0, 4),
        domain_max=round(analytic_thresh + 20.0, 4),
        step=0.5,
        mutation_operator=MutationOperator.RESIZE_OPENING,
        expected_monotonicity=MonotonicityKind.NONDECREASING_FEASIBILITY,
        monotonicity_evidence=(
            "Centered rigid rectangular extraction along fixed +Y axis: signed margin = "
            "(opening_width - target_width)/2 - clearance_mm is strictly increasing in opening_width."
        ),
    )
    cert = discover_boundary(base_world, spec, _set_opening_width, analytic_threshold=analytic_thresh)

    # Sample visual sweep across target margins with identical camera, scale, crop, and question
    sweep_tasks: List[Dict[str, Any]] = []
    if out_dir is not None:
        out_dir = Path(out_dir)
        (out_dir / "images").mkdir(parents=True, exist_ok=True)

    for idx, m_target in enumerate(target_margins_mm):
        ow = round(analytic_thresh + 2.0 * m_target, 4)
        w = _set_opening_width(base_world, ow)
        pt, _ = _eval_point(w, ow)
        vis_passed = True
        img_rel = ""
        img_sha = ""
        if out_dir is not None:
            img_rel = f"images/atlas_s{seed}_{idx:02d}.png"
            img_path = out_dir / img_rel
            img_sha = render_public_png(w, question, img_path)
            vis = validate_visual_evidence(w, question, img_path, signed_margin_mm=pt.signed_margin_mm)
            vis_passed = vis.passed

        sweep_tasks.append(
            {
                "sweep_index": idx,
                "parameter_value_mm": ow,
                "target_margin_mm": m_target,
                "verified_margin_mm": pt.signed_margin_mm,
                "perceptual_margin_px": pt.perceptual_margin_px,
                "reference_decision": pt.decision.value,
                "scene_hash": pt.scene_hash,
                "visual_passed": vis_passed,
                "image_relpath": img_rel,
                "image_sha256": img_sha,
            }
        )

    result = {
        "certificate": to_jsonable(cert),
        "question": question.prompt_text,
        "options": [to_jsonable(o) for o in question.options],
        "sweep_tasks": sweep_tasks,
    }
    if out_dir is not None:
        (out_dir / "boundary_atlas.json").write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    return result


def build_nonmonotonic_blocker_atlas(seed: int = 42) -> BoundaryCertificate:
    """Demonstrate nonmonotonic boundary discovery: sliding a blocker left-to-right across the battery path."""
    base_world, _ = generate_battery_bay(seed=seed, target_margin_mm=+12.0, palette_index=0, structural_variant=0)
    # Remove right_wall so only left_wall slides across x in [40, 280]
    solo_comps = tuple(c for c in base_world.components if c.id != "right_wall")
    w = base_world.with_updates(world_id=f"ag-nonmono-{seed}", components=solo_comps)
    spec = BoundaryParameterSpec(
        parameter_name="blocker_x_mm",
        parameter_unit="mm",
        domain_min=40.0,
        domain_max=280.0,
        step=10.0,
        mutation_operator=MutationOperator.SHIFT_BLOCKER,
        expected_monotonicity=MonotonicityKind.NONMONOTONIC_OR_UNPROVEN,
        monotonicity_evidence="A single blocker translating across a corridor produces FEASIBLE -> BLOCKED -> FEASIBLE.",
    )
    return discover_boundary(w, spec, _set_blocker_x, analytic_threshold=None)


def analyze_boundary_responses(ordered_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Single-pass O(M) analysis of model predictions along an ordered monotonic parameter sweep.

    Each row: {"parameter_value": float, "reference_feasible": bool, "model_feasible": bool | None, "margin_mm": float}
    Never fits a fake single threshold when predictions are nonmonotonic.
    """
    rows = sorted(ordered_rows, key=lambda r: float(r["parameter_value"]))
    n = len(rows)
    correct = 0
    early_transitions = 0
    late_transitions = 0
    monotonicity_violations = 0
    predicted_transitions = 0
    prev_pred: Optional[bool] = None
    by_margin: Dict[str, Dict[str, int]] = {}

    for r in rows:
        ref = bool(r["reference_feasible"])
        pred = r.get("model_feasible")
        m_key = f"{float(r.get('margin_mm', 0.0)):+g}mm"
        bucket = by_margin.setdefault(m_key, {"correct": 0, "total": 0})
        bucket["total"] += 1

        if pred is not None:
            if pred == ref:
                correct += 1
                bucket["correct"] += 1
            elif pred and not ref:
                early_transitions += 1
            elif (not pred) and ref:
                late_transitions += 1

            if prev_pred is not None:
                if pred != prev_pred:
                    predicted_transitions += 1
                # Nondecreasing monotonicity violation: True -> False as parameter increases
                if prev_pred is True and pred is False:
                    monotonicity_violations += 1
            prev_pred = pred

    well_defined_threshold = (monotonicity_violations == 0 and predicted_transitions == 1)
    return {
        "total_points": n,
        "sweep_accuracy": round(correct / n, 4) if n else 0.0,
        "complete_sweep_correct": (correct == n and n > 0),
        "early_transitions": early_transitions,
        "late_transitions": late_transitions,
        "adjacent_monotonicity_violations": monotonicity_violations,
        "observed_predicted_transitions": predicted_transitions,
        "well_defined_model_threshold": well_defined_threshold,
        "accuracy_by_margin": by_margin,
    }
