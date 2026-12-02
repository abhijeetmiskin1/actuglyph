"""Deterministic world-mm to image-px orthographic projection."""

from __future__ import annotations

import math
from typing import List, Tuple

from actuglyph.domain import Camera, CapsuleShape, CircleShape, Component, PolygonShape, Pose, RectShape


def world_to_px(x_mm: float, y_mm: float, camera: Camera) -> Tuple[float, float]:
    px_x = (x_mm - camera.origin_x_mm) * camera.pixels_per_mm
    px_y = camera.height_px - (y_mm - camera.origin_y_mm) * camera.pixels_per_mm
    return (px_x, px_y)


def component_polygon_px(component: Component, camera: Camera, pose_override: Pose | None = None) -> List[Tuple[float, float]]:
    pose = pose_override if pose_override is not None else component.pose
    shape = component.shape
    rad = math.radians(pose.angle_deg)
    c, s = math.cos(rad), math.sin(rad)

    def xform(lx: float, ly: float) -> Tuple[float, float]:
        return world_to_px(pose.x + lx * c - ly * s, pose.y + lx * s + ly * c, camera)

    if isinstance(shape, RectShape):
        hw, hh = shape.width_mm / 2.0, shape.height_mm / 2.0
        return [xform(-hw, -hh), xform(hw, -hh), xform(hw, hh), xform(-hw, hh)]
    if isinstance(shape, CircleShape):
        n = 36
        return [
            world_to_px(
                pose.x + shape.radius_mm * math.cos(2.0 * math.pi * i / n),
                pose.y + shape.radius_mm * math.sin(2.0 * math.pi * i / n),
                camera,
            )
            for i in range(n)
        ]
    if isinstance(shape, PolygonShape):
        return [xform(p.x, p.y) for p in shape.vertices_mm]
    if isinstance(shape, CapsuleShape):
        pts: List[Tuple[float, float]] = []
        r, L, steps = shape.radius_mm, shape.length_mm, 12
        for i in range(steps + 1):
            a = -math.pi / 2.0 + math.pi * i / steps
            pts.append(xform(L + r * math.cos(a), r * math.sin(a)))
        for i in range(steps + 1):
            a = math.pi / 2.0 + math.pi * i / steps
            pts.append(xform(r * math.cos(a), r * math.sin(a)))
        return pts
    return []


def component_bbox_px(component: Component, camera: Camera) -> Tuple[float, float, float, float]:
    pts = component_polygon_px(component, camera)
    if not pts:
        return (0.0, 0.0, 0.0, 0.0)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))
