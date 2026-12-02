"""Typed Physics Mutation Testing operators for CausalMatrix / BoundaryAtlas / InterventionIQ."""

from __future__ import annotations

from typing import Any, Dict, Tuple

from actuglyph.domain import (
    CapsuleShape,
    Component,
    ComponentStyle,
    MutationOperator,
    Pose,
    RectShape,
    World,
)
from actuglyph.worlds.templates import PALETTES


def apply_mutation(
    world: World,
    operator: MutationOperator,
    params: Dict[str, Any],
) -> Tuple[World, Tuple[str, ...], Tuple[str, ...]]:
    comps = list(world.components)

    if operator == MutationOperator.SHIFT_BLOCKER:
        cid = params["component_id"]
        dx = float(params.get("dx_mm", 0.0))
        dy = float(params.get("dy_mm", 0.0))
        new_comps = []
        for c in comps:
            if c.id == cid:
                c = c.with_updates(pose=Pose(x=round(c.pose.x + dx, 3), y=round(c.pose.y + dy, 3), angle_deg=c.pose.angle_deg))
            new_comps.append(c)
        return (
            world.with_updates(world_id=f"{world.world_id}-m-shift", components=tuple(new_comps)),
            (f"components.{cid}.pose",),
            ("constraints", "allowed_actions", "camera"),
        )

    if operator == MutationOperator.RESIZE_OPENING:
        left_id = params.get("left_id", "left_wall")
        right_id = params.get("right_id", "right_wall")
        axis = params.get("axis", "x")
        delta = float(params["delta_each_mm"])
        new_comps = []
        for c in comps:
            if c.id == left_id:
                p = Pose(
                    x=round(c.pose.x - delta, 3) if axis == "x" else c.pose.x,
                    y=round(c.pose.y - delta, 3) if axis == "y" else c.pose.y,
                    angle_deg=c.pose.angle_deg,
                )
                c = c.with_updates(pose=p)
            elif c.id == right_id:
                p = Pose(
                    x=round(c.pose.x + delta, 3) if axis == "x" else c.pose.x,
                    y=round(c.pose.y + delta, 3) if axis == "y" else c.pose.y,
                    angle_deg=c.pose.angle_deg,
                )
                c = c.with_updates(pose=p)
            new_comps.append(c)
        return (
            world.with_updates(world_id=f"{world.world_id}-m-opening", components=tuple(new_comps)),
            (f"components.{left_id}.pose", f"components.{right_id}.pose"),
            ("constraints", "allowed_actions"),
        )

    if operator == MutationOperator.CHANGE_TOOL_DIMENSIONS:
        cid = params.get("component_id", "wrench")
        delta_len = float(params.get("delta_length_mm", 0.0))
        new_comps = []
        for c in comps:
            if c.id == cid and isinstance(c.shape, CapsuleShape):
                c = c.with_updates(shape=CapsuleShape(length_mm=max(10.0, round(c.shape.length_mm + delta_len, 3)), radius_mm=c.shape.radius_mm))
            new_comps.append(c)
        return (
            world.with_updates(world_id=f"{world.world_id}-m-tool", components=tuple(new_comps)),
            (f"components.{cid}.shape.length_mm",),
            ("constraints", "allowed_actions"),
        )

    if operator == MutationOperator.RECOLOR:
        pal_idx = int(params.get("palette_index", 1)) % len(PALETTES)
        pal = PALETTES[pal_idx]
        pattern = params.get("pattern", "hatch")
        new_comps = [
            c.with_updates(
                style=ComponentStyle(
                    fill_hex=pal.get(c.role, pal["obstacle"]),
                    stroke_hex=c.style.stroke_hex,
                    pattern=pattern if c.role in ("housing", "bracket") else "solid",
                    opacity=c.style.opacity,
                )
            )
            for c in comps
        ]
        new_cam = world.camera.with_updates(background_hex=pal["bg"])
        return (
            world.with_updates(world_id=f"{world.world_id}-m-recolor-{pal_idx}", components=tuple(new_comps), camera=new_cam),
            ("components.*.style", "camera.background_hex"),
            ("geometry_hash", "constraints", "allowed_actions"),
        )

    if operator == MutationOperator.CHANGE_BACKGROUND:
        bg_hex = str(params.get("background_hex", "#EEF2FF"))
        grid_vis = bool(params.get("grid_visible", not world.camera.grid_visible))
        return (
            world.with_updates(world_id=f"{world.world_id}-m-bg", camera=world.camera.with_updates(background_hex=bg_hex, grid_visible=grid_vis)),
            ("camera.background_hex", "camera.grid_visible"),
            ("geometry_hash", "constraints"),
        )

    if operator == MutationOperator.ADD_NONINTERFERING_DISTRACTOR:
        dist_id = str(params.get("id", "distractor_d1"))
        dist = Component(
            id=dist_id,
            label=str(params.get("label", "Aux")),
            role="distractor",
            shape=RectShape(width_mm=20.0, height_mm=16.0),
            pose=Pose(x=float(params.get("x_mm", 280.0)), y=float(params.get("y_mm", 32.0)), angle_deg=0.0),
            style=ComponentStyle(fill_hex="#94A3B8", stroke_hex="#334155"),
            is_distractor=True,
        )
        return (
            world.with_updates(world_id=f"{world.world_id}-m-dist", components=tuple(comps + [dist])),
            (f"components.{dist_id}",),
            ("geometry_hash", "constraints", "allowed_actions"),
        )

    if operator == MutationOperator.CHANGE_LAYER:
        cid = params["component_id"]
        z_min, z_max = float(params["layer_z_min_mm"]), float(params["layer_z_max_mm"])
        new_comps = [c.with_updates(layer_z_min_mm=z_min, layer_z_max_mm=z_max) if c.id == cid else c for c in comps]
        return (
            world.with_updates(world_id=f"{world.world_id}-m-layer", components=tuple(new_comps)),
            (f"components.{cid}.layer_z",),
            ("constraints", "allowed_actions"),
        )

    raise ValueError(f"Unsupported mutation operator: {operator}")
