"""Centralized coordinate projection & canonical World -> TwinScene builder (Directive 09 Section 4.2)."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from actuglyph import __version__
from actuglyph.domain import (
    CapsuleShape,
    CircleShape,
    PolygonShape,
    RectShape,
    SolverDecision,
    ValidationResult,
    World,
)
from actuglyph.twin.contracts import (
    GeometryCertificationClass,
    MeasurementClass,
    TwinAttachment,
    TwinCameraPreset,
    TwinComponent,
    TwinCoordinateSystem,
    TwinMeasurement,
    TwinScene,
)


def backend_to_viewer(x_mm: float, y_mm: float, z_mm: float) -> Tuple[float, float, float]:
    """Single centralized coordinate conversion: (x, y, z)_backend -> (X=x, Y=z, Z=-y)_viewer."""
    return (round(float(x_mm), 4), round(float(z_mm), 4), round(-float(y_mm), 4))


def viewer_to_backend(vx: float, vy: float, vz: float) -> Tuple[float, float, float]:
    """Exact inverse of backend_to_viewer."""
    return (round(float(vx), 4), round(-float(vz), 4), round(float(vy), 4))


def _material_hint_for_role(role: str, viewer_role: str) -> str:
    if viewer_role == "public_blind":
        return "neutral_matte"
    return {
        "target": "anodized_blue",
        "tool": "champagne_gold",
        "bracket": "brushed_steel",
        "housing": "graphite_slate",
        "obstacle": "dark_titanium",
    }.get(role, "neutral_silver")


def _shape_params(shape: Any) -> Tuple[str, Dict[str, Any]]:
    if isinstance(shape, RectShape):
        return ("rect", {"width_mm": shape.width_mm, "height_mm": shape.height_mm})
    if isinstance(shape, CircleShape):
        return ("circle", {"radius_mm": shape.radius_mm})
    if isinstance(shape, CapsuleShape):
        return ("capsule", {"length_mm": shape.length_mm, "radius_mm": shape.radius_mm})
    if isinstance(shape, PolygonShape):
        return ("polygon", {"vertices": [[p.x, p.y] for p in shape.vertices]})
    return ("rect", {"width_mm": 20.0, "height_mm": 20.0})


def world_to_twin_scene(
    world: World,
    scene_revision: int = 1,
    primary_result: Optional[ValidationResult] = None,
    independent_result: Optional[ValidationResult] = None,
    agreed: Optional[bool] = None,
    reference_answer: Optional[str] = None,
    viewer_role: str = "evaluator",
) -> TwinScene:
    """Project an authoritative canonical World into a versioned 3D TwinScene manifest."""
    att_by_comp: Dict[str, List[str]] = {}
    twin_atts: List[TwinAttachment] = []
    for a in world.attachments:
        att_by_comp.setdefault(a.parent_id, []).append(a.id)
        att_by_comp.setdefault(a.child_id, []).append(a.id)
        twin_atts.append(
            TwinAttachment(
                attachment_id=a.id,
                parent_id=a.parent_id,
                child_id=a.child_id,
                fastener_id=a.fastener_id,
                active=a.active,
            )
        )

    xs = [c.pose.x for c in world.components] or [160.0]
    ys = [c.pose.y for c in world.components] or [120.0]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)

    # Determine whether world uses explicit multi-layer z intervals
    z_spans = {(c.layer_z_min_mm, c.layer_z_max_mm) for c in world.components}
    is_layered = len(z_spans) > 1

    twin_comps: List[TwinComponent] = []
    for idx, c in enumerate(world.components):
        gtype, gparams = _shape_params(c.shape)
        z_lo, z_hi = float(c.layer_z_min_mm), float(c.layer_z_max_mm)
        if z_hi <= z_lo:
            z_lo, z_hi = 0.0, 12.0
            cert_cls = GeometryCertificationClass.ILLUSTRATIVE_EXTRUSION
        elif is_layered:
            cert_cls = GeometryCertificationClass.CERTIFIED_LAYERED_GEOMETRY
        else:
            cert_cls = GeometryCertificationClass.ILLUSTRATIVE_EXTRUSION

        z_mid = 0.5 * (z_lo + z_hi)
        vpos = backend_to_viewer(c.pose.x, c.pose.y, z_mid)

        # Deterministic exploded-view offset (explanatory visualization only; never mutates World)
        dx = c.pose.x - cx
        dy = c.pose.y - cy
        dist = math.hypot(dx, dy) or 1.0
        exp_x = round((dx / dist) * 28.0, 2)
        exp_z = round((-dy / dist) * 28.0, 2)
        exp_y = round((idx % 4) * 14.0 + (22.0 if c.role in ("bracket", "tool") else 0.0), 2)

        supported_ops: List[str] = []
        if c.role in ("housing", "obstacle", "bracket"):
            supported_ops.append("shift_blocker")
        if c.role == "tool":
            supported_ops.append("change_tool_dimensions")

        twin_comps.append(
            TwinComponent(
                component_id=c.id,
                label=c.label,
                role=c.role,
                geometry_type=gtype,
                geometry_parameters=gparams,
                position_mm=vpos,
                backend_pose=(c.pose.x, c.pose.y, c.pose.angle_deg),
                orientation_deg=c.pose.angle_deg,
                height_interval_mm=(z_lo, z_hi),
                certification_class=cert_cls,
                material_hint=_material_hint_for_role(c.role, viewer_role),
                movable=c.movable,
                removable=c.removable,
                supported_transformations=tuple(supported_ops),
                attachment_ids=tuple(att_by_comp.get(c.id, ())),
                exploded_offset_mm=(exp_x, exp_y, exp_z),
            )
        )

    center_v = backend_to_viewer(cx, cy, 8.0)
    presets = (
        TwinCameraPreset(name="isometric", projection="perspective", yaw_deg=35.0, pitch_deg=36.0, distance_mm=340.0, target_mm=center_v),
        TwinCameraPreset(name="top", projection="orthographic", yaw_deg=0.0, pitch_deg=89.0, distance_mm=340.0, target_mm=center_v),
        TwinCameraPreset(name="front", projection="orthographic", yaw_deg=0.0, pitch_deg=8.0, distance_mm=340.0, target_mm=center_v),
        TwinCameraPreset(name="rear", projection="orthographic", yaw_deg=180.0, pitch_deg=8.0, distance_mm=340.0, target_mm=center_v),
        TwinCameraPreset(name="left", projection="orthographic", yaw_deg=-90.0, pitch_deg=8.0, distance_mm=340.0, target_mm=center_v),
        TwinCameraPreset(name="right", projection="orthographic", yaw_deg=90.0, pitch_deg=8.0, distance_mm=340.0, target_mm=center_v),
    )

    # Strict role-based isolation: public_blind never receives reference answers or solver verdicts
    ver_status = "VERIFIED" if agreed else ("UNKNOWN" if agreed is None else "REJECTED")
    ver_summary: Dict[str, Any] = {}
    if viewer_role == "evaluator":
        ver_summary = {
            "agreed": agreed,
            "reference_answer": reference_answer,
            "primary_decision": primary_result.decision.value if primary_result else None,
            "independent_decision": independent_result.decision.value if independent_result else None,
            "signed_margin_mm": independent_result.witness.signed_margin_mm if (independent_result and independent_result.witness) else None,
        }

    return TwinScene(
        scene_id=world.world_id,
        world_hash=world.canonical_hash(),
        geometry_hash=world.geometry_hash(),
        scene_revision=scene_revision,
        template=world.template,
        mechanism=world.mechanism.value,
        viewer_role=viewer_role,
        coordinate_system=TwinCoordinateSystem(),
        bounds_mm={
            "x": (round(min(xs) - 60.0, 2), round(max(xs) + 60.0, 2)),
            "y": (0.0, 40.0),
            "z": (round(-max(ys) - 60.0, 2), round(-min(ys) + 60.0, 2)),
        },
        components=tuple(twin_comps),
        attachments=tuple(twin_atts),
        constraints={
            "clearance_mm": world.constraints.clearance_mm,
            "tolerance_mm": world.constraints.tolerance_mm,
            "contact_policy": world.constraints.contact_policy.value,
            "rotation_allowed": world.constraints.rotation_allowed,
        },
        permitted_actions=tuple(
            {
                "id": a.id,
                "type": a.type.value,
                "label": a.label,
                "component_id": a.component_id,
                "dx_mm": a.dx_mm,
                "dy_mm": a.dy_mm,
                "start_angle_deg": a.start_angle_deg,
                "sweep_angle_deg": a.sweep_angle_deg,
            }
            for a in world.allowed_actions
        ),
        camera_presets=presets,
        verification_status=ver_status,
        verification_summary=ver_summary,
        artifact_provenance={"actuglyph_version": __version__, "seed": world.seed, "template": world.template},
    )


def measure_canonical_components(world: World, comp_a_id: str, comp_b_id: Optional[str] = None) -> TwinMeasurement:
    """Compute canonical physical dimensions and pairwise center/layer distances directly from World."""
    cmap = world.component_map()
    if comp_a_id not in cmap:
        raise ValueError(f"Unknown component '{comp_a_id}'")
    ca = cmap[comp_a_id]
    dims: Dict[str, float] = {"layer_thickness_mm": round(ca.layer_z_max_mm - ca.layer_z_min_mm, 4)}
    if isinstance(ca.shape, RectShape):
        dims["width_mm"] = ca.shape.width_mm
        dims["height_mm"] = ca.shape.height_mm
    elif isinstance(ca.shape, CircleShape):
        dims["diameter_mm"] = round(2.0 * ca.shape.radius_mm, 4)
        dims["radius_mm"] = ca.shape.radius_mm
    elif isinstance(ca.shape, CapsuleShape):
        dims["length_mm"] = ca.shape.length_mm
        dims["radius_mm"] = ca.shape.radius_mm

    if not comp_b_id:
        return TwinMeasurement(
            measurement_class=MeasurementClass.CANONICAL_PHYSICAL_MEASUREMENT,
            component_a=comp_a_id,
            dimensions_a=dims,
            note="Canonical component dimensions from authoritative World specification.",
        )

    if comp_b_id not in cmap:
        raise ValueError(f"Unknown component '{comp_b_id}'")
    cb = cmap[comp_b_id]
    cdist = round(math.hypot(ca.pose.x - cb.pose.x, ca.pose.y - cb.pose.y), 4)
    z_gap = max(0.0, max(ca.layer_z_min_mm - cb.layer_z_max_mm, cb.layer_z_min_mm - ca.layer_z_max_mm))

    # Exact AABB edge gap when both are axis-aligned rects
    edge_gap: Optional[float] = None
    if isinstance(ca.shape, RectShape) and isinstance(cb.shape, RectShape) and abs(ca.pose.angle_deg) < 1e-6 and abs(cb.pose.angle_deg) < 1e-6:
        gx = max(0.0, abs(ca.pose.x - cb.pose.x) - 0.5 * (ca.shape.width_mm + cb.shape.width_mm))
        gy = max(0.0, abs(ca.pose.y - cb.pose.y) - 0.5 * (ca.shape.height_mm + cb.shape.height_mm))
        edge_gap = round(math.hypot(gx, gy), 4)

    return TwinMeasurement(
        measurement_class=MeasurementClass.CANONICAL_PHYSICAL_MEASUREMENT,
        component_a=comp_a_id,
        component_b=comp_b_id,
        dimensions_a=dims,
        center_distance_mm=cdist,
        planar_edge_gap_mm=edge_gap,
        vertical_layer_gap_mm=round(z_gap, 4),
        note="Canonical Euclidean center distance and axis-aligned planar/layer gap from authoritative World.",
    )
