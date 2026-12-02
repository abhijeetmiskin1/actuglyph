"""ToleranceTwin (v1.0): Certified exact-interval manufacturing tolerance reasoning.

Restricted initial model: centered axis-aligned fixed-orientation rectangular extraction with
independent bounded intervals:
    opening_width in [opening_min_mm, opening_max_mm]
    target_width  in [target_min_mm, target_max_mm]
    required_side_clearance = c

Exact rational extrema (under independent endpoint assumption):
    min_side_margin = (opening_min - target_max)/2 - c
    max_side_margin = (opening_max - target_min)/2 - c

Both extreme physical realizations are independently verified by primary solver AND independent verifier.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from actuglyph.domain import (
    AnswerOption,
    AnswerType,
    Pose,
    QuestionContract,
    ReasoningMechanism,
    RectShape,
    SolverDecision,
    World,
    sha256_canonical,
    to_jsonable,
)
from actuglyph.geometry import solve_action
from actuglyph.render import render_public_png
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import generate_battery_bay


class ToleranceClassification(str, Enum):
    ALWAYS_FEASIBLE = "ALWAYS_FEASIBLE"
    ALWAYS_BLOCKED = "ALWAYS_BLOCKED"
    TOLERANCE_DEPENDENT = "TOLERANCE_DEPENDENT"
    UNKNOWN = "UNKNOWN"


def _frac(x: float) -> Fraction:
    return Fraction(str(round(x, 6)))


def _realize_battery_world(base_world: World, opening_w_mm: float, target_w_mm: float, tag: str) -> World:
    cmap = base_world.component_map()
    target = cmap["target"]
    lw = cmap["left_wall"]
    rw = cmap["right_wall"]
    assert isinstance(target.shape, RectShape) and isinstance(lw.shape, RectShape) and isinstance(rw.shape, RectShape)
    cx = target.pose.x
    new_lx = round(cx - opening_w_mm / 2.0 - lw.shape.width_mm / 2.0, 4)
    new_rx = round(cx + opening_w_mm / 2.0 + rw.shape.width_mm / 2.0, 4)
    new_comps = []
    for c in base_world.components:
        if c.id == "target":
            new_comps.append(c.with_updates(shape=RectShape(width_mm=target_w_mm, height_mm=target.shape.height_mm)))
        elif c.id == "left_wall":
            new_comps.append(c.with_updates(pose=Pose(x=new_lx, y=c.pose.y, angle_deg=c.pose.angle_deg)))
        elif c.id == "right_wall":
            new_comps.append(c.with_updates(pose=Pose(x=new_rx, y=c.pose.y, angle_deg=c.pose.angle_deg)))
        else:
            new_comps.append(c)
    return base_world.with_updates(world_id=f"{base_world.world_id}-{tag}", components=tuple(new_comps))


def certify_tolerance_extraction(
    base_world: World,
    opening_interval_mm: Tuple[float, float],
    target_interval_mm: Tuple[float, float],
) -> Dict[str, Any]:
    """Certify ALWAYS_FEASIBLE, ALWAYS_BLOCKED, TOLERANCE_DEPENDENT, or UNKNOWN using exact Fraction interval math
    plus independent verification of both extreme realizations.
    """
    o_min, o_max = opening_interval_mm
    t_min, t_max = target_interval_mm
    if o_min > o_max or t_min > t_max or o_min <= 0 or t_min <= 0:
        raise ValueError("Invalid parameter interval bounds")

    clr = base_world.constraints.clearance_mm
    tol = base_world.constraints.tolerance_mm

    # Exact rational interval extrema
    min_margin_f = (_frac(o_min) - _frac(t_max)) / Fraction(2) - _frac(clr)
    max_margin_f = (_frac(o_max) - _frac(t_min)) / Fraction(2) - _frac(clr)
    min_margin = float(min_margin_f)
    max_margin = float(max_margin_f)

    # Realize worst-case (o_min, t_max) and best-case (o_max, t_min) worlds and independently verify BOTH
    w_worst = _realize_battery_world(base_world, o_min, t_max, "tol-worst")
    w_best = _realize_battery_world(base_world, o_max, t_min, "tol-best")

    pw, iw = solve_action(w_worst, "extract_up"), verify_action(w_worst, "extract_up")
    pb, ib = solve_action(w_best, "extract_up"), verify_action(w_best, "extract_up")
    ok_w, msg_w, _ = check_agreement(pw, iw, w_worst, "extract_up")
    ok_b, msg_b, _ = check_agreement(pb, ib, w_best, "extract_up")

    if not ok_w or not ok_b:
        classification = ToleranceClassification.UNKNOWN
    elif pw.decision == SolverDecision.FEASIBLE and pb.decision == SolverDecision.FEASIBLE and min_margin > tol:
        classification = ToleranceClassification.ALWAYS_FEASIBLE
    elif pw.decision == SolverDecision.BLOCKED and pb.decision == SolverDecision.BLOCKED and max_margin < -tol:
        classification = ToleranceClassification.ALWAYS_BLOCKED
    elif pw.decision == SolverDecision.BLOCKED and pb.decision == SolverDecision.FEASIBLE:
        classification = ToleranceClassification.TOLERANCE_DEPENDENT
    else:
        classification = ToleranceClassification.UNKNOWN

    cert = {
        "certificate_version": "1.0.0",
        "supported_geometry": "centered_axis_aligned_rect_translation",
        "parameter_intervals": {
            "opening_width_mm": [o_min, o_max],
            "target_width_mm": [t_min, t_max],
        },
        "parameter_dependencies": "independent_intervals",
        "numerical_policy": {"clearance_mm": clr, "tolerance_mm": tol},
        "minimum_margin_mm": round(min_margin, 6),
        "maximum_margin_mm": round(max_margin, 6),
        "minimum_margin_exact": str(min_margin_f),
        "maximum_margin_exact": str(max_margin_f),
        "certified_classification": classification.value,
        "extreme_case_witnesses": {
            "worst_case": {
                "world_hash": w_worst.canonical_hash(),
                "agreed": ok_w,
                "decision": pw.decision.value,
                "verifier_decision": iw.decision.value,
                "note": msg_w,
            },
            "best_case": {
                "world_hash": w_best.canonical_hash(),
                "agreed": ok_b,
                "decision": pb.decision.value,
                "verifier_decision": ib.decision.value,
                "note": msg_b,
            },
        },
    }
    cert["certificate_hash"] = sha256_canonical(cert)
    return cert


def build_tolerance_twin_suite(seed: int = 42, out_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Generate a 3-case ToleranceTwin suite (ALWAYS_FEASIBLE, ALWAYS_BLOCKED, TOLERANCE_DEPENDENT)."""
    base_w, _ = generate_battery_bay(seed=seed, target_margin_mm=+6.0, palette_index=0, structural_variant=0)
    target = base_w.component_map()["target"]
    assert isinstance(target.shape, RectShape)
    tw = target.shape.width_mm

    specs = [
        ("always_feasible", (tw + 14.0, tw + 18.0), (tw - 1.0, tw + 1.0)),
        ("always_blocked", (tw - 6.0, tw - 2.0), (tw - 1.0, tw + 1.0)),
        ("tolerance_dependent", (tw + 1.0, tw + 11.0), (tw - 2.0, tw + 2.0)),
    ]
    cases = []
    for name, o_iv, t_iv in specs:
        cert = certify_tolerance_extraction(base_w, o_iv, t_iv)
        q = QuestionContract(
            question_id=f"ag-q-tol-{seed}-{name}",
            mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY,
            prompt_text=(
                f"With manufacturing tolerances opening_width in [{o_iv[0]:g}, {o_iv[1]:g}] mm and "
                f"Battery width in [{t_iv[0]:g}, {t_iv[1]:g}] mm (required side clearance >= 2 mm), "
                "is straight upward extraction ALWAYS_FEASIBLE, ALWAYS_BLOCKED, or TOLERANCE_DEPENDENT?"
            ),
            answer_type=AnswerType.CHOICE,
            options=(
                AnswerOption(id="A", text="ALWAYS_FEASIBLE"),
                AnswerOption(id="B", text="ALWAYS_BLOCKED"),
                AnswerOption(id="C", text="TOLERANCE_DEPENDENT"),
            ),
            required_evidence_ids=("target", "left_wall", "right_wall"),
        )
        img_sha = ""
        if out_dir is not None:
            out_dir = Path(out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            mid_w = _realize_battery_world(base_w, 0.5 * (o_iv[0] + o_iv[1]), 0.5 * (t_iv[0] + t_iv[1]), f"tol-{name}")
            img_sha = render_public_png(mid_w, q, out_dir / f"tol_{name}_s{seed}.png")
        cases.append({"case_name": name, "question": q.prompt_text, "certificate": cert, "image_sha256": img_sha})

    payload = {"seed": seed, "suite": "tolerance_twin", "cases": cases}
    if out_dir is not None:
        (Path(out_dir) / "tolerance_twin_suite.json").write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return payload
