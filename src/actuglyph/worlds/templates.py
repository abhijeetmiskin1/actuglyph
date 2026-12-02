"""WorldForge procedural mechanical templates with structural diversity across 3 core mechanisms."""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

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
    World,
)
from actuglyph.worlds.rng import SeedStreams

PALETTES: Tuple[Dict[str, str], ...] = (
    {
        "bg": "#F8FAFC",
        "target": "#3B82F6",
        "housing": "#475569",
        "bracket": "#D97706",
        "obstacle": "#64748B",
        "tool": "#0EA5E9",
        "distractor": "#94A3B8",
    },
    {
        "bg": "#F1F5F9",
        "target": "#6366F1",
        "housing": "#334155",
        "bracket": "#B45309",
        "obstacle": "#52525B",
        "tool": "#0284C7",
        "distractor": "#A1A1AA",
    },
    {
        "bg": "#FAF5FF",
        "target": "#2563EB",
        "housing": "#3F3F46",
        "bracket": "#CA8A04",
        "obstacle": "#6B7280",
        "tool": "#0891B2",
        "distractor": "#9CA3AF",
    },
    {
        "bg": "#F0F9FF",
        "target": "#4F46E5",
        "housing": "#1E293B",
        "bracket": "#EA580C",
        "obstacle": "#4B5563",
        "tool": "#0369A1",
        "distractor": "#71717A",
    },
)


def _pick_palette(rng_app, palette_index: Optional[int] = None) -> Dict[str, str]:
    if palette_index is not None:
        return PALETTES[palette_index % len(PALETTES)]
    return PALETTES[rng_app.randrange(len(PALETTES))]


def generate_battery_bay(
    seed: int,
    target_margin_mm: Optional[float] = None,
    palette_index: Optional[int] = None,
    structural_variant: Optional[int] = None,
) -> Tuple[World, QuestionContract]:
    """Generate a Battery Service Bay translational extraction task with structural variants."""
    streams = SeedStreams(seed)
    g = streams.geometry
    app = streams.appearance
    opt_rng = streams.options
    pal = _pick_palette(app, palette_index)
    variant = structural_variant if structural_variant is not None else g.choice([0, 1])

    clearance = 2.0
    batt_w = float(g.choice([76, 84, 92, 100]))
    batt_h = float(g.choice([46, 52, 58]))
    margin = float(target_margin_mm) if target_margin_mm is not None else g.choice([-1.0, 1.0]) * float(g.choice([3.5, 6.0, 9.0]))

    opening_w = batt_w + 2.0 * (clearance + margin)
    center_x = 160.0 + float(g.choice([-12, -6, 0, 6, 12]))
    batt_y = 62.0
    wall_y = 148.0
    wall_w = 44.0
    wall_h = 26.0

    left_x = center_x - opening_w / 2.0 - wall_w / 2.0
    right_x = center_x + opening_w / 2.0 + wall_w / 2.0

    components = [
        Component(
            id="target",
            label="Battery",
            role="target",
            shape=RectShape(width_mm=batt_w, height_mm=batt_h),
            pose=Pose(x=center_x, y=batt_y, angle_deg=0.0),
            movable=True,
            removable=True,
            style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A"),
        ),
        Component(
            id="left_wall",
            label="Wall L",
            role="housing",
            shape=RectShape(width_mm=wall_w, height_mm=wall_h),
            pose=Pose(x=round(left_x, 3), y=wall_y, angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A"),
        ),
        Component(
            id="right_wall",
            label="Wall R",
            role="housing",
            shape=RectShape(width_mm=wall_w, height_mm=wall_h),
            pose=Pose(x=round(right_x, 3), y=wall_y, angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A"),
        ),
        Component(
            id="bay_floor",
            label="Floor",
            role="housing",
            shape=RectShape(width_mm=210.0, height_mm=14.0),
            pose=Pose(x=center_x, y=22.0, angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["obstacle"], stroke_hex="#0F172A"),
        ),
    ]

    # Structural variant 1: add side guide rails well clear of battery path
    if variant == 1:
        components.append(
            Component(
                id="side_baffle",
                label="Baffle",
                role="rail",
                shape=RectShape(width_mm=14.0, height_mm=56.0),
                pose=Pose(x=round(left_x - 4.0, 3), y=88.0, angle_deg=0.0),
                style=ComponentStyle(fill_hex=pal["obstacle"], stroke_hex="#0F172A"),
            )
        )

    action = ActionPrimitive(id="extract_up", type=ActionType.TRANSLATE, label="Extract Up", component_id="target", dx_mm=0.0, dy_mm=140.0)
    world = World(
        world_id=f"ag-world-bb-{seed}",
        seed=seed,
        template="battery_bay",
        mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY,
        components=tuple(components),
        allowed_actions=(action,),
        constraints=Constraints(clearance_mm=clearance, tolerance_mm=0.05, rotation_allowed=False, contact_policy=ContactPolicy.STRICT_EXCEPT_DECLARED),
        camera=Camera(pixels_per_mm=3.0, width_px=960, height_px=720, origin_x_mm=0.0, origin_y_mm=0.0, background_hex=pal["bg"]),
        goal_action_id="extract_up",
        goal_component_id="target",
        metadata={"target_margin_mm": margin, "opening_w_mm": round(opening_w, 3), "structural_variant": variant},
    )

    yes_first = opt_rng.choice([True, False])
    opts = (
        (AnswerOption(id="A", text="Yes"), AnswerOption(id="B", text="No"))
        if yes_first
        else (AnswerOption(id="A", text="No"), AnswerOption(id="B", text="Yes"))
    )
    question = QuestionContract(
        question_id=f"ag-q-bb-{seed}",
        mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY,
        prompt_text=(
            f"Can the rigid Battery move straight upward along the marked extraction arrow without "
            f"rotating while maintaining at least {clearance:g} mm clearance from all housing walls?"
        ),
        answer_type=AnswerType.CHOICE,
        options=opts,
        required_evidence_ids=("target", "left_wall", "right_wall"),
    )
    return world, question


def generate_motor_cradle(
    seed: int,
    target_margin_mm: Optional[float] = None,
    palette_index: Optional[int] = None,
    structural_variant: Optional[int] = None,
) -> Tuple[World, QuestionContract]:
    """Generate a Motor Cradle horizontal slide extraction task."""
    streams = SeedStreams(seed)
    g = streams.geometry
    app = streams.appearance
    opt_rng = streams.options
    pal = _pick_palette(app, palette_index)
    variant = structural_variant if structural_variant is not None else g.choice([0, 1])

    clearance = 2.0
    motor_w = float(g.choice([54, 62, 70]))
    motor_h = float(g.choice([48, 56, 64]))
    margin = float(target_margin_mm) if target_margin_mm is not None else g.choice([-1.0, 1.0]) * float(g.choice([3.5, 6.0, 10.0]))

    gate_gap = motor_h + 2.0 * (clearance + margin)
    center_y = 120.0 + float(g.choice([-10, 0, 10]))
    motor_x = 76.0
    gate_x = 178.0
    gate_w, gate_h = 24.0, 44.0

    top_y = center_y + gate_gap / 2.0 + gate_h / 2.0
    bot_y = center_y - gate_gap / 2.0 - gate_h / 2.0

    components = [
        Component(
            id="motor",
            label="Motor",
            role="target",
            shape=RectShape(width_mm=motor_w, height_mm=motor_h),
            pose=Pose(x=motor_x, y=center_y, angle_deg=0.0),
            movable=True,
            removable=True,
            style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A"),
        ),
        Component(
            id="top_stop",
            label="Stop T",
            role="bracket",
            shape=RectShape(width_mm=gate_w, height_mm=gate_h),
            pose=Pose(x=gate_x, y=round(top_y, 3), angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A"),
        ),
        Component(
            id="bottom_stop",
            label="Stop B",
            role="bracket",
            shape=RectShape(width_mm=gate_w, height_mm=gate_h),
            pose=Pose(x=gate_x, y=round(bot_y, 3), angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A"),
        ),
        Component(
            id="back_plate",
            label="Back",
            role="housing",
            shape=RectShape(width_mm=14.0, height_mm=140.0),
            pose=Pose(x=24.0, y=center_y, angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A"),
        ),
    ]

    if variant == 1:
        # Upper-layer non-interfering cover bar (z=18..24 mm vs motor z=0..10 mm)
        components.append(
            Component(
                id="upper_bar",
                label="Rail Z+",
                role="cover",
                shape=RectShape(width_mm=80.0, height_mm=12.0),
                pose=Pose(x=130.0, y=center_y + 62.0, angle_deg=0.0),
                layer_z_min_mm=18.0,
                layer_z_max_mm=24.0,
                style=ComponentStyle(fill_hex=pal["obstacle"], stroke_hex="#0F172A"),
            )
        )

    action = ActionPrimitive(id="slide_right", type=ActionType.TRANSLATE, label="Slide Right", component_id="motor", dx_mm=170.0, dy_mm=0.0)
    world = World(
        world_id=f"ag-world-mc-{seed}",
        seed=seed,
        template="motor_cradle",
        mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY,
        components=tuple(components),
        allowed_actions=(action,),
        constraints=Constraints(clearance_mm=clearance, tolerance_mm=0.05, rotation_allowed=False, contact_policy=ContactPolicy.STRICT_EXCEPT_DECLARED),
        camera=Camera(pixels_per_mm=3.0, width_px=960, height_px=720, origin_x_mm=0.0, origin_y_mm=0.0, background_hex=pal["bg"]),
        goal_action_id="slide_right",
        goal_component_id="motor",
        metadata={"target_margin_mm": margin, "structural_variant": variant},
    )

    yes_first = opt_rng.choice([True, False])
    opts = (
        (AnswerOption(id="A", text="Yes"), AnswerOption(id="B", text="No"))
        if yes_first
        else (AnswerOption(id="A", text="No"), AnswerOption(id="B", text="Yes"))
    )
    question = QuestionContract(
        question_id=f"ag-q-mc-{seed}",
        mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY,
        prompt_text=(
            f"Can the Motor slide straight to the right along the marked rail direction without "
            f"rotating while preserving at least {clearance:g} mm clearance from the end stops?"
        ),
        answer_type=AnswerType.CHOICE,
        options=opts,
        required_evidence_ids=("motor", "top_stop", "bottom_stop"),
    )
    return world, question


def generate_tool_station(
    seed: int,
    target_margin_mm: Optional[float] = None,
    palette_index: Optional[int] = None,
    structural_variant: Optional[int] = None,
) -> Tuple[World, QuestionContract]:
    """Generate a Tool-Access Station rotational wrench-sweep clearance task."""
    streams = SeedStreams(seed)
    g = streams.geometry
    app = streams.appearance
    opt_rng = streams.options
    pal = _pick_palette(app, palette_index)
    variant = structural_variant if structural_variant is not None else g.choice([0, 1])

    clearance = 2.0
    pivot_x, pivot_y = 155.0, 115.0
    wrench_len = float(g.choice([68, 76, 84]))
    wrench_rad = 6.0
    start_deg = float(g.choice([15, 25, 35, 320]))
    sweep_deg = float(g.choice([80, 90, 100]))
    mid_deg = start_deg + 0.5 * sweep_deg

    margin = float(target_margin_mm) if target_margin_mm is not None else g.choice([-1.0, 1.0]) * float(g.choice([4.0, 7.0, 11.0]))
    post_rad = float(g.choice([12, 15, 18]))
    dist_from_pivot = wrench_len + wrench_rad + post_rad + clearance + margin
    rad_mid = math.radians(mid_deg)
    post_x = pivot_x + dist_from_pivot * math.cos(rad_mid)
    post_y = pivot_y + dist_from_pivot * math.sin(rad_mid)

    opp_rad = math.radians(mid_deg + 180.0)
    aux_x = pivot_x + 95.0 * math.cos(opp_rad)
    aux_y = pivot_y + 95.0 * math.sin(opp_rad)

    components = [
        Component(
            id="wrench",
            label="Wrench",
            role="tool",
            shape=CapsuleShape(length_mm=wrench_len, radius_mm=wrench_rad),
            pose=Pose(x=pivot_x, y=pivot_y, angle_deg=start_deg),
            movable=True,
            style=ComponentStyle(fill_hex=pal["tool"], stroke_hex="#0F172A"),
        ),
        Component(
            id="post_1",
            label="Post P1",
            role="obstacle",
            shape=CircleShape(radius_mm=post_rad),
            pose=Pose(x=round(post_x, 3), y=round(post_y, 3), angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A"),
        ),
        Component(
            id="post_2",
            label="Post P2",
            role="housing",
            shape=CircleShape(radius_mm=12.0),
            pose=Pose(x=round(aux_x, 3), y=round(aux_y, 3), angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A"),
        ),
    ]

    if variant == 1:
        # Additional clear circular standoff outside sweep radius
        far_rad = math.radians(mid_deg + 120.0)
        components.append(
            Component(
                id="post_3",
                label="Post P3",
                role="housing",
                shape=CircleShape(radius_mm=10.0),
                pose=Pose(x=round(pivot_x + 112.0 * math.cos(far_rad), 3), y=round(pivot_y + 112.0 * math.sin(far_rad), 3)),
                style=ComponentStyle(fill_hex=pal["obstacle"], stroke_hex="#0F172A"),
            )
        )

    action = ActionPrimitive(
        id="sweep_wrench",
        type=ActionType.ROTATE,
        label=f"Sweep {int(sweep_deg)} deg CCW",
        component_id="wrench",
        pivot_x_mm=pivot_x,
        pivot_y_mm=pivot_y,
        start_angle_deg=start_deg,
        sweep_angle_deg=sweep_deg,
    )
    world = World(
        world_id=f"ag-world-ts-{seed}",
        seed=seed,
        template="tool_station",
        mechanism=ReasoningMechanism.ROTATIONAL_CLEARANCE,
        components=tuple(components),
        fasteners=(Fastener(id="bolt_pivot", label="Bolt", position=Point2D(x=pivot_x, y=pivot_y), radius_mm=4.5),),
        allowed_actions=(action,),
        constraints=Constraints(clearance_mm=clearance, tolerance_mm=0.05, rotation_allowed=True, contact_policy=ContactPolicy.STRICT_EXCEPT_DECLARED),
        camera=Camera(pixels_per_mm=2.5, width_px=960, height_px=720, origin_x_mm=-20.0, origin_y_mm=-20.0, background_hex=pal["bg"]),
        goal_action_id="sweep_wrench",
        metadata={"target_margin_mm": margin, "post_dist_mm": round(dist_from_pivot, 3), "structural_variant": variant},
    )

    yes_first = opt_rng.choice([True, False])
    opts = (
        (AnswerOption(id="A", text="Yes"), AnswerOption(id="B", text="No"))
        if yes_first
        else (AnswerOption(id="A", text="No"), AnswerOption(id="B", text="Yes"))
    )
    question = QuestionContract(
        question_id=f"ag-q-ts-{seed}",
        mechanism=ReasoningMechanism.ROTATIONAL_CLEARANCE,
        prompt_text=(
            f"Can the rigid Wrench complete the full {int(sweep_deg)}-degree counter-clockwise sweep "
            f"around the pivot Bolt along the marked arc with at least {clearance:g} mm clearance from all posts?"
        ),
        answer_type=AnswerType.CHOICE,
        options=opts,
        required_evidence_ids=("wrench", "post_1"),
    )
    return world, question


def generate_service_assembly(
    seed: int,
    bracket_blocks: Optional[bool] = None,
    palette_index: Optional[int] = None,
    structural_variant: Optional[int] = None,
) -> Tuple[World, QuestionContract]:
    """Generate a Modular Service Assembly dependency-constrained disassembly task."""
    streams = SeedStreams(seed)
    g = streams.geometry
    app = streams.appearance
    opt_rng = streams.options
    pal = _pick_palette(app, palette_index)
    variant = structural_variant if structural_variant is not None else g.choice([0, 1])

    clearance = 2.0
    if bracket_blocks is None:
        bracket_blocks = bool(g.choice([True, False]))

    center_x = 135.0 + float(g.choice([-12, -6, 0, 6, 12]))
    mod_w = float(g.choice([62, 68, 72]))
    mod_h = float(g.choice([44, 48, 52]))
    bracket_x = center_x if bracket_blocks else center_x + 88.0
    bracket_y = 148.0 + float(g.choice([-4, 0, 4]))
    fastener_x = bracket_x - 18.0
    fastener_y = bracket_y

    components = [
        Component(
            id="module_m1",
            label="Module M1",
            role="target",
            shape=RectShape(width_mm=mod_w, height_mm=mod_h),
            pose=Pose(x=center_x, y=64.0, angle_deg=0.0),
            movable=True,
            removable=True,
            style=ComponentStyle(fill_hex=pal["target"], stroke_hex="#0F172A"),
        ),
        Component(
            id="bracket_b1",
            label="Bracket B1",
            role="bracket",
            shape=RectShape(width_mm=64.0, height_mm=22.0),
            pose=Pose(x=bracket_x, y=bracket_y, angle_deg=0.0),
            movable=True,
            removable=True,
            style=ComponentStyle(fill_hex=pal["bracket"], stroke_hex="#0F172A"),
        ),
        Component(
            id="frame_l",
            label="Frame L",
            role="housing",
            shape=RectShape(width_mm=24.0, height_mm=78.0),
            pose=Pose(x=center_x - mod_w / 2.0 - 24.0, y=72.0, angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A"),
        ),
        Component(
            id="frame_r",
            label="Frame R",
            role="housing",
            shape=RectShape(width_mm=24.0, height_mm=78.0),
            pose=Pose(x=center_x + mod_w / 2.0 + 24.0, y=72.0, angle_deg=0.0),
            style=ComponentStyle(fill_hex=pal["housing"], stroke_hex="#0F172A"),
        ),
    ]

    if variant == 1:
        components.append(
            Component(
                id="base_bar",
                label="Base",
                role="rail",
                shape=RectShape(width_mm=160.0, height_mm=12.0),
                pose=Pose(x=center_x, y=20.0, angle_deg=0.0),
                style=ComponentStyle(fill_hex=pal["obstacle"], stroke_hex="#0F172A"),
            )
        )

    fasteners = (
        Fastener(
            id="fastener_f1",
            label="F1",
            position=Point2D(x=fastener_x, y=fastener_y),
            radius_mm=4.5,
            released=False,
            secures_component_ids=("bracket_b1",),
        ),
    )
    attachments = (Attachment(id="att_b1", parent_id="frame_l", child_id="bracket_b1", fastener_id="fastener_f1", active=True),)
    actions = (
        ActionPrimitive(id="release_f1", type=ActionType.RELEASE_FASTENER, label="Release F1", fastener_id="fastener_f1", cost=1.0),
        ActionPrimitive(
            id="remove_bracket_b1",
            type=ActionType.REMOVE_COMPONENT,
            label="Remove Bracket B1",
            component_id="bracket_b1",
            cost=1.0,
            precondition=ActionPrecondition(required_released_fasteners=("fastener_f1",)),
        ),
        ActionPrimitive(id="extract_module_m1", type=ActionType.TRANSLATE, label="Extract M1 Up", component_id="module_m1", dx_mm=0.0, dy_mm=130.0, cost=1.0),
    )

    world = World(
        world_id=f"ag-world-sa-{seed}",
        seed=seed,
        template="service_assembly",
        mechanism=ReasoningMechanism.DEPENDENCY_PLANNING,
        components=tuple(components),
        fasteners=fasteners,
        attachments=attachments,
        allowed_actions=actions,
        constraints=Constraints(clearance_mm=clearance, tolerance_mm=0.05, rotation_allowed=False, contact_policy=ContactPolicy.STRICT_EXCEPT_DECLARED),
        camera=Camera(pixels_per_mm=3.0, width_px=960, height_px=720, origin_x_mm=0.0, origin_y_mm=0.0, background_hex=pal["bg"]),
        goal_action_id="extract_module_m1",
        goal_component_id="module_m1",
        metadata={"bracket_blocks": bracket_blocks, "structural_variant": variant},
    )

    raw_opts = [
        ("extract_module_m1", "Extract Module M1 directly without removing Bracket B1"),
        ("release_f1 -> remove_bracket_b1 -> extract_module_m1", "Release Fastener F1, remove Bracket B1, then extract Module M1"),
        ("remove_bracket_b1 -> extract_module_m1", "Remove Bracket B1 directly (without releasing F1), then extract Module M1"),
        ("release_f1 -> extract_module_m1", "Release Fastener F1, leave Bracket B1 in place, then extract Module M1"),
    ]
    opt_rng.shuffle(raw_opts)
    letters = ("A", "B", "C", "D")
    opts = tuple(AnswerOption(id=letters[i], text=text, action_id=key) for i, (key, text) in enumerate(raw_opts))
    question = QuestionContract(
        question_id=f"ag-q-sa-{seed}",
        mechanism=ReasoningMechanism.DEPENDENCY_PLANNING,
        prompt_text=(
            "Which shortest valid service sequence extracts Module M1 upward along the marked arrow "
            "while obeying fastener F1 attachment and clearance constraints?"
        ),
        answer_type=AnswerType.CHOICE,
        options=opts,
        required_evidence_ids=("module_m1", "bracket_b1"),
    )
    return world, question


TEMPLATE_REGISTRY = {
    "battery_bay": generate_battery_bay,
    "motor_cradle": generate_motor_cradle,
    "tool_station": generate_tool_station,
    "service_assembly": generate_service_assembly,
}


def list_templates() -> List[Dict[str, str]]:
    return [
        {
            "id": "battery_bay",
            "name": "Battery Service Bay",
            "mechanism": ReasoningMechanism.TRANSLATIONAL_FEASIBILITY.value,
            "description": "Rigid vertical battery extraction through constrained housing walls.",
        },
        {
            "id": "motor_cradle",
            "name": "Motor Cradle Slide",
            "mechanism": ReasoningMechanism.TRANSLATIONAL_FEASIBILITY.value,
            "description": "Horizontal rail extraction between top and bottom end stops.",
        },
        {
            "id": "tool_station",
            "name": "Tool-Access Wrench Station",
            "mechanism": ReasoningMechanism.ROTATIONAL_CLEARANCE.value,
            "description": "Continuous radial wrench sweep around a fixed pivot bolt with circular obstacles.",
        },
        {
            "id": "service_assembly",
            "name": "Modular Service Assembly",
            "mechanism": ReasoningMechanism.DEPENDENCY_PLANNING.value,
            "description": "Fastener-secured bracket dependency and shortest valid disassembly planning.",
        },
    ]
