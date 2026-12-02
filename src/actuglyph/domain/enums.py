"""Canonical enumerations for ActuGlyph domain contracts."""

from __future__ import annotations

from enum import Enum


class SolverDecision(str, Enum):
    """Canonical decision returned by every geometric solver and verifier."""

    FEASIBLE = "FEASIBLE"
    BLOCKED = "BLOCKED"
    UNKNOWN = "UNKNOWN"
    INVALID = "INVALID"
    UNSUPPORTED = "UNSUPPORTED"


class TaskLifecycleStatus(str, Enum):
    """Lifecycle states of a generated visual reasoning task."""

    DRAFT = "DRAFT"
    PRIMARY_SOLVED = "PRIMARY_SOLVED"
    INDEPENDENTLY_CHECKED = "INDEPENDENTLY_CHECKED"
    RENDERED = "RENDERED"
    VISUAL_GATE_PASSED = "VISUAL_GATE_PASSED"
    FAMILY_GATE_PASSED = "FAMILY_GATE_PASSED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    REJECTED_UNKNOWN = "REJECTED_UNKNOWN"


class PlanReplayStatus(str, Enum):
    """Structured outcome of ActionReplay plan verification."""

    VALID_PLAN = "VALID_PLAN"
    INVALID_PRECONDITION = "INVALID_PRECONDITION"
    GEOMETRIC_COLLISION = "GEOMETRIC_COLLISION"
    UNKNOWN_ACTION = "UNKNOWN_ACTION"
    GOAL_NOT_REACHED = "GOAL_NOT_REACHED"
    MALFORMED_RESPONSE = "MALFORMED_RESPONSE"
    UNSUPPORTED_OPERATION = "UNSUPPORTED_OPERATION"
    TIMEOUT = "TIMEOUT"


class ShapeKind(str, Enum):
    """Supported 2D rigid-body geometric primitives."""

    RECT = "rect"
    CIRCLE = "circle"
    POLYGON = "polygon"
    CAPSULE = "capsule"


class ActionType(str, Enum):
    """Supported finite action primitives."""

    TRANSLATE = "translate"
    ROTATE = "rotate"
    RELEASE_FASTENER = "release_fastener"
    REMOVE_COMPONENT = "remove_component"


class ContactPolicy(str, Enum):
    """Collision and touching policy for rigid bodies."""

    STRICT = "strict"
    STRICT_EXCEPT_DECLARED = "strict_except_declared"
    TOUCH_ALLOWED = "touch_allowed"


class ReasoningMechanism(str, Enum):
    """Distinct physical reasoning mechanisms."""

    TRANSLATIONAL_FEASIBILITY = "translational_feasibility"
    ROTATIONAL_CLEARANCE = "rotational_clearance"
    DEPENDENCY_PLANNING = "dependency_planning"
    MINIMUM_INTERVENTION = "minimum_intervention"


class MutationOperator(str, Enum):
    """Typed operator registry for CausalMatrix / Physics Mutation Testing."""

    SHIFT_BLOCKER = "shift_blocker"
    RESIZE_OPENING = "resize_opening"
    CHANGE_TOOL_DIMENSIONS = "change_tool_dimensions"
    CHANGE_ALLOWED_DIRECTION = "change_allowed_direction"
    ROTATE_TARGET = "rotate_target"
    ADD_ATTACHMENT = "add_attachment"
    REMOVE_ATTACHMENT = "remove_attachment"
    CHANGE_LAYER = "change_layer"
    RECOLOR = "recolor"
    CHANGE_MATERIAL_STYLE = "change_material_style"
    CHANGE_BACKGROUND = "change_background"
    ADD_NONINTERFERING_DISTRACTOR = "add_noninterfering_distractor"
    CHANGE_PERMITTED_VIEW = "change_permitted_view"


class MutationRelation(str, Enum):
    """Expected or verified relationship between parent and mutated worlds."""

    FLIP = "flip"
    PRESERVE = "preserve"
    CHANGE_SET = "change_set"
    UNKNOWN = "unknown"


class DatasetSplit(str, Enum):
    """Isolated dataset partition namespaces."""

    DEVELOPMENT = "development"
    FIXED_TEST = "fixed_test"
    ADAPTIVE_DISCOVERY = "adaptive_discovery"
    TARGETED_CURRICULUM = "targeted_curriculum"
    HELD_OUT_CONFIRMATION = "held_out_confirmation"
    UNCERTAINTY_SUITE = "uncertainty_suite"


class AnswerType(str, Enum):
    """Supported public answer contract formats."""

    CHOICE = "choice"
    BOOLEAN = "boolean"
    INTEGER = "integer"
    ACTION_PLAN = "action_plan"
