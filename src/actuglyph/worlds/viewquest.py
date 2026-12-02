"""ViewQuest (P2): Certified observational indistinguishability & minimum-cost active view selection."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

from actuglyph.domain import (
    ActionPrimitive,
    ActionType,
    Camera,
    Component,
    ComponentStyle,
    Constraints,
    Pose,
    ReasoningMechanism,
    RectShape,
    SolverDecision,
    World,
)
from actuglyph.geometry import solve_action
from actuglyph.render import render_public_png
from actuglyph.verifier import check_agreement, verify_action


@dataclass(frozen=True)
class ViewQuestBundle:
    world_feasible: World
    world_blocked: World
    initial_image_identical: bool
    initial_sha256: str
    views: Dict[str, Dict[str, object]]
    optimal_resolving_view: str
    optimal_view_cost: float


def build_viewquest_case(out_dir: Path, seed: int = 701) -> ViewQuestBundle:
    """Construct two compatible worlds (feasible vs blocked) with bit-identical initial PNGs.

    An opaque top shroud ('top_shroud', z=12..16 mm) completely covers the internal channel
    where an internal pin ('internal_pin', z=0..10 mm) is either absent (World A: FEASIBLE)
    or blocking the battery path (World B: BLOCKED).
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    base_comps = [
        Component(
            id="target",
            label="Battery",
            role="target",
            shape=RectShape(width_mm=60, height_mm=44),
            pose=Pose(x=150, y=54),
            movable=True,
            layer_z_min_mm=0.0,
            layer_z_max_mm=10.0,
            style=ComponentStyle(fill_hex="#3B82F6", stroke_hex="#0F172A"),
        ),
        Component(
            id="top_shroud",
            label="Opaque Shroud",
            role="cover",
            shape=RectShape(width_mm=130, height_mm=46),
            pose=Pose(x=150, y=136),
            layer_z_min_mm=12.0,
            layer_z_max_mm=16.0,
            style=ComponentStyle(fill_hex="#475569", stroke_hex="#0F172A"),
        ),
    ]
    internal_pin = Component(
        id="internal_pin",
        label="Pin",
        role="obstacle",
        shape=RectShape(width_mm=24, height_mm=16),
        pose=Pose(x=150, y=136),
        layer_z_min_mm=0.0,
        layer_z_max_mm=10.0,
        style=ComponentStyle(fill_hex="#D97706", stroke_hex="#0F172A"),
    )
    act = ActionPrimitive(id="extract_up", type=ActionType.TRANSLATE, label="Extract Up", component_id="target", dx_mm=0.0, dy_mm=130.0)
    cam = Camera(pixels_per_mm=3.0, width_px=960, height_px=720, origin_x_mm=0.0, origin_y_mm=0.0)

    w_a = World(
        world_id=f"vq-feas-{seed}",
        seed=seed,
        template="viewquest_shroud",
        mechanism=ReasoningMechanism.ACTIVE_OBSERVATION,
        components=tuple(base_comps),
        allowed_actions=(act,),
        constraints=Constraints(clearance_mm=2.0, tolerance_mm=0.05),
        camera=cam,
        goal_action_id="extract_up",
    )
    w_b = World(
        world_id=f"vq-block-{seed}",
        seed=seed,
        template="viewquest_shroud",
        mechanism=ReasoningMechanism.ACTIVE_OBSERVATION,
        components=tuple(base_comps + [internal_pin]),
        allowed_actions=(act,),
        constraints=Constraints(clearance_mm=2.0, tolerance_mm=0.05),
        camera=cam,
        goal_action_id="extract_up",
    )

    # Independently verify opposite physical verdicts
    pa, ia = solve_action(w_a, "extract_up"), verify_action(w_a, "extract_up")
    pb, ib = solve_action(w_b, "extract_up"), verify_action(w_b, "extract_up")
    ok_a, _, _ = check_agreement(pa, ia)
    ok_b, _, _ = check_agreement(pb, ib)
    assert ok_a and pa.decision == SolverDecision.FEASIBLE
    assert ok_b and pb.decision == SolverDecision.BLOCKED

    # Render initial top view: because top_shroud is z=12..16 > internal_pin z=0..10 and fully covers it,
    # both worlds MUST produce bit-identical decoded PNG bytes!
    h_a0 = render_public_png(w_a, None, out_dir / "initial_world_a.png")
    h_b0 = render_public_png(w_b, None, out_dir / "initial_world_b.png")
    identical_initial = (h_a0 == h_b0)

    # Candidate additional views with declared costs
    candidate_views: Tuple[Tuple[str, float, Tuple[str, ...]], ...] = (
        ("exterior_top_repeat", 1.0, ()),
        ("shroud_removed_cutaway", 2.0, ("top_shroud",)),
        ("full_xray_scan", 5.0, ("top_shroud",)),
    )
    view_results: Dict[str, Dict[str, object]] = {}
    resolving: list[Tuple[float, str]] = []
    for vname, vcost, hidden in candidate_views:
        ha = render_public_png(w_a, None, out_dir / f"{vname}_a.png", hidden_component_ids=hidden)
        hb = render_public_png(w_b, None, out_dir / f"{vname}_b.png", hidden_component_ids=hidden)
        distinguishes = (ha != hb)
        view_results[vname] = {"cost": vcost, "sha_a": ha, "sha_b": hb, "resolves_ambiguity": distinguishes}
        if distinguishes:
            resolving.append((vcost, vname))

    resolving.sort(key=lambda x: x[0])
    opt_cost, opt_view = resolving[0]
    return ViewQuestBundle(
        world_feasible=w_a,
        world_blocked=w_b,
        initial_image_identical=identical_initial,
        initial_sha256=h_a0,
        views=view_results,
        optimal_resolving_view=opt_view,
        optimal_view_cost=opt_cost,
    )
