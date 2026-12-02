"""Canonical immutable physical world, task, witness, certificate, and evaluation models.

Coordinate conventions:
- Units: millimeters (mm) for all spatial coordinates and dimensions.
- Angles: degrees (deg) counter-clockwise (CCW) at external interfaces; radians internally.
- Poses: (x, y) refers to the geometric center for rect/circle, the pivot origin for capsule,
  and the local origin (0, 0) for polygon vertices.
- Projection: orthographic 2D top-down view (Y increases upward in world coordinates;
  renderer maps world +Y to screen -Y).
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

from actuglyph.domain.enums import (
    ActionType,
    AnswerType,
    ContactPolicy,
    DatasetSplit,
    MutationOperator,
    MutationRelation,
    PlanReplayStatus,
    ReasoningMechanism,
    ShapeKind,
    SolverDecision,
    TaskLifecycleStatus,
)
from actuglyph.domain.hashing import sha256_canonical


class FrozenModel(BaseModel):
    """Base immutable domain model."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class Point2D(FrozenModel):
    """2D point in millimeters."""

    x: float
    y: float


class Pose(FrozenModel):
    """Rigid-body planar pose in mm and CCW degrees."""

    x: float = 0.0
    y: float = 0.0
    angle_deg: float = 0.0


class RectShape(FrozenModel):
    """Axis-aligned (in local frame) rectangle centered at pose (x, y)."""

    kind: Literal[ShapeKind.RECT] = ShapeKind.RECT
    width_mm: float = Field(gt=0)
    height_mm: float = Field(gt=0)


class CircleShape(FrozenModel):
    """Circle centered at pose (x, y)."""

    kind: Literal[ShapeKind.CIRCLE] = ShapeKind.CIRCLE
    radius_mm: float = Field(gt=0)


class PolygonShape(FrozenModel):
    """Simple polygon defined by local-frame vertices in mm (CCW)."""

    kind: Literal[ShapeKind.POLYGON] = ShapeKind.POLYGON
    vertices_mm: tuple[Point2D, ...] = Field(min_length=3)


class CapsuleShape(FrozenModel):
    """Rigid radial capsule / wrench arm from local (0, 0) to (length_mm, 0) with half-width radius_mm."""

    kind: Literal[ShapeKind.CAPSULE] = ShapeKind.CAPSULE
    length_mm: float = Field(gt=0)
    radius_mm: float = Field(gt=0)


Geometry = Annotated[
    Union[RectShape, CircleShape, PolygonShape, CapsuleShape],
    Field(discriminator="kind"),
]


class ComponentStyle(FrozenModel):
    """Appearance-only visual metadata; excluded from physical geometry hashing."""

    fill_hex: str = "#64748B"
    stroke_hex: str = "#1E293B"
    pattern: Literal["solid", "hatch", "dots", "brushed"] = "solid"
    opacity: float = Field(default=1.0, ge=0.2, le=1.0)


class Component(FrozenModel):
    """A rigid mechanical component in the canonical physical world."""

    id: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=64)
    role: Literal[
        "target",
        "housing",
        "bracket",
        "obstacle",
        "tool",
        "fastener_body",
        "cover",
        "rail",
        "distractor",
    ] = "obstacle"
    shape: Geometry
    pose: Pose = Field(default_factory=Pose)
    movable: bool = False
    removable: bool = False
    layer_z_min_mm: float = 0.0
    layer_z_max_mm: float = 10.0
    style: ComponentStyle = Field(default_factory=ComponentStyle)
    is_distractor: bool = False


class ContactRule(FrozenModel):
    """Explicitly permitted contact between two component IDs."""

    component_a: str
    component_b: str
    allowed_contact: bool = True


class Fastener(FrozenModel):
    """Fastener securing one or more components."""

    id: str
    label: str
    position: Point2D
    radius_mm: float = Field(default=4.0, gt=0)
    released: bool = False
    secures_component_ids: tuple[str, ...] = ()
    access_corridor_id: str | None = None


class Attachment(FrozenModel):
    """Directed attachment constraint between parent and child components."""

    id: str
    parent_id: str
    child_id: str
    fastener_id: str | None = None
    active: bool = True


class ActionPrecondition(FrozenModel):
    """State preconditions required before executing an action."""

    required_released_fasteners: tuple[str, ...] = ()
    required_removed_components: tuple[str, ...] = ()


class ActionPrimitive(FrozenModel):
    """An explicitly declared, bounded physical action."""

    id: str = Field(min_length=1, max_length=64)
    type: ActionType
    label: str = ""
    component_id: str | None = None
    fastener_id: str | None = None
    # Translation parameters (mm)
    dx_mm: float = 0.0
    dy_mm: float = 0.0
    # Rotation parameters (pivot in world mm, start & sweep in CCW degrees; negative = CW)
    pivot_x_mm: float | None = None
    pivot_y_mm: float | None = None
    start_angle_deg: float = 0.0
    sweep_angle_deg: float = 0.0
    cost: float = Field(default=1.0, ge=0.0)
    precondition: ActionPrecondition = Field(default_factory=ActionPrecondition)


class ActionTransition(FrozenModel):
    """Deterministic state transition produced by an action."""

    action_id: str
    added_removed_components: tuple[str, ...] = ()
    added_released_fasteners: tuple[str, ...] = ()
    cost: float = 1.0


class Camera(FrozenModel):
    """Deterministic orthographic camera specification."""

    projection: Literal["orthographic"] = "orthographic"
    pixels_per_mm: float = Field(default=3.0, gt=0)
    width_px: int = Field(default=960, ge=256, le=2048)
    height_px: int = Field(default=720, ge=256, le=2048)
    origin_x_mm: float = 0.0
    origin_y_mm: float = 0.0
    background_hex: str = "#F8FAFC"
    grid_visible: bool = True
    scale_bar_mm: float = 50.0


class Constraints(FrozenModel):
    """Physical collision, clearance, and numerical tolerance rules."""

    clearance_mm: float = Field(default=2.0, ge=0.0)
    tolerance_mm: float = Field(default=0.05, gt=0.0)
    rotation_allowed: bool = False
    contact_policy: ContactPolicy = ContactPolicy.STRICT_EXCEPT_DECLARED
    allowed_contacts: tuple[ContactRule, ...] = ()


class World(FrozenModel):
    """Canonical physical world driving solving, verification, rendering, and replay."""

    schema_version: str = "1.0.0"
    world_id: str
    seed: int
    template: str
    mechanism: ReasoningMechanism
    units: Literal["mm"] = "mm"
    components: tuple[Component, ...]
    fasteners: tuple[Fastener, ...] = ()
    attachments: tuple[Attachment, ...] = ()
    allowed_actions: tuple[ActionPrimitive, ...] = ()
    constraints: Constraints = Field(default_factory=Constraints)
    camera: Camera = Field(default_factory=Camera)
    goal_action_id: str | None = None
    goal_component_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("components")
    @classmethod
    def _unique_component_ids(cls, value: tuple[Component, ...]) -> tuple[Component, ...]:
        ids = [c.id for c in value]
        if len(ids) != len(set(ids)):
            raise ValueError("Component IDs must be unique within a World")
        return value

    def canonical_hash(self) -> str:
        """Full content hash including appearance and camera."""
        return sha256_canonical(self)

    def geometry_hash(self) -> str:
        """Physics-only hash excluding component styles, camera background, and world_id."""
        physical_payload = {
            "schema_version": self.schema_version,
            "template": self.template,
            "mechanism": self.mechanism.value,
            "units": self.units,
            "components": [
                {
                    "id": c.id,
                    "role": c.role,
                    "shape": c.shape.model_dump(mode="json"),
                    "pose": c.pose.model_dump(mode="json"),
                    "movable": c.movable,
                    "removable": c.removable,
                    "layer_z_min_mm": c.layer_z_min_mm,
                    "layer_z_max_mm": c.layer_z_max_mm,
                    "is_distractor": c.is_distractor,
                }
                for c in self.components
                if not c.is_distractor
            ],
            "fasteners": [f.model_dump(mode="json") for f in self.fasteners],
            "attachments": [a.model_dump(mode="json") for a in self.attachments],
            "allowed_actions": [a.model_dump(mode="json") for a in self.allowed_actions],
            "constraints": self.constraints.model_dump(mode="json"),
            "goal_action_id": self.goal_action_id,
            "goal_component_id": self.goal_component_id,
        }
        return sha256_canonical(physical_payload)

    def component_map(self) -> dict[str, Component]:
        return {c.id: c for c in self.components}

    def action_map(self) -> dict[str, ActionPrimitive]:
        return {a.id: a for a in self.allowed_actions}


class AnswerOption(FrozenModel):
    """Single answer option in a multiple-choice or binary question."""

    id: str
    text: str
    action_id: str | None = None


class QuestionContract(FrozenModel):
    """Public question specification."""

    question_id: str
    mechanism: ReasoningMechanism
    prompt_text: str
    answer_type: AnswerType
    options: tuple[AnswerOption, ...] = ()
    required_evidence_ids: tuple[str, ...] = ()

    def canonical_hash(self) -> str:
        return sha256_canonical(self)


class AnswerContract(FrozenModel):
    """Private ground-truth answer specification."""

    reference_answer: str
    valid_answers: tuple[str, ...] = ()
    explanation: str = ""
    signed_margin_mm: float | None = None


class ClearInterval(FrozenModel):
    """Certified collision-free parameter interval [t_start, t_end] or [theta_start_deg, theta_end_deg]."""

    start: float
    end: float
    min_distance_mm: float
    displacement_bound_mm: float = 0.0
    certified_clearance_mm: float = 0.0


class PhysicalWitness(FrozenModel):
    """Machine-checkable geometric witness for a feasible or blocked motion."""

    witness_type: Literal[
        "clear_translation",
        "blocked_translation",
        "clear_rotation",
        "blocked_rotation",
        "valid_plan",
        "unreachable_plan",
        "unknown",
    ]
    action_id: str
    decision: SolverDecision
    obstacle_id: str | None = None
    collision_parameter: float | None = None
    collision_interval: tuple[float, float] | None = None
    witness_pose: Pose | None = None
    min_clearance_mm: float | None = None
    signed_margin_mm: float | None = None
    contact_rule_applied: str = ""
    clear_intervals: tuple[ClearInterval, ...] = ()
    checked_obstacles: tuple[str, ...] = ()
    plan_action_ids: tuple[str, ...] = ()
    notes: str = ""


class ProofCertificate(FrozenModel):
    """Compact proof-carrying task certificate independently checked by verifier."""

    certificate_version: str = "1.0.0"
    scene_hash: str
    question_hash: str
    reference_answer: str
    proof_type: str
    motion_assumptions: dict[str, Any] = Field(default_factory=dict)
    checked_obstacles: tuple[str, ...] = ()
    collision_witness: PhysicalWitness | None = None
    clear_interval_partition: tuple[ClearInterval, ...] = ()
    applicable_tolerances: dict[str, float] = Field(default_factory=dict)
    verification_method: str
    checker_version: str = "1.0.0"
    certificate_hash: str = ""

    def compute_hash(self) -> str:
        payload = self.model_dump(mode="json")
        payload.pop("certificate_hash", None)
        return sha256_canonical(payload)

    def with_hash(self) -> ProofCertificate:
        return self.model_copy(update={"certificate_hash": self.compute_hash()})


class ValidationResult(FrozenModel):
    """Result returned by a solver, verifier, or certificate checker."""

    checker_name: str
    checker_version: str = "1.0.0"
    decision: SolverDecision
    passed: bool
    witness: PhysicalWitness | None = None
    reason: str = ""
    details: dict[str, Any] = Field(default_factory=dict)


class VisualValidationResult(FrozenModel):
    """Result returned by VisionGuard / EvidenceLock."""

    passed: bool
    pixels_per_mm: float
    critical_edge_separation_px: float | None = None
    min_component_area_px: int = 0
    occlusion_fraction: float = 0.0
    rasterization_uncertainty_mm: float = 0.0
    perceptual_margin_ok: bool = True
    labels_valid: bool = True
    contrast_ok: bool = True
    cropping_ok: bool = True
    leakage_free: bool = True
    rejection_reasons: tuple[str, ...] = ()
    component_pixel_counts: dict[str, int] = Field(default_factory=dict)


class MutationRecord(FrozenModel):
    """Auditable record of a physical or appearance mutation."""

    operator: MutationOperator
    parent_scene_hash: str
    child_scene_hash: str
    changed_fields: tuple[str, ...] = ()
    preserved_fields: tuple[str, ...] = ()
    expected_relation: MutationRelation
    verified_relation: MutationRelation = MutationRelation.UNKNOWN
    physical_witness: PhysicalWitness | None = None
    visual_validation: VisualValidationResult | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class PublicTaskRecord(FrozenModel):
    """Model-facing public payload. MUST NEVER contain ground truth or private witnesses."""

    task_id: str
    image_relpath: str
    question: str
    answer_type: AnswerType
    options: tuple[AnswerOption, ...] = ()
    mechanism: ReasoningMechanism
    image_sha256: str


class PrivateTaskRecord(FrozenModel):
    """Evaluator-only private record containing ground truth, world, witness, and certificate."""

    task_id: str
    family_id: str
    dataset_split: DatasetSplit
    cell_label: str = "base"
    reference_answer: str
    valid_answers: tuple[str, ...] = ()
    world_id: str
    scene_sha256: str
    geometry_sha256: str
    question_sha256: str
    image_sha256: str
    signed_margin_mm: float | None = None
    lifecycle_status: TaskLifecycleStatus = TaskLifecycleStatus.DRAFT
    primary_validation: ValidationResult | None = None
    independent_validation: ValidationResult | None = None
    certificate: ProofCertificate | None = None
    visual_validation: VisualValidationResult | None = None
    mutation: MutationRecord | None = None
    world: World | None = None
    provenance: dict[str, Any] = Field(default_factory=dict)


class TaskFamily(FrozenModel):
    """A verified factorial or structured family of related tasks."""

    family_id: str
    template: str
    mechanism: ReasoningMechanism
    dataset_split: DatasetSplit
    seed: int
    member_task_ids: tuple[str, ...]
    physical_flip_pairs: tuple[tuple[str, str], ...] = ()
    appearance_invariant_pairs: tuple[tuple[str, str], ...] = ()
    verified: bool = False
    rejection_reasons: tuple[str, ...] = ()


class DatasetManifest(FrozenModel):
    """Immutable dataset manifest for reproduction and verification."""

    manifest_version: str = "1.0.0"
    dataset_id: str
    generator_version: str
    created_at_utc: str
    master_seed: int
    split_counts: dict[str, int] = Field(default_factory=dict)
    mechanism_counts: dict[str, int] = Field(default_factory=dict)
    total_candidates: int = 0
    accepted_tasks: int = 0
    rejected_tasks: int = 0
    rejection_summary: dict[str, int] = Field(default_factory=dict)
    family_ids: tuple[str, ...] = ()
    task_ids: tuple[str, ...] = ()
    public_checksums: dict[str, str] = Field(default_factory=dict)
    private_checksums: dict[str, str] = Field(default_factory=dict)
    manifest_sha256: str = ""


class EvaluationRecord(FrozenModel):
    """Immutable record of a single model evaluation request."""

    run_id: str
    task_id: str
    family_id: str
    dataset_hash: str
    task_hash: str
    image_hash: str
    prompt_hash: str
    provider: str
    model_id: str
    model_version: str = ""
    is_mock: bool = False
    control_mode: Literal["standard", "text_only", "swapped_image", "masked_critical"] = "standard"
    timestamp_utc: str
    raw_response: str = ""
    parsed_answer: str | None = None
    reference_answer: str
    is_correct: bool = False
    parse_error: bool = False
    transport_error: bool = False
    failure_reason: str = ""
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    plan_replay_status: PlanReplayStatus | None = None
    request_config: dict[str, Any] = Field(default_factory=dict)


class DiagnosticRecord(FrozenModel):
    """Record of CounterForge reduction or FaultTrace controlled diagnostic probe."""

    diagnostic_id: str
    kind: Literal["counterforge_reduction", "faulttrace_probe"]
    source_task_id: str
    model_id: str
    is_mock: bool = False
    timestamp_utc: str
    repeatable_failure_confirmed: bool = False
    repeat_outcomes: tuple[bool, ...] = ()
    original_complexity: tuple[int, int, int, int] = (0, 0, 0, 0)
    reduced_complexity: tuple[int, int, int, int] | None = None
    reduced_task_id: str | None = None
    reduction_steps: tuple[dict[str, Any], ...] = ()
    interventions: tuple[dict[str, Any], ...] = ()
    behavioral_profile: tuple[str, ...] = ()
    requests_consumed: int = 0


class CurriculumRecord(FrozenModel):
    """Record of SkillForge failure-targeted curriculum generation."""

    curriculum_id: str
    source_task_id: str
    target_mechanism: ReasoningMechanism
    observed_weakness: str
    generated_task_ids: tuple[str, ...] = ()
    accepted_count: int = 0
    rejected_count: int = 0
    levels: tuple[dict[str, Any], ...] = ()
    created_at_utc: str
