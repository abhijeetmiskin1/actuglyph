"""Deterministic Pillow PNG and clean SVG renderer for ActuGlyph."""

from __future__ import annotations

import io
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, PngImagePlugin

from actuglyph.domain import (
    ActionType,
    CapsuleShape,
    PhysicalWitness,
    Pose,
    QuestionContract,
    SolverDecision,
    World,
    sha256_bytes,
)
from actuglyph.render.projection import component_bbox_px, component_polygon_px, world_to_px


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    s = hex_color.lstrip("#")
    if len(s) != 6:
        return (100, 116, 139)
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _draw_arrow(draw: ImageDraw.ImageDraw, start_px: Tuple[float, float], end_px: Tuple[float, float], color: Tuple[int, int, int], width: int = 4, head_len: float = 14.0) -> None:
    draw.line([start_px, end_px], fill=color, width=width)
    dx, dy = end_px[0] - start_px[0], end_px[1] - start_px[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return
    ux, uy = dx / length, dy / length
    left = (end_px[0] - head_len * ux + 0.45 * head_len * (-uy), end_px[1] - head_len * uy + 0.45 * head_len * ux)
    right = (end_px[0] - head_len * ux - 0.45 * head_len * (-uy), end_px[1] - head_len * uy - 0.45 * head_len * ux)
    draw.polygon([end_px, left, right], fill=color)


def _draw_rotation_arc(draw: ImageDraw.ImageDraw, pivot_mm: Tuple[float, float], radius_mm: float, start_deg: float, sweep_deg: float, world: World, color: Tuple[int, int, int], width: int = 3) -> None:
    steps = max(12, int(abs(sweep_deg) / 5.0))
    pts = [
        world_to_px(
            pivot_mm[0] + radius_mm * math.cos(math.radians(start_deg + sweep_deg * (i / steps))),
            pivot_mm[1] + radius_mm * math.sin(math.radians(start_deg + sweep_deg * (i / steps))),
            world.camera,
        )
        for i in range(steps + 1)
    ]
    if len(pts) >= 2:
        draw.line(pts, fill=color, width=width)
        _draw_arrow(draw, pts[-2], pts[-1], color=color, width=width, head_len=12.0)


def _draw_base_scene(
    world: World,
    draw_actions: bool = True,
    mask_component_ids: Tuple[str, ...] = (),
    hidden_component_ids: Tuple[str, ...] = (),
) -> Image.Image:
    cam = world.camera
    bg = _hex_to_rgb(cam.background_hex)
    img = Image.new("RGB", (cam.width_px, cam.height_px), color=bg)
    draw = ImageDraw.Draw(img)

    if cam.grid_visible:
        grid_color = (226, 232, 240) if sum(bg) > 380 else (51, 65, 85)
        step_mm = 20.0
        max_x_mm = cam.origin_x_mm + cam.width_px / cam.pixels_per_mm
        max_y_mm = cam.origin_y_mm + cam.height_px / cam.pixels_per_mm
        x_mm = math.ceil(cam.origin_x_mm / step_mm) * step_mm
        while x_mm <= max_x_mm:
            draw.line([world_to_px(x_mm, cam.origin_y_mm, cam), world_to_px(x_mm, max_y_mm, cam)], fill=grid_color, width=1)
            x_mm += step_mm
        y_mm = math.ceil(cam.origin_y_mm / step_mm) * step_mm
        while y_mm <= max_y_mm:
            draw.line([world_to_px(cam.origin_x_mm, y_mm, cam), world_to_px(max_x_mm, y_mm, cam)], fill=grid_color, width=1)
            y_mm += step_mm

    ordered = sorted(world.components, key=lambda c: (c.layer_z_min_mm, c.layer_z_max_mm, c.id))
    for comp in ordered:
        if comp.id in hidden_component_ids:
            continue
        pts = component_polygon_px(comp, cam)
        if not pts:
            continue
        if comp.id in mask_component_ids:
            bx0, by0, bx1, by1 = component_bbox_px(comp, cam)
            draw.rectangle([bx0 - 6, by0 - 6, bx1 + 6, by1 + 6], fill=(148, 163, 184), outline=(71, 85, 105), width=2)
            draw.text(((bx0 + bx1) / 2 - 22, (by0 + by1) / 2 - 6), "MASKED", fill=(15, 23, 42))
            continue

        fill = _hex_to_rgb(comp.style.fill_hex)
        stroke = _hex_to_rgb(comp.style.stroke_hex)
        draw.polygon(pts, fill=fill, outline=stroke)
        draw.line(pts + [pts[0]], fill=stroke, width=2)

        if comp.style.pattern == "hatch":
            bx0, by0, bx1, by1 = component_bbox_px(comp, cam)
            x = bx0 + 8
            while x < bx1 - 4:
                draw.line([(x, by0 + 4), (x, by1 - 4)], fill=stroke, width=1)
                x += 12

        bx0, by0, bx1, by1 = component_bbox_px(comp, cam)
        cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
        lum = 0.299 * fill[0] + 0.587 * fill[1] + 0.114 * fill[2]
        txt_color = (15, 23, 42) if lum > 140 else (248, 250, 252)
        draw.text((cx - min(len(comp.label) * 3.0, 40), cy - 6), comp.label, fill=txt_color)

    for f in world.fasteners:
        fx, fy = world_to_px(f.position.x, f.position.y, cam)
        r_px = max(5.0, f.radius_mm * cam.pixels_per_mm)
        draw.ellipse(
            [fx - r_px, fy - r_px, fx + r_px, fy + r_px],
            fill=(203, 213, 225) if f.released else (71, 85, 105),
            outline=(15, 23, 42),
            width=2,
        )
        draw.line([(fx - r_px * 0.6, fy), (fx + r_px * 0.6, fy)], fill=(248, 250, 252), width=2)
        draw.text((fx + r_px + 3, fy - 6), f.label, fill=(15, 23, 42))

    if draw_actions:
        arrow_color = (2, 132, 199)
        comp_map = world.component_map()
        for act in world.allowed_actions:
            if act.type == ActionType.TRANSLATE and act.component_id in comp_map:
                comp = comp_map[act.component_id]
                p0 = world_to_px(comp.pose.x, comp.pose.y, cam)
                p1 = world_to_px(comp.pose.x + act.dx_mm * 0.65, comp.pose.y + act.dy_mm * 0.65, cam)
                _draw_arrow(draw, p0, p1, color=arrow_color, width=4)
                if act.label:
                    draw.text((p1[0] + 6, p1[1] - 8), act.label, fill=arrow_color)
            elif act.type == ActionType.ROTATE and act.component_id in comp_map:
                comp = comp_map[act.component_id]
                px = act.pivot_x_mm if act.pivot_x_mm is not None else comp.pose.x
                py = act.pivot_y_mm if act.pivot_y_mm is not None else comp.pose.y
                arc_r = comp.shape.length_mm * 0.75 if isinstance(comp.shape, CapsuleShape) else 45.0
                _draw_rotation_arc(draw, (px, py), arc_r, act.start_angle_deg, act.sweep_angle_deg, world, arrow_color)
                p_px = world_to_px(px, py, cam)
                draw.ellipse([p_px[0] - 5, p_px[1] - 5, p_px[0] + 5, p_px[1] + 5], fill=arrow_color)

    sb_px = cam.scale_bar_mm * cam.pixels_per_mm
    sx0, sy0 = 24, cam.height_px - 24
    bar_color = (30, 41, 59) if sum(bg) > 380 else (226, 232, 240)
    draw.line([(sx0, sy0), (sx0 + sb_px, sy0)], fill=bar_color, width=3)
    draw.line([(sx0, sy0 - 5), (sx0, sy0 + 5)], fill=bar_color, width=2)
    draw.line([(sx0 + sb_px, sy0 - 5), (sx0 + sb_px, sy0 + 5)], fill=bar_color, width=2)
    draw.text((sx0, sy0 - 18), f"{int(cam.scale_bar_mm)} mm | clearance >= {world.constraints.clearance_mm:g} mm", fill=bar_color)
    return img


def _save_clean_png(img: Image.Image, out_path: Path) -> str:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    img.save(buf, format="PNG", pnginfo=PngImagePlugin.PngInfo(), optimize=False, compress_level=6)
    raw = buf.getvalue()
    out_path.write_bytes(raw)
    return sha256_bytes(raw)


def render_public_png(
    world: World,
    question: Optional[QuestionContract],
    out_path: Path,
    hidden_component_ids: Tuple[str, ...] = (),
) -> str:
    img = _draw_base_scene(world, draw_actions=True, hidden_component_ids=hidden_component_ids)
    return _save_clean_png(img, out_path)


def render_masked_critical_png(
    world: World,
    question: Optional[QuestionContract],
    mask_component_ids: Tuple[str, ...],
    out_path: Path,
) -> str:
    img = _draw_base_scene(world, draw_actions=True, mask_component_ids=mask_component_ids)
    return _save_clean_png(img, out_path)


def render_public_svg(world: World, question: Optional[QuestionContract], out_path: Path) -> str:
    cam = world.camera
    lines: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cam.width_px}" height="{cam.height_px}" viewBox="0 0 {cam.width_px} {cam.height_px}">',
        f'  <rect width="100%" height="100%" fill="{cam.background_hex}"/>',
    ]
    ordered = sorted(world.components, key=lambda c: (c.layer_z_min_mm, c.layer_z_max_mm, c.id))
    for comp in ordered:
        pts = component_polygon_px(comp, cam)
        if not pts:
            continue
        pts_str = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        lines.append(
            f'  <polygon id="{comp.id}" points="{pts_str}" fill="{comp.style.fill_hex}" stroke="{comp.style.stroke_hex}" stroke-width="2"/>'
        )
        bx0, by0, bx1, by1 = component_bbox_px(comp, cam)
        lines.append(
            f'  <text x="{0.5*(bx0+bx1):.1f}" y="{0.5*(by0+by1):.1f}" text-anchor="middle" font-family="monospace" font-size="12" fill="#0F172A">{comp.label}</text>'
        )
    lines.append("</svg>")
    svg_text = "\n".join(lines) + "\n"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg_text, encoding="utf-8")
    return sha256_bytes(svg_text.encode("utf-8"))


def render_id_mask(world: World) -> Tuple[Image.Image, Dict[str, int]]:
    cam = world.camera
    mask = Image.new("L", (cam.width_px, cam.height_px), color=0)
    draw = ImageDraw.Draw(mask)
    id_to_index: Dict[str, int] = {}
    ordered = sorted(world.components, key=lambda c: (c.layer_z_min_mm, c.layer_z_max_mm, c.id))
    for idx, comp in enumerate(ordered, start=1):
        if idx > 255:
            break
        id_to_index[comp.id] = idx
        pts = component_polygon_px(comp, cam)
        if pts:
            draw.polygon(pts, fill=idx)
    return mask, id_to_index


def render_proof_overlay_png(world: World, witness: PhysicalWitness, out_path: Path) -> str:
    img = _draw_base_scene(world, draw_actions=True)
    draw = ImageDraw.Draw(img)
    cam = world.camera
    comp_map = world.component_map()
    action = world.action_map().get(witness.action_id)
    verdict_color = (22, 163, 74) if witness.decision == SolverDecision.FEASIBLE else (220, 38, 38)

    if action and action.component_id in comp_map:
        mover = comp_map[action.component_id]
        if action.type == ActionType.TRANSLATE:
            end_pose = Pose(x=mover.pose.x + action.dx_mm, y=mover.pose.y + action.dy_mm, angle_deg=mover.pose.angle_deg)
            pts_end = component_polygon_px(mover, cam, pose_override=end_pose)
            if pts_end:
                draw.line(pts_end + [pts_end[0]], fill=verdict_color, width=3)
        if witness.witness_pose is not None:
            pts_w = component_polygon_px(mover, cam, pose_override=witness.witness_pose)
            if pts_w:
                draw.line(pts_w + [pts_w[0]], fill=(220, 38, 38), width=4)

    banner = f"EVALUATOR PROOF ONLY | {witness.decision.value} | margin={witness.signed_margin_mm} mm"
    if witness.obstacle_id:
        banner += f" | blocker={witness.obstacle_id}"
    draw.rectangle([0, 0, cam.width_px, 28], fill=verdict_color)
    draw.text((12, 7), banner, fill=(255, 255, 255))
    return _save_clean_png(img, out_path)
