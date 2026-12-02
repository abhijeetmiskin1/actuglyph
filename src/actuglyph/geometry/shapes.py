"""Shapely geometry conversion, LRU caching, and conservative broad-phase AABB helpers."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Tuple

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.base import BaseGeometry

from actuglyph.domain import (
    CapsuleShape,
    CircleShape,
    Component,
    Constraints,
    ContactPolicy,
    PolygonShape,
    Pose,
    RectShape,
    canonical_json,
)


def z_layers_overlap(a: Component, b: Component, eps: float = 1e-9) -> bool:
    """Return True if two components overlap in z-height intervals."""
    return (a.layer_z_min_mm < b.layer_z_max_mm - eps) and (b.layer_z_min_mm < a.layer_z_max_mm - eps)


def is_contact_allowed(a_id: str, b_id: str, constraints: Constraints) -> bool:
    if constraints.contact_policy == ContactPolicy.TOUCH_ALLOWED:
        return True
    if constraints.contact_policy == ContactPolicy.STRICT_EXCEPT_DECLARED:
        for rule in constraints.allowed_contacts:
            if rule.allowed_contact and {rule.component_a, rule.component_b} == {a_id, b_id}:
                return True
    return False


def component_aabb(component: Component, pose_override: Pose | None = None) -> Tuple[float, float, float, float]:
    """Conservative axis-aligned bounding box (minx, miny, maxx, maxy) in O(1) without Shapely."""
    pose = pose_override if pose_override is not None else component.pose
    shape = component.shape
    if isinstance(shape, RectShape):
        rad = math.radians(pose.angle_deg)
        c, s = abs(math.cos(rad)), abs(math.sin(rad))
        hw = 0.5 * (shape.width_mm * c + shape.height_mm * s)
        hh = 0.5 * (shape.width_mm * s + shape.height_mm * c)
        return (pose.x - hw, pose.y - hh, pose.x + hw, pose.y + hh)
    if isinstance(shape, CircleShape):
        r = shape.radius_mm
        return (pose.x - r, pose.y - r, pose.x + r, pose.y + r)
    if isinstance(shape, CapsuleShape):
        rad = math.radians(pose.angle_deg)
        ex = pose.x + shape.length_mm * math.cos(rad)
        ey = pose.y + shape.length_mm * math.sin(rad)
        r = shape.radius_mm
        return (min(pose.x, ex) - r, min(pose.y, ey) - r, max(pose.x, ex) + r, max(pose.y, ey) + r)
    if isinstance(shape, PolygonShape):
        rad = math.radians(pose.angle_deg)
        c, s = math.cos(rad), math.sin(rad)
        xs = [pose.x + p.x * c - p.y * s for p in shape.vertices_mm]
        ys = [pose.y + p.x * s + p.y * c for p in shape.vertices_mm]
        return (min(xs), min(ys), max(xs), max(ys))
    return (pose.x, pose.y, pose.x, pose.y)


def aabb_min_distance(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> float:
    """Conservative lower bound on Euclidean distance between two AABBs."""
    gx = max(0.0, b[0] - a[2], a[0] - b[2])
    gy = max(0.0, b[1] - a[3], a[1] - b[3])
    return math.hypot(gx, gy)


@lru_cache(maxsize=2048)
def _build_shapely_cached(kind: str, shape_key: str, x: float, y: float, angle_deg: float) -> Tuple[BaseGeometry | None, str]:
    import json

    sdata = json.loads(shape_key)
    if kind == "rect":
        hw = sdata["width_mm"] / 2.0
        hh = sdata["height_mm"] / 2.0
        poly = Polygon([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)])
        if angle_deg != 0.0:
            poly = affinity.rotate(poly, angle_deg, origin=(0.0, 0.0), use_radians=False)
        return affinity.translate(poly, xoff=x, yoff=y), ""

    if kind == "circle":
        return Point(x, y).buffer(sdata["radius_mm"], quad_segs=32), ""

    if kind == "polygon":
        pts = [(p["x"], p["y"]) for p in sdata["vertices_mm"]]
        poly = Polygon(pts)
        if not poly.is_valid or poly.area <= 1e-9:
            return None, "Invalid or degenerate polygon"
        if angle_deg != 0.0:
            poly = affinity.rotate(poly, angle_deg, origin=(0.0, 0.0), use_radians=False)
        return affinity.translate(poly, xoff=x, yoff=y), ""

    if kind == "capsule":
        rad = math.radians(angle_deg)
        ex = x + sdata["length_mm"] * math.cos(rad)
        ey = y + sdata["length_mm"] * math.sin(rad)
        seg = LineString([(x, y), (ex, ey)])
        return seg.buffer(sdata["radius_mm"], quad_segs=24), ""

    return None, f"Unsupported shape kind '{kind}'"


def shape_to_polygon(component: Component, pose_override: Pose | None = None) -> Tuple[BaseGeometry | None, str]:
    """Convert a domain Component at its Pose into a cached Shapely geometry."""
    pose = pose_override if pose_override is not None else component.pose
    geom, err = _build_shapely_cached(
        component.shape.kind.value if hasattr(component.shape.kind, "value") else str(component.shape.kind),
        canonical_json(component.shape),
        round(pose.x, 9),
        round(pose.y, 9),
        round(pose.angle_deg, 9),
    )
    if geom is None:
        return None, f"{err} on component '{component.id}'"
    return geom, ""


def bounding_radius_around_pivot(component: Component, pivot_x: float, pivot_y: float) -> float:
    shape = component.shape
    pose = component.pose
    if isinstance(shape, CapsuleShape):
        return math.hypot(pose.x - pivot_x, pose.y - pivot_y) + shape.length_mm + shape.radius_mm
    if isinstance(shape, CircleShape):
        return math.hypot(pose.x - pivot_x, pose.y - pivot_y) + shape.radius_mm
    if isinstance(shape, RectShape):
        return math.hypot(pose.x - pivot_x, pose.y - pivot_y) + math.hypot(shape.width_mm / 2.0, shape.height_mm / 2.0)
    if isinstance(shape, PolygonShape):
        poly, _ = shape_to_polygon(component)
        if poly is None:
            return 0.0
        return max(math.hypot(x - pivot_x, y - pivot_y) for x, y in poly.exterior.coords)
    return 0.0
