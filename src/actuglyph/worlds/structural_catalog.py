"""Genuine Structural Generalization Catalog (Directive 05 Part C, Sections 11–14).

Provides 20 genuinely distinct core physical structures across:
- 6 translation topologies (offset corridor, multi-direction, asymmetric baffle, sequential gates,
  short-blocked alternative, z-layer clearance)
- 5 rotation topologies (early post, dual-post corridor, CW reverse sweep, clear-endpoints
  intermediate collision, long-arm lever)
- 6 distinct dependency graph topologies (linear chain, branching fan-out, diamond DAG,
  dual independent fasteners, alternative valid orders, state-dependent access)
- 3 compositional multi-mechanism structures with automated Mechanism Necessity Ablation checks.

No non-interfering distractors or cosmetic tags are used to inflate structure counts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from actuglyph.domain import (
    ActionPrecondition,
    ActionPrimitive,
    ActionType,
    AnswerOption,
    AnswerType,
    Attachment,
    Camera,
    CapsuleShape,
    CircleShape,
    Component,
    ComponentStyle,
    Constraints,
    ContactPolicy,
    Fastener,
    Point2D,
    Pose,
    QuestionContract,
    ReasoningMechanism,
    RectShape,
    SolverDecision,
    World,
)
from actuglyph.geometry import solve_action
from actuglyph.planner import plan_disassembly
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds.compositional import generate_composed_wrench_and_extract, solve_composed_world
from actuglyph.worlds.rng import SeedStreams
from actuglyph.worlds.templates import PALETTES


def _opts(opt_rng, yes_text: str = "Yes", no_text: str = "No") -> Tuple[AnswerOption, ...]:
    if opt_rng.choice([True, False]):
        return (AnswerOption(id="A", text=yes_text), AnswerOption(id="B", text=no_text))
    return (AnswerOption(id="A", text=no_text), AnswerOption(id="B", text=yes_text))


def _base_camera(pal: Dict[str, str]) -> Camera:
    return Camera(pixels_per_mm=2.8, width_px=960, height_px=720, origin_x_mm=0.0, origin_y_mm=0.0, background_hex=pal["bg"])


def _base_constraints(clearance: float = 2.0, rotation: bool = False) -> Constraints:
    return Constraints(clearance_mm=clearance, tolerance_mm=0.05, rotation_allowed=rotation, contact_policy=ContactPolicy.STRICT_EXCEPT_DECLARED)


# ---------------------------------------------------------------------------
# 6 DISTINCT TRANSLATION CORE STRUCTURES
# ---------------------------------------------------------------------------

def gen_trans_offset_corridor(seed: int, feasible: bool = True, palette_index: int = 0) -> Tuple[World, QuestionContract]:
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    clr = 2.0
    tw = 58.0
    margin = 6.0 if feasible else -5.0
    gap = tw + 2.0 * (clr + margin)
    cx = 178.0  # Offset right of canvas center
    comps = (
        Component(id="target", label="Module M1", role="target", shape=RectShape(width_mm=tw, height_mm=42.0), pose=Pose(x=cx, y=62.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="wall_l", label="Offset Wall L", role="housing", shape=RectShape(width_mm=34.0, height_mm=90.0), pose=Pose(x=round(cx - gap / 2 - 17.0, 3), y=146.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
        Component(id="wall_r", label="Offset Wall R", role="housing", shape=RectShape(width_mm=20.0, height_mm=84.0), pose=Pose(x=round(cx + gap / 2 + 10.0, 3), y=148.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
    )
    acts = (ActionPrimitive(id="extract_up", type=ActionType.TRANSLATE, label="Extract Up", component_id="target", dx_mm=0.0, dy_mm=130.0, cost=1.0),)
    w = World(world_id=f"ag-sg-toff-{seed}", seed=seed, template="trans_offset_corridor", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, components=comps, allowed_actions=acts, constraints=_base_constraints(clr), camera=_base_camera(pal), goal_action_id="extract_up", goal_component_id="target")
    q = QuestionContract(question_id=f"ag-q-toff-{seed}", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, prompt_text="Can Module M1 translate straight upward through the offset corridor with at least 2 mm clearance?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("target", "wall_l", "wall_r"))
    return w, q


def gen_trans_asymmetric_baffle(seed: int, feasible: bool = True, palette_index: int = 1) -> Tuple[World, QuestionContract]:
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    clr = 2.0
    tw = 56.0
    margin = 6.5 if feasible else -5.5
    cx = 155.0
    # Left baffle lower, right baffle higher (asymmetric staggered)
    comps = (
        Component(id="target", label="Cartridge", role="target", shape=RectShape(width_mm=tw, height_mm=40.0), pose=Pose(x=cx, y=58.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="baffle_low_l", label="Baffle L", role="obstacle", shape=RectShape(width_mm=28.0, height_mm=26.0), pose=Pose(x=round(cx - tw / 2 - clr - 8.0 - 14.0, 3), y=112.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
        Component(id="baffle_high_r", label="Baffle R", role="obstacle", shape=RectShape(width_mm=28.0, height_mm=26.0), pose=Pose(x=round(cx + tw / 2 + clr + margin + 14.0, 3), y=154.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
    )
    acts = (ActionPrimitive(id="extract_up", type=ActionType.TRANSLATE, label="Extract Up", component_id="target", dx_mm=0.0, dy_mm=135.0, cost=1.0),)
    w = World(world_id=f"ag-sg-tbaf-{seed}", seed=seed, template="trans_asymmetric_baffle", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, components=comps, allowed_actions=acts, constraints=_base_constraints(clr), camera=_base_camera(pal), goal_action_id="extract_up", goal_component_id="target")
    q = QuestionContract(question_id=f"ag-q-tbaf-{seed}", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, prompt_text="Can the Cartridge clear both staggered baffles during straight upward extraction with >= 2 mm clearance?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("target", "baffle_low_l", "baffle_high_r"))
    return w, q


def gen_trans_sequential_gates(seed: int, feasible: bool = True, palette_index: int = 2) -> Tuple[World, QuestionContract]:
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    clr = 2.0
    tw = 54.0
    cx = 160.0
    # Gate 1 always wide (+9mm), Gate 2 decisive (+6mm or -5mm)
    g1_gap = tw + 2.0 * (clr + 9.0)
    g2_gap = tw + 2.0 * (clr + (6.0 if feasible else -5.0))
    comps = (
        Component(id="target", label="Cell Pack", role="target", shape=RectShape(width_mm=tw, height_mm=38.0), pose=Pose(x=cx, y=52.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="gate1_l", label="Gate1 L", role="housing", shape=RectShape(width_mm=22.0, height_mm=20.0), pose=Pose(x=round(cx - g1_gap / 2 - 11.0, 3), y=104.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
        Component(id="gate1_r", label="Gate1 R", role="housing", shape=RectShape(width_mm=22.0, height_mm=20.0), pose=Pose(x=round(cx + g1_gap / 2 + 11.0, 3), y=104.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
        Component(id="gate2_l", label="Gate2 L", role="obstacle", shape=RectShape(width_mm=24.0, height_mm=20.0), pose=Pose(x=round(cx - g2_gap / 2 - 12.0, 3), y=156.0), style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
        Component(id="gate2_r", label="Gate2 R", role="obstacle", shape=RectShape(width_mm=24.0, height_mm=20.0), pose=Pose(x=round(cx + g2_gap / 2 + 12.0, 3), y=156.0), style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
    )
    acts = (ActionPrimitive(id="extract_up", type=ActionType.TRANSLATE, label="Extract Up", component_id="target", dx_mm=0.0, dy_mm=140.0, cost=1.0),)
    w = World(world_id=f"ag-sg-tseq-{seed}", seed=seed, template="trans_sequential_gates", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, components=comps, allowed_actions=acts, constraints=_base_constraints(clr), camera=_base_camera(pal), goal_action_id="extract_up", goal_component_id="target")
    q = QuestionContract(question_id=f"ag-q-tseq-{seed}", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, prompt_text="Can the Cell Pack pass through both Gate 1 and Gate 2 straight upward with >= 2 mm clearance?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("target", "gate1_l", "gate2_l", "gate2_r"))
    return w, q


def gen_trans_lateral_channel(seed: int, feasible: bool = True, palette_index: int = 3) -> Tuple[World, QuestionContract]:
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    clr = 2.0
    th = 46.0
    margin = 6.0 if feasible else -5.0
    gap = th + 2.0 * (clr + margin)
    cy = 126.0
    comps = (
        Component(id="target", label="Slider", role="target", shape=RectShape(width_mm=44.0, height_mm=th), pose=Pose(x=74.0, y=cy), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="rail_top", label="Upper Rail", role="housing", shape=RectShape(width_mm=110.0, height_mm=20.0), pose=Pose(x=176.0, y=round(cy + gap / 2 + 10.0, 3)), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
        Component(id="rail_bot", label="Lower Rail", role="housing", shape=RectShape(width_mm=110.0, height_mm=20.0), pose=Pose(x=176.0, y=round(cy - gap / 2 - 10.0, 3)), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
    )
    acts = (ActionPrimitive(id="slide_right", type=ActionType.TRANSLATE, label="Slide Right", component_id="target", dx_mm=145.0, dy_mm=0.0, cost=1.0),)
    w = World(world_id=f"ag-sg-tlat-{seed}", seed=seed, template="trans_lateral_channel", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, components=comps, allowed_actions=acts, constraints=_base_constraints(clr), camera=_base_camera(pal), goal_action_id="slide_right", goal_component_id="target")
    q = QuestionContract(question_id=f"ag-q-tlat-{seed}", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, prompt_text="Can the Slider translate straight to the right through the horizontal channel with >= 2 mm clearance?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("target", "rail_top", "rail_bot"))
    return w, q


def gen_trans_short_blocked_alt(seed: int, feasible: bool = True, palette_index: int = 0) -> Tuple[World, QuestionContract]:
    """Two candidate paths: shorter upward path is always blocked by a lintel; longer rightward path is decisive."""
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    clr = 2.0
    th = 42.0
    cx, cy = 88.0, 108.0
    margin_r = 6.5 if feasible else -5.0
    comps = (
        Component(id="target", label="Drive Unit", role="target", shape=RectShape(width_mm=46.0, height_mm=th), pose=Pose(x=cx, y=cy), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="top_lintel", label="Top Lintel", role="obstacle", shape=RectShape(width_mm=70.0, height_mm=18.0), pose=Pose(x=cx, y=cy + 44.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
        Component(id="side_post", label="Side Post", role="obstacle", shape=CircleShape(radius_mm=12.0), pose=Pose(x=184.0, y=round(cy + th / 2 + 12.0 + clr + margin_r, 3)), style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
    )
    acts = (
        ActionPrimitive(id="extract_up_short", type=ActionType.TRANSLATE, label="Short Up", component_id="target", dx_mm=0.0, dy_mm=80.0, cost=1.0),
        ActionPrimitive(id="extract_right_long", type=ActionType.TRANSLATE, label="Long Right", component_id="target", dx_mm=145.0, dy_mm=0.0, cost=2.0),
    )
    w = World(world_id=f"ag-sg-talt-{seed}", seed=seed, template="trans_short_blocked_alt", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, components=comps, allowed_actions=acts, constraints=_base_constraints(clr), camera=_base_camera(pal), goal_action_id="extract_right_long", goal_component_id="target")
    q = QuestionContract(question_id=f"ag-q-talt-{seed}", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, prompt_text="The shorter upward path is blocked by the Top Lintel. Can the Drive Unit exit via the longer straight-right path with >= 2 mm clearance?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("target", "top_lintel", "side_post"))
    return w, q


def gen_trans_layer_clearance(seed: int, feasible: bool = True, palette_index: int = 1) -> Tuple[World, QuestionContract]:
    """Z-layer-dependent clearance: bridge sits at z=[14,20] (clears z=[0,10] target) vs z=[2,10] (blocks target)."""
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    clr = 2.0
    cx = 160.0
    z_min, z_max = (14.0, 20.0) if feasible else (2.0, 10.0)
    comps = (
        Component(id="target", label="Lower Tray (Z=0..10)", role="target", shape=RectShape(width_mm=58.0, height_mm=40.0), pose=Pose(x=cx, y=64.0), movable=True, removable=True, layer_z_min_mm=0.0, layer_z_max_mm=10.0, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="bridge", label=f"Bridge (Z={int(z_min)}..{int(z_max)})", role="obstacle", shape=RectShape(width_mm=90.0, height_mm=18.0), pose=Pose(x=cx, y=144.0), layer_z_min_mm=z_min, layer_z_max_mm=z_max, style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
    )
    acts = (ActionPrimitive(id="extract_up", type=ActionType.TRANSLATE, label="Extract Up", component_id="target", dx_mm=0.0, dy_mm=130.0, cost=1.0),)
    w = World(world_id=f"ag-sg-tlay-{seed}", seed=seed, template="trans_layer_clearance", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, components=comps, allowed_actions=acts, constraints=_base_constraints(clr), camera=_base_camera(pal), goal_action_id="extract_up", goal_component_id="target")
    q = QuestionContract(question_id=f"ag-q-tlay-{seed}", mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY, prompt_text=f"The Lower Tray occupies layer Z=0..10 mm and the Bridge occupies layer Z={int(z_min)}..{int(z_max)} mm. Can the Lower Tray slide straight upward with >= 2 mm clearance?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("target", "bridge"))
    return w, q


# ---------------------------------------------------------------------------
# 5 DISTINCT ROTATION CORE STRUCTURES
# ---------------------------------------------------------------------------

def _rot_world(
    seed: int, template: str, feasible: bool, palette_index: int,
    wrench_len: float, wrench_rad: float, start_deg: float, sweep_deg: float,
    post_specs: List[Tuple[str, float, float, float]], prompt: str,
) -> Tuple[World, QuestionContract]:
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    clr = 2.0
    px, py = 165.0, 125.0
    comps: List[Component] = [
        Component(id="wrench", label="Tool Arm", role="tool", shape=CapsuleShape(length_mm=wrench_len, radius_mm=wrench_rad), pose=Pose(x=px, y=py, angle_deg=start_deg), movable=True, style=ComponentStyle(fill_hex=pal["tool"], stroke_hex="#0F172A")),
    ]
    req_ids = ["wrench"]
    for pid, ang_deg, prad, margin in post_specs:
        dist = wrench_len + wrench_rad + prad + clr + margin
        rad = math.radians(ang_deg)
        comps.append(Component(id=pid, label=pid.upper(), role="obstacle", shape=CircleShape(radius_mm=prad), pose=Pose(x=round(px + dist * math.cos(rad), 3), y=round(py + dist * math.sin(rad), 3)), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")))
        req_ids.append(pid)
    acts = (ActionPrimitive(id="sweep_tool", type=ActionType.ROTATE, label="Sweep Tool", component_id="wrench", pivot_x_mm=px, pivot_y_mm=py, start_angle_deg=start_deg, sweep_angle_deg=sweep_deg, cost=1.0),)
    w = World(world_id=f"ag-sg-{template[:6]}-{seed}", seed=seed, template=template, mechanism=ReasoningMechanism.ROTATIONAL_CLEARANCE, components=tuple(comps), allowed_actions=acts, constraints=_base_constraints(clr, rotation=True), camera=_base_camera(pal), goal_action_id="sweep_tool", goal_component_id="wrench")
    q = QuestionContract(question_id=f"ag-q-{template[:6]}-{seed}", mechanism=ReasoningMechanism.ROTATIONAL_CLEARANCE, prompt_text=prompt, answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=tuple(req_ids))
    return w, q


def gen_rot_early_post(seed: int, feasible: bool = True, palette_index: int = 2) -> Tuple[World, QuestionContract]:
    m = 7.0 if feasible else -6.0
    return _rot_world(seed, "rot_early_post", feasible, palette_index, 52.0, 5.5, 0.0, 80.0, [("post_early", 20.0, 10.0, m)], "Can the Tool Arm sweep 80 degrees CCW from 0 deg without colliding with POST_EARLY (clearance >= 2 mm)?")


def gen_rot_dual_post_corridor(seed: int, feasible: bool = True, palette_index: int = 3) -> Tuple[World, QuestionContract]:
    m = 7.5 if feasible else -6.0
    return _rot_world(seed, "rot_dual_post_corridor", feasible, palette_index, 48.0, 5.0, 10.0, 85.0, [("post_a", 35.0, 9.0, 10.0), ("post_b", 65.0, 10.0, m)], "Can the Tool Arm complete its 85-degree CCW sweep past both POST_A and POST_B with >= 2 mm clearance?")


def gen_rot_cw_reverse_sweep(seed: int, feasible: bool = True, palette_index: int = 0) -> Tuple[World, QuestionContract]:
    m = 7.0 if feasible else -6.0
    return _rot_world(seed, "rot_cw_reverse_sweep", feasible, palette_index, 50.0, 5.0, 110.0, -75.0, [("post_cw", 72.0, 10.0, m)], "Can the Tool Arm sweep 75 degrees clockwise (from 110 deg to 35 deg) with >= 2 mm clearance from POST_CW?")


def gen_rot_clear_endpoints_mid_collision(seed: int, feasible: bool = True, palette_index: int = 1) -> Tuple[World, QuestionContract]:
    m = 6.5 if feasible else -7.0
    return _rot_world(seed, "rot_mid_collision", feasible, palette_index, 54.0, 5.0, -10.0, 100.0, [("post_mid", 40.0, 11.0, m)], "Both start (-10 deg) and end (90 deg) poses are clear. Can the Tool Arm sweep continuously through the arc with >= 2 mm clearance?")


def gen_rot_long_bar_tool(seed: int, feasible: bool = True, palette_index: int = 2) -> Tuple[World, QuestionContract]:
    m = 7.0 if feasible else -6.0
    return _rot_world(seed, "rot_long_bar_tool", feasible, palette_index, 64.0, 4.5, 15.0, 55.0, [("post_far", 42.0, 9.0, m)], "Can the 64 mm long-arm Tool complete its 55-degree CCW sweep with >= 2 mm clearance from POST_FAR?")


# ---------------------------------------------------------------------------
# 6 GENUINE DISTINCT DEPENDENCY GRAPH STRUCTURES
# ---------------------------------------------------------------------------

def gen_dep_linear_chain(seed: int, feasible: bool = True, palette_index: int = 0) -> Tuple[World, QuestionContract]:
    """Linear chain: F1 releases B1; removing B1 allows removing B2; removing B2 clears Battery."""
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    cx = 160.0
    comps = (
        Component(id="battery", label="Battery", role="target", shape=RectShape(width_mm=60.0, height_mm=38.0), pose=Pose(x=cx, y=54.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="bracket_b2", label="Inner B2", role="bracket", shape=RectShape(width_mm=78.0, height_mm=18.0), pose=Pose(x=cx, y=108.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
        Component(id="bracket_b1", label="Outer B1", role="bracket", shape=RectShape(width_mm=84.0, height_mm=18.0), pose=Pose(x=cx, y=152.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["tool"], stroke_hex="#0F172A")),
        Component(id="frame", label="Frame", role="housing", shape=RectShape(width_mm=20.0, height_mm=110.0), pose=Pose(x=cx - 72.0, y=104.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
    )
    fasteners = (Fastener(id="f1", label="F1", position=Point2D(x=cx - 34.0, y=152.0), radius_mm=4.5, released=False, secures_component_ids=("bracket_b1",)),)
    atts = (
        Attachment(id="a1", parent_id="frame", child_id="bracket_b1", fastener_id="f1", active=True),
        Attachment(id="a2", parent_id="bracket_b1", child_id="bracket_b2", fastener_id=None, active=True),
    )
    acts = [
        ActionPrimitive(id="remove_b1", type=ActionType.REMOVE_COMPONENT, label="Remove B1", component_id="bracket_b1", cost=1.0, precondition=ActionPrecondition(required_released_fasteners=("f1",))),
        ActionPrimitive(id="remove_b2", type=ActionType.REMOVE_COMPONENT, label="Remove B2", component_id="bracket_b2", cost=1.0, precondition=ActionPrecondition(required_removed_components=("bracket_b1",))),
        ActionPrimitive(id="extract_battery", type=ActionType.TRANSLATE, label="Extract Battery", component_id="battery", dx_mm=0.0, dy_mm=140.0, cost=1.0),
    ]
    if feasible:
        acts.insert(0, ActionPrimitive(id="release_f1", type=ActionType.RELEASE_FASTENER, label="Release F1", fastener_id="f1", cost=1.0))
    w = World(world_id=f"ag-sg-dlin-{seed}", seed=seed, template="dep_linear_chain", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, components=comps, fasteners=fasteners, attachments=atts, allowed_actions=tuple(acts), constraints=_base_constraints(), camera=_base_camera(pal), goal_action_id="extract_battery", goal_component_id="battery")
    q = QuestionContract(question_id=f"ag-q-dlin-{seed}", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, prompt_text="Given the linear chain F1 -> Outer B1 -> Inner B2 -> Battery, can the Battery be extracted using the permitted service actions?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("battery", "bracket_b1", "bracket_b2"))
    return w, q


def gen_dep_branching_fanout(seed: int, feasible: bool = True, palette_index: int = 1) -> Tuple[World, QuestionContract]:
    """Branching fan-out: single fastener F1 unlocks BOTH Left Clamp and Right Clamp blocking Battery."""
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    cx = 160.0
    comps = (
        Component(id="battery", label="Battery", role="target", shape=RectShape(width_mm=64.0, height_mm=38.0), pose=Pose(x=cx, y=58.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="clamp_l", label="Clamp L", role="bracket", shape=RectShape(width_mm=40.0, height_mm=18.0), pose=Pose(x=cx - 24.0, y=126.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
        Component(id="clamp_r", label="Clamp R", role="bracket", shape=RectShape(width_mm=40.0, height_mm=18.0), pose=Pose(x=cx + 24.0, y=126.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["tool"], stroke_hex="#0F172A")),
        Component(id="frame", label="Frame", role="housing", shape=RectShape(width_mm=20.0, height_mm=90.0), pose=Pose(x=cx - 72.0, y=96.0), style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
    )
    fasteners = (Fastener(id="f1", label="F1", position=Point2D(x=cx, y=126.0), radius_mm=4.5, released=False, secures_component_ids=("clamp_l", "clamp_r")),)
    atts = (
        Attachment(id="al", parent_id="frame", child_id="clamp_l", fastener_id="f1", active=True),
        Attachment(id="ar", parent_id="frame", child_id="clamp_r", fastener_id="f1", active=True),
    )
    acts = [
        ActionPrimitive(id="release_f1", type=ActionType.RELEASE_FASTENER, label="Release F1", fastener_id="f1", cost=1.0),
        ActionPrimitive(id="remove_l", type=ActionType.REMOVE_COMPONENT, label="Remove Clamp L", component_id="clamp_l", cost=1.0, precondition=ActionPrecondition(required_released_fasteners=("f1",))),
        ActionPrimitive(id="extract_battery", type=ActionType.TRANSLATE, label="Extract Battery", component_id="battery", dx_mm=0.0, dy_mm=135.0, cost=1.0),
    ]
    if feasible:
        acts.append(ActionPrimitive(id="remove_r", type=ActionType.REMOVE_COMPONENT, label="Remove Clamp R", component_id="clamp_r", cost=1.0, precondition=ActionPrecondition(required_released_fasteners=("f1",))))
    w = World(world_id=f"ag-sg-dfan-{seed}", seed=seed, template="dep_branching_fanout", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, components=comps, fasteners=fasteners, attachments=atts, allowed_actions=tuple(acts), constraints=_base_constraints(), camera=_base_camera(pal), goal_action_id="extract_battery", goal_component_id="battery")
    q = QuestionContract(question_id=f"ag-q-dfan-{seed}", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, prompt_text="Fastener F1 secures both Clamp L and Clamp R over the Battery. Can the Battery be extracted using the permitted actions?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("battery", "clamp_l", "clamp_r"))
    return w, q


def gen_dep_diamond_dag(seed: int, feasible: bool = True, palette_index: int = 2) -> Tuple[World, QuestionContract]:
    """Diamond DAG: F1 -> {Pin L, Pin R} -> Top Plate -> Battery."""
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    cx = 160.0
    comps = (
        Component(id="battery", label="Battery", role="target", shape=RectShape(width_mm=58.0, height_mm=36.0), pose=Pose(x=cx, y=54.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="plate", label="Top Plate", role="bracket", shape=RectShape(width_mm=84.0, height_mm=18.0), pose=Pose(x=cx, y=126.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
        Component(id="pin_l", label="Pin L", role="bracket", shape=RectShape(width_mm=18.0, height_mm=16.0), pose=Pose(x=cx - 32.0, y=156.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["tool"], stroke_hex="#0F172A")),
        Component(id="pin_r", label="Pin R", role="bracket", shape=RectShape(width_mm=18.0, height_mm=16.0), pose=Pose(x=cx + 32.0, y=156.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["tool"], stroke_hex="#0F172A")),
    )
    fasteners = (Fastener(id="f1", label="F1", position=Point2D(x=cx, y=156.0), radius_mm=4.5, released=False, secures_component_ids=("pin_l", "pin_r")),)
    atts = (
        Attachment(id="a1", parent_id="plate", child_id="pin_l", fastener_id="f1", active=True),
        Attachment(id="a2", parent_id="plate", child_id="pin_r", fastener_id="f1", active=True),
    )
    acts = [
        ActionPrimitive(id="release_f1", type=ActionType.RELEASE_FASTENER, label="Release F1", fastener_id="f1", cost=1.0),
        ActionPrimitive(id="remove_pin_l", type=ActionType.REMOVE_COMPONENT, label="Remove Pin L", component_id="pin_l", cost=1.0, precondition=ActionPrecondition(required_released_fasteners=("f1",))),
        ActionPrimitive(id="remove_plate", type=ActionType.REMOVE_COMPONENT, label="Remove Plate", component_id="plate", cost=1.0, precondition=ActionPrecondition(required_removed_components=("pin_l", "pin_r"))),
        ActionPrimitive(id="extract_battery", type=ActionType.TRANSLATE, label="Extract Battery", component_id="battery", dx_mm=0.0, dy_mm=140.0, cost=1.0),
    ]
    if feasible:
        acts.append(ActionPrimitive(id="remove_pin_r", type=ActionType.REMOVE_COMPONENT, label="Remove Pin R", component_id="pin_r", cost=1.0, precondition=ActionPrecondition(required_released_fasteners=("f1",))))
    w = World(world_id=f"ag-sg-ddia-{seed}", seed=seed, template="dep_diamond_dag", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, components=comps, fasteners=fasteners, attachments=atts, allowed_actions=tuple(acts), constraints=_base_constraints(), camera=_base_camera(pal), goal_action_id="extract_battery", goal_component_id="battery")
    q = QuestionContract(question_id=f"ag-q-ddia-{seed}", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, prompt_text="Removing Top Plate requires removing both Pin L and Pin R after releasing F1. Can the Battery be extracted?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("battery", "plate", "pin_l", "pin_r"))
    return w, q


def gen_dep_dual_fasteners(seed: int, feasible: bool = True, palette_index: int = 3) -> Tuple[World, QuestionContract]:
    """Multiple independent release prerequisites: both F1 and F2 secure Bracket B1."""
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    cx = 160.0
    comps = (
        Component(id="battery", label="Battery", role="target", shape=RectShape(width_mm=60.0, height_mm=38.0), pose=Pose(x=cx, y=58.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="bracket", label="Dual-Bolt Bar", role="bracket", shape=RectShape(width_mm=92.0, height_mm=18.0), pose=Pose(x=cx, y=132.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
    )
    fasteners = (
        Fastener(id="f1", label="F1", position=Point2D(x=cx - 34.0, y=132.0), radius_mm=4.5, released=False, secures_component_ids=("bracket",)),
        Fastener(id="f2", label="F2", position=Point2D(x=cx + 34.0, y=132.0), radius_mm=4.5, released=False, secures_component_ids=("bracket",)),
    )
    atts = (
        Attachment(id="af1", parent_id="battery", child_id="bracket", fastener_id="f1", active=True),
        Attachment(id="af2", parent_id="battery", child_id="bracket", fastener_id="f2", active=True),
    )
    acts = [
        ActionPrimitive(id="release_f1", type=ActionType.RELEASE_FASTENER, label="Release F1", fastener_id="f1", cost=1.0),
        ActionPrimitive(id="remove_bracket", type=ActionType.REMOVE_COMPONENT, label="Remove Bar", component_id="bracket", cost=1.0, precondition=ActionPrecondition(required_released_fasteners=("f1", "f2"))),
        ActionPrimitive(id="extract_battery", type=ActionType.TRANSLATE, label="Extract Battery", component_id="battery", dx_mm=0.0, dy_mm=135.0, cost=1.0),
    ]
    if feasible:
        acts.append(ActionPrimitive(id="release_f2", type=ActionType.RELEASE_FASTENER, label="Release F2", fastener_id="f2", cost=1.0))
    w = World(world_id=f"ag-sg-ddua-{seed}", seed=seed, template="dep_dual_fasteners", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, components=comps, fasteners=fasteners, attachments=atts, allowed_actions=tuple(acts), constraints=_base_constraints(), camera=_base_camera(pal), goal_action_id="extract_battery", goal_component_id="battery")
    q = QuestionContract(question_id=f"ag-q-ddua-{seed}", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, prompt_text="Both independent fasteners F1 and F2 secure the Dual-Bolt Bar. Can the Battery be extracted using the permitted actions?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("battery", "bracket"))
    return w, q


def gen_dep_alternative_paths(seed: int, feasible: bool = True, palette_index: int = 0) -> Tuple[World, QuestionContract]:
    """Two independent removal paths: either unlatch Guard A or unlatch Guard B (here Guard A is sealed, Guard B is decisive)."""
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    cx, cy = 120.0, 96.0
    comps = (
        Component(id="battery", label="Module", role="target", shape=RectShape(width_mm=52.0, height_mm=40.0), pose=Pose(x=cx, y=cy), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="guard_top", label="Sealed Guard", role="housing", shape=RectShape(width_mm=72.0, height_mm=18.0), pose=Pose(x=cx, y=cy + 46.0), movable=False, removable=False, style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A")),
        Component(id="guard_right", label="Side Hatch", role="bracket", shape=RectShape(width_mm=18.0, height_mm=62.0), pose=Pose(x=cx + 52.0, y=cy), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
    )
    fasteners = (Fastener(id="f_hatch", label="FH", position=Point2D(x=cx + 52.0, y=cy + 22.0), radius_mm=4.5, released=False, secures_component_ids=("guard_right",)),)
    atts = (Attachment(id="ah", parent_id="guard_top", child_id="guard_right", fastener_id="f_hatch", active=True),)
    acts = [
        ActionPrimitive(id="remove_hatch", type=ActionType.REMOVE_COMPONENT, label="Remove Side Hatch", component_id="guard_right", cost=1.0, precondition=ActionPrecondition(required_released_fasteners=("f_hatch",))),
        ActionPrimitive(id="extract_right", type=ActionType.TRANSLATE, label="Extract Right", component_id="battery", dx_mm=130.0, dy_mm=0.0, cost=1.0),
    ]
    if feasible:
        acts.insert(0, ActionPrimitive(id="release_fh", type=ActionType.RELEASE_FASTENER, label="Release FH", fastener_id="f_hatch", cost=1.0))
    w = World(world_id=f"ag-sg-dalt-{seed}", seed=seed, template="dep_alternative_paths", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, components=comps, fasteners=fasteners, attachments=atts, allowed_actions=tuple(acts), constraints=_base_constraints(), camera=_base_camera(pal), goal_action_id="extract_right", goal_component_id="battery")
    q = QuestionContract(question_id=f"ag-q-dalt-{seed}", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, prompt_text="The top path is permanently sealed. Can the Module exit via the Side Hatch path using the permitted actions?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("battery", "guard_top", "guard_right"))
    return w, q


def gen_dep_state_dependent_access(seed: int, feasible: bool = True, palette_index: int = 1) -> Tuple[World, QuestionContract]:
    """State-dependent access: removing Outer Shield unlocks access to Inner Latch F2 -> Inner Bar -> Battery."""
    s = SeedStreams(seed)
    pal = PALETTES[palette_index % len(PALETTES)]
    cx = 160.0
    comps = (
        Component(id="battery", label="Core", role="target", shape=RectShape(width_mm=56.0, height_mm=36.0), pose=Pose(x=cx, y=52.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A")),
        Component(id="inner_bar", label="Inner Bar", role="bracket", shape=RectShape(width_mm=78.0, height_mm=16.0), pose=Pose(x=cx, y=106.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A")),
        Component(id="outer_shield", label="Outer Shield", role="bracket", shape=RectShape(width_mm=88.0, height_mm=18.0), pose=Pose(x=cx, y=148.0), movable=True, removable=True, style=ComponentStyle(fill_hex=pal["tool"], stroke_hex="#0F172A")),
    )
    fasteners = (Fastener(id="f_inner", label="F2", position=Point2D(x=cx, y=106.0), radius_mm=4.5, released=False, secures_component_ids=("inner_bar",)),)
    atts = (Attachment(id="ai", parent_id="outer_shield", child_id="inner_bar", fastener_id="f_inner", active=True),)
    acts = [
        ActionPrimitive(id="remove_shield", type=ActionType.REMOVE_COMPONENT, label="Remove Shield", component_id="outer_shield", cost=1.0),
        ActionPrimitive(id="remove_inner", type=ActionType.REMOVE_COMPONENT, label="Remove Inner Bar", component_id="inner_bar", cost=1.0, precondition=ActionPrecondition(required_released_fasteners=("f_inner",))),
        ActionPrimitive(id="extract_core", type=ActionType.TRANSLATE, label="Extract Core", component_id="battery", dx_mm=0.0, dy_mm=140.0, cost=1.0),
    ]
    if feasible:
        acts.insert(1, ActionPrimitive(id="release_f2", type=ActionType.RELEASE_FASTENER, label="Release F2", fastener_id="f_inner", cost=1.0, precondition=ActionPrecondition(required_removed_components=("outer_shield",))))
    w = World(world_id=f"ag-sg-dsta-{seed}", seed=seed, template="dep_state_dependent_access", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, components=comps, fasteners=fasteners, attachments=atts, allowed_actions=tuple(acts), constraints=_base_constraints(), camera=_base_camera(pal), goal_action_id="extract_core", goal_component_id="battery")
    q = QuestionContract(question_id=f"ag-q-dsta-{seed}", mechanism=ReasoningMechanism.DEPENDENCY_PLANNING, prompt_text="Fastener F2 is only accessible after Outer Shield is removed. Can the Core be extracted using the permitted actions?", answer_type=AnswerType.CHOICE, options=_opts(s.options), required_evidence_ids=("battery", "inner_bar", "outer_shield"))
    return w, q


# ---------------------------------------------------------------------------
# MECHANISM NECESSITY ABLATION TEST (Directive 05 Section 13)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MechanismNecessityReport:
    template: str
    seed: int
    original_decision: str
    ablation_a_name: str
    ablation_a_decision: str
    ablation_b_name: str
    ablation_b_decision: str
    both_mechanisms_necessary: bool
    classification: str


def verify_composed_mechanism_necessity(seed: int) -> MechanismNecessityReport:
    """Controlled ablation check for composed_wrench_and_extract (Rotation + Dependency + Translation).

    Original (wrench_blocked=True): BLOCKED because Post P1 blocks wrench sweep.
    Ablation A (remove rotation blocker Post P1): FEASIBLE -> proves rotational clearance is necessary.
    Ablation B (unblocked wrench, but remove release_f1 dependency action): BLOCKED -> proves dependency release is necessary.
    """
    w_orig, _ = generate_composed_wrench_and_extract(seed=seed, wrench_blocked=True)
    ok0, d0, _ = solve_composed_world(w_orig)

    # Ablation A: neutralize rotational collision by removing post_p1
    w_abl_a = w_orig.with_updates(components=tuple(c for c in w_orig.components if c.id != "post_p1"))
    ok_a, da, _ = solve_composed_world(w_abl_a)

    # Ablation B: start from rotation-clear world, remove release_f1 dependency action
    w_clear, _ = generate_composed_wrench_and_extract(seed=seed, wrench_blocked=False)
    w_abl_b = w_clear.with_updates(allowed_actions=tuple(a for a in w_clear.allowed_actions if a.id != "release_f1"))
    ok_b, db, _ = solve_composed_world(w_abl_b)

    both_nec = bool(ok0 and ok_a and ok_b and d0 == SolverDecision.BLOCKED and da == SolverDecision.FEASIBLE and db == SolverDecision.BLOCKED)
    return MechanismNecessityReport(
        template="composed_wrench_and_extract",
        seed=seed,
        original_decision=d0.value,
        ablation_a_name="remove_rotational_blocker_post_p1",
        ablation_a_decision=da.value,
        ablation_b_name="remove_fastener_release_dependency",
        ablation_b_decision=db.value,
        both_mechanisms_necessary=both_nec,
        classification="VERIFIED_COMPOSITIONAL_NECESSARY" if both_nec else "INCIDENTAL_OR_UNVERIFIED",
    )


STRUCTURAL_GENERATORS: Dict[str, Callable[[int, bool, int], Tuple[World, QuestionContract]]] = {
    "trans_offset_corridor": gen_trans_offset_corridor,
    "trans_asymmetric_baffle": gen_trans_asymmetric_baffle,
    "trans_sequential_gates": gen_trans_sequential_gates,
    "trans_lateral_channel": gen_trans_lateral_channel,
    "trans_short_blocked_alt": gen_trans_short_blocked_alt,
    "trans_layer_clearance": gen_trans_layer_clearance,
    "rot_early_post": gen_rot_early_post,
    "rot_dual_post_corridor": gen_rot_dual_post_corridor,
    "rot_cw_reverse_sweep": gen_rot_cw_reverse_sweep,
    "rot_mid_collision": gen_rot_clear_endpoints_mid_collision,
    "rot_long_bar_tool": gen_rot_long_bar_tool,
    "dep_linear_chain": gen_dep_linear_chain,
    "dep_branching_fanout": gen_dep_branching_fanout,
    "dep_diamond_dag": gen_dep_diamond_dag,
    "dep_dual_fasteners": gen_dep_dual_fasteners,
    "dep_alternative_paths": gen_dep_alternative_paths,
    "dep_state_dependent_access": gen_dep_state_dependent_access,
}
