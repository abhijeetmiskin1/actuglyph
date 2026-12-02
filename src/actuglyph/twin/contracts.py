"""Canonical 3D Digital Twin data contracts (Directive 09 Section 4).

Preserves the existing canonical physical World as the single authoritative source of truth.
Clearly distinguishes certified planar/layered geometry from illustrative 3D extrusion.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field


class GeometryCertificationClass(str, Enum):
    CERTIFIED_GEOMETRY = "CERTIFIED_GEOMETRY"
    CERTIFIED_LAYERED_GEOMETRY = "CERTIFIED_LAYERED_GEOMETRY"
    ILLUSTRATIVE_EXTRUSION = "ILLUSTRATIVE_EXTRUSION"
    UNSUPPORTED_3D_PHYSICS = "UNSUPPORTED_3D_PHYSICS"


class MeasurementClass(str, Enum):
    CANONICAL_PHYSICAL_MEASUREMENT = "CANONICAL_PHYSICAL_MEASUREMENT"
    VIEWER_GEOMETRIC_MEASUREMENT = "VIEWER_GEOMETRIC_MEASUREMENT"
    ILLUSTRATIVE_DIMENSION = "ILLUSTRATIVE_DIMENSION"


class TwinCoordinateSystem(BaseModel):
    """Explicit right-handed coordinate mapping from backend (x_mm, y_mm, z_mm) to 3D viewer (X, Y, Z).

    Mapping invariant (centralized in projection.py):
        viewer_X = backend_x_mm
        viewer_Y = backend_z_mm   (vertical up axis)
        viewer_Z = -backend_y_mm  (depth; preserves right-handedness so +angle_deg is CCW in top view)
    """

    model_config = ConfigDict(frozen=True)

    handedness: str = "right_handed"
    unit: str = "mm"
    up_axis: str = "+Y"
    backend_to_viewer_rule: str = "(x, y, z) -> (X=x, Y=z, Z=-y)"
    rotation_convention: str = "CCW around +Y (top-down view)"


class TwinComponent(BaseModel):
    model_config = ConfigDict(frozen=True)

    component_id: str
    label: str
    role: str
    geometry_type: str  # rect | circle | capsule | polygon
    geometry_parameters: Dict[str, Any]
    position_mm: Tuple[float, float, float]  # (X, Y_mid, Z) in viewer coordinates
    backend_pose: Tuple[float, float, float]  # (x_mm, y_mm, angle_deg)
    orientation_deg: float
    height_interval_mm: Tuple[float, float]  # (z_min, z_max)
    certification_class: GeometryCertificationClass
    material_hint: str
    movable: bool
    removable: bool = False
    supported_transformations: Tuple[str, ...] = ()
    attachment_ids: Tuple[str, ...] = ()
    exploded_offset_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0)


class TwinAttachment(BaseModel):
    model_config = ConfigDict(frozen=True)

    attachment_id: str
    parent_id: str
    child_id: str
    fastener_id: Optional[str] = None
    active: bool = True


class TwinCameraPreset(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    projection: str = "perspective"  # perspective | orthographic
    yaw_deg: float
    pitch_deg: float
    distance_mm: float
    target_mm: Tuple[float, float, float]


class TwinMotionKeyframe(BaseModel):
    model_config = ConfigDict(frozen=True)

    t: float
    component_id: str
    position_mm: Tuple[float, float, float]
    orientation_deg: float


class TwinMotionTrace(BaseModel):
    model_config = ConfigDict(frozen=True)

    action_id: str
    action_type: str
    component_id: str
    decision: str
    event_type: str = "UNKNOWN"
    blocked_at_t: Optional[float] = None
    obstacle_id: Optional[str] = None
    pivot_mm: Optional[Tuple[float, float, float]] = None
    start_angle_deg: float = 0.0
    sweep_angle_deg: float = 0.0
    dx_mm: float = 0.0
    dy_mm: float = 0.0
    signed_margin_mm: Optional[float] = None
    witness_note: str = ""
    events: Tuple[Dict[str, Any], ...] = ()
    keyframes: Tuple[TwinMotionKeyframe, ...] = ()


class TwinScene(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: str = "1.2.0"
    scene_id: str
    world_hash: str
    geometry_hash: str
    scene_revision: int = 1
    template: str
    mechanism: str
    viewer_role: str = "evaluator"  # evaluator | public_blind
    coordinate_system: TwinCoordinateSystem = Field(default_factory=TwinCoordinateSystem)
    bounds_mm: Dict[str, Tuple[float, float]]
    components: Tuple[TwinComponent, ...]
    attachments: Tuple[TwinAttachment, ...] = ()
    constraints: Dict[str, Any] = Field(default_factory=dict)
    permitted_actions: Tuple[Dict[str, Any], ...] = ()
    camera_presets: Tuple[TwinCameraPreset, ...] = ()
    verification_status: str = "VERIFIED"  # VERIFIED | DRAFT | VALIDATING | REJECTED | UNKNOWN
    verification_summary: Dict[str, Any] = Field(default_factory=dict)
    artifact_provenance: Dict[str, Any] = Field(default_factory=dict)


class TwinMeasurement(BaseModel):
    model_config = ConfigDict(frozen=True)

    measurement_class: MeasurementClass
    unit: str = "mm"
    component_a: str
    component_b: Optional[str] = None
    dimensions_a: Dict[str, float] = Field(default_factory=dict)
    center_distance_mm: Optional[float] = None
    planar_edge_gap_mm: Optional[float] = None
    vertical_layer_gap_mm: Optional[float] = None
    note: str = ""
