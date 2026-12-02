"""Canonical immutable v0.3.0 domain contracts for ActuGlyph.

Coordinate conventions:
- Units: millimeters (mm) for all spatial coordinates and dimensions.
- Angles: degrees (deg) counter-clockwise (CCW) at external interfaces; radians internally.
- Poses: (x, y) refers to geometric center for rect/circle, pivot origin for capsule,
  and local origin (0, 0) for polygon vertices.
- Clearance: Euclidean surface-to-surface distance >= clearance_mm (strictly distinguished from
  numerical tolerance_mm).
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

from actuglyph.domain.enums import (
    ActionType,
    AnswerType,
    ContactPolicy,
    DatasetSplit,
    MonotonicityKind,
    MutationOperator,
    MutationRelation,
    OptimalityStatus,
    PlanReplayStatus,
    ReasoningMechanism,
    ShapeKind,
    SolverDecision,
    TaskLifecycleStatus,
)
from actuglyph.domain.hashing import sha256_canonical, to_jsonable


class FrozenModel(BaseModel):
    """Base immutable domain model (Pydantic v2)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)

    def with_updates(self, **updates: Any):
        return self.model_copy(update=updates)


class Point2D(FrozenModel):
    x: float
    y: float


class Pose(FrozenModel):
    x: float = 0.0
    y: float = 0.0
    angle_deg: float = 0.0


class RectShape(FrozenModel):
    kind: Literal[ShapeKind.RECT] = ShapeKind.RECT
    width_mm: float = Field(gt=0)
    height_mm: float = Field(gt=0)


class CircleShape(FrozenModel):
    kind: Literal[ShapeKind.CIRCLE] = ShapeKind.CIRCLE
    radius_mm: float = Field(gt=0)


class PolygonShape(FrozenModel):
    kind: Literal[ShapeKind.POLYGON] = ShapeKind.POLYGON
    vertices_mm: tuple[Point2D, ...] = Field(min_length=3)


class CapsuleShape(FrozenModel):
    kind: Literal[ShapeKind.CAPSULE] = ShapeKind.CAPSULE
    length_mm: float = Field(gt=0)
    radius_mm: float = Field(gt=0)


Geometry = Annotated[
    Union[RectShape, CircleShape, PolygonShape, CapsuleShape],
    Field(discriminator="kind"),
]


class ComponentStyle(FrozenModel):
    fill_hex: str = "#64748B"
    stroke_hex: str = "#1E293B"
    pattern: Literal["solid", "hatch", "dots", "brushed"] = "solid"
    opacity: float = Field(default=1.0, ge=0.2, le=1.0)


class Component(FrozenModel):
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
    component_a: str
    component_b: str
    allowed_contact: bool = True


class Fastener(FrozenModel):
    id: str
    label: str
    position: Point2D
    radius_mm: float = Field(default=4.0, gt=0)
    released: bool = False
    secures_component_ids: tuple[str, ...] = ()
    access_corridor_id: str | None = None


class Attachment(FrozenModel):
    id: str
    parent_id: str
    child_id: str
    fastener_id: str | None = None
    active: bool = True


class ActionPrecondition(FrozenModel):
    required_released_fasteners: tuple[str, ...] = ()
    required_removed_components: tuple[str, ...] = ()


class ActionPrimitive(FrozenModel):
    id: str = Field(min_length=1, max_length=64)
    type: ActionType
    label: str = ""
    component_id: str | None = None
    fastener_id: str | None = None
    dx_mm: float = 0.0
    dy_mm: float = 0.0
    pivot_x_mm: float | None = None
    pivot_y_mm: float | None = None
    start_angle_deg: float = 0.0
    sweep_angle_deg: float = 0.0
    cost: float = Field(default=1.0, ge=0.0)
    precondition: ActionPrecondition = Field(default_factory=ActionPrecondition)


class ActionTransition(FrozenModel):
    action_id: str
    added_removed_components: tuple[str, ...] = ()
    added_released_fasteners: tuple[str, ...] = ()
    cost: float = 1.0


class Camera(FrozenModel):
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
    clearance_mm: float = Field(default=2.0, ge=0.0)
    tolerance_mm: float = Field(default=0.05, gt=0.0)
    rotation_allowed: bool = False
    contact_policy: ContactPolicy = ContactPolicy.STRICT_EXCEPT_DECLARED
    allowed_contacts: tuple[ContactRule, ...] = ()


class World(FrozenModel):
    schema_version: str = "1.1.0"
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
        return sha256_canonical(self)

    def geometry_hash(self) -> str:
        physical_payload = {
            "schema_version": self.schema_version,
            "template": self.template,
            "mechanism": self.mechanism.value,
            "units": self.units,
            "components": [
                {
                    "id": c.id,
                    "role": c.role,
                    "shape": to_jsonable(c.shape),
                    "pose": to_jsonable(c.pose),
                    "movable": c.movable,
                    "removable": c.removable,
                    "layer_z_min_mm": c.layer_z_min_mm,
                    "layer_z_max_mm": c.layer_z_max_mm,
                    "is_distractor": c.is_distractor,
                }
                for c in self.components
                if not c.is_distractor
            ],
            "fasteners": [to_jsonable(f) for f in self.fasteners],
            "attachments": [to_jsonable(a) for a in self.attachments],
            "allowed_actions": [to_jsonable(a) for a in self.allowed_actions],
            "constraints": to_jsonable(self.constraints),
            "goal_action_id": self.goal_action_id,
            "goal_component_id": self.goal_component_id,
        }
        return sha256_canonical(physical_payload)

    def structural_signature(self) -> str:
        """Role-and-dependency structural descriptor for diversity tracking."""
        roles = sorted(c.role for c in self.components if not c.is_distractor)
        act_types = sorted(a.type.value for a in self.allowed_actions)
        dep_edges = sorted((a.parent_id, a.child_id, bool(a.fastener_id)) for a in self.attachments if a.active)
        return sha256_canonical(
            {
                "template": self.template,
                "mechanism": self.mechanism.value,
                "roles": roles,
                "fastener_count": len(self.fasteners),
                "action_types": act_types,
                "dep_edges": dep_edges,
            }
        )[:16]

    def component_map(self) -> dict[str, Component]:
        return {c.id: c for c in self.components}

    def action_map(self) -> dict[str, ActionPrimitive]:
        return {a.id: a for a in self.allowed_actions}


class AnswerOption(FrozenModel):
    id: str
    text: str
    action_id: str | None = None


class QuestionContract(FrozenModel):
    question_id: str
    mechanism: ReasoningMechanism
    prompt_text: str
    answer_type: AnswerType
    options: tuple[AnswerOption, ...] = ()
    required_evidence_ids: tuple[str, ...] = ()

    def canonical_hash(self) -> str:
        return sha256_canonical(self)


class AnswerContract(FrozenModel):
    reference_answer: str
    valid_answers: tuple[str, ...] = ()
    explanation: str = ""
    signed_margin_mm: float | None = None


class ClearInterval(FrozenModel):
    start: float
    end: float
    min_distance_mm: float
    displacement_bound_mm: float = 0.0
    certified_clearance_mm: float = 0.0


class PhysicalWitness(FrozenModel):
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
    certificate_version: str = "1.1.0"
    scene_hash: str
    question_hash: str
    reference_answer: str
    proof_type: str
    motion_assumptions: dict[str, Any] = Field(default_factory=dict)
    checked_obstacles: tuple[str, ...] = ()
    collision_witness: PhysicalWitness | None = None
    clear_interval_partition: tuple[ClearInterval, ...] = ()
    plan_action_ids: tuple[str, ...] = ()
    applicable_tolerances: dict[str, float] = Field(default_factory=dict)
    verification_method: str
    checker_version: str = "1.1.0"
    certificate_hash: str = ""

    def compute_hash(self) -> str:
        payload = to_jsonable(self)
        payload.pop("certificate_hash", None)
        return sha256_canonical(payload)

    def with_hash(self) -> "ProofCertificate":
        return self.with_updates(certificate_hash=self.compute_hash())


class ValidationResult(FrozenModel):
    checker_name: str
    checker_version: str = "1.1.0"
    decision: SolverDecision
    passed: bool
    witness: PhysicalWitness | None = None
    reason: str = ""
    details: dict[str, Any] = Field(default_factory=dict)


class DisagreementArtifact(FrozenModel):
    """Diagnostic record preserved whenever primary solver and independent verifier disagree."""

    world_id: str
    scene_hash: str
    action_id: str
    discrepancy_class: str
    primary_result: ValidationResult
    independent_result: ValidationResult
    notes: str = ""


class VisualValidationResult(FrozenModel):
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


class PlanSearchStats(FrozenModel):
    expanded_states: int = 0
    generated_edges: int = 0
    peak_frontier: int = 0
    visited_states: int = 0
    termination_reason: str = ""
    elapsed_time_ms: float = 0.0


# --- v0.3.0 BoundaryAtlas Contracts ---


class BoundaryParameterSpec(FrozenModel):
    parameter_name: str
    parameter_unit: str = "mm"
    domain_min: float
    domain_max: float
    step: float = Field(gt=0)
    mutation_operator: MutationOperator
    expected_monotonicity: MonotonicityKind
    monotonicity_evidence: str


class BoundarySweepPoint(FrozenModel):
    parameter_value: float
    decision: SolverDecision
    signed_margin_mm: float | None = None
    perceptual_margin_px: float | None = None
    scene_hash: str
    visual_passed: bool = True


class BoundaryCertificate(FrozenModel):
    spec: BoundaryParameterSpec
    base_world_id: str
    base_scene_hash: str
    certified_assumptions: dict[str, Any] = Field(default_factory=dict)
    analytic_threshold: float | None = None
    reference_intervals: tuple[dict[str, Any], ...] = ()
    nearest_verified_blocked: BoundarySweepPoint | None = None
    nearest_verified_feasible: BoundarySweepPoint | None = None
    numerical_exclusion_band_mm: float = 0.05
    unresolved_intervals: tuple[tuple[float, float], ...] = ()
    reference_queries_executed: int = 0
    search_algorithm: str = "binary_search"
    certificate_hash: str = ""

    def compute_hash(self) -> str:
        payload = to_jsonable(self)
        payload.pop("certificate_hash", None)
        return sha256_canonical(payload)

    def with_hash(self) -> "BoundaryCertificate":
        return self.with_updates(certificate_hash=self.compute_hash())


# --- v0.3.0 InterventionIQ Contracts ---


class InterventionCandidate(FrozenModel):
    candidate_id: str
    label: str
    operator: MutationOperator
    parameters: dict[str, Any] = Field(default_factory=dict)
    cost: float = Field(ge=0.0)
    preconditions: tuple[str, ...] = ()


class InterventionOptimalityCertificate(FrozenModel):
    base_world_id: str
    base_scene_hash: str
    optimality_status: OptimalityStatus
    selected_candidate_id: str | None = None
    selected_cost: float | None = None
    resulting_world_hash: str | None = None
    equal_cost_alternatives: tuple[str, ...] = ()
    lower_cost_candidate_results: tuple[dict[str, Any], ...] = ()
    enumerated_candidate_ids: tuple[str, ...] = ()
    feasibility_certificate: ProofCertificate | None = None
    certificate_hash: str = ""

    def compute_hash(self) -> str:
        payload = to_jsonable(self)
        payload.pop("certificate_hash", None)
        return sha256_canonical(payload)

    def with_hash(self) -> "InterventionOptimalityCertificate":
        return self.with_updates(certificate_hash=self.compute_hash())


# --- Public / Private Dataset & Evaluation Contracts ---


class PublicTaskRecord(FrozenModel):
    task_id: str
    image_relpath: str
    question: str
    answer_type: AnswerType
    options: tuple[AnswerOption, ...] = ()
    mechanism: ReasoningMechanism
    image_sha256: str


class PrivateTaskRecord(FrozenModel):
    task_id: str
    family_id: str
    dataset_split: DatasetSplit
    cell_label: str = "base"
    reference_answer: str
    valid_answers: tuple[str, ...] = ()
    world_id: str
    scene_sha256: str
    geometry_sha256: str
    structural_signature: str = ""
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


class HumanAuditItem(FrozenModel):
    """Blind human-review export record (zero ground-truth fields)."""

    public_task_id: str
    image: str
    question: str
    answer_options: tuple[AnswerOption, ...]
    mechanism: ReasoningMechanism
    reviewer_answer: str = ""
    reviewer_confidence: str = ""
    ambiguity_flag: bool = False
    optional_comment: str = ""


class TaskFamily(FrozenModel):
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
    manifest_version: str = "1.1.0"
    dataset_id: str
    generator_version: str
    created_at_utc: str
    master_seed: int
    split_counts: dict[str, int] = Field(default_factory=dict)
    mechanism_counts: dict[str, int] = Field(default_factory=dict)
    unique_structural_signatures: int = 0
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
    run_id: str
    trial_id: str = "trial-0"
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
    diagnostic_id: str
    kind: Literal["counterforge_reduction", "faulttrace_probe"]
    source_task_id: str
    model_id: str
    is_mock: bool = False
    timestamp_utc: str
    repeatable_failure_confirmed: bool = False
    repeat_outcomes: tuple[bool, ...] = ()
    confirmation_outcomes: tuple[bool, ...] = ()
    original_complexity: tuple[int, int, int, int] = (0, 0, 0, 0)
    reduced_complexity: tuple[int, int, int, int] | None = None
    reduced_task_id: str | None = None
    reduction_steps: tuple[dict[str, Any], ...] = ()
    interventions: tuple[dict[str, Any], ...] = ()
    behavioral_profile: tuple[str, ...] = ()
    termination_reason: str = ""
    requests_consumed: int = 0


class CurriculumRecord(FrozenModel):
    curriculum_id: str
    source_task_id: str
    target_mechanism: ReasoningMechanism
    observed_weakness: str
    generated_task_ids: tuple[str, ...] = ()
    accepted_count: int = 0
    rejected_count: int = 0
    levels: tuple[dict[str, Any], ...] = ()
    created_at_utc: str
