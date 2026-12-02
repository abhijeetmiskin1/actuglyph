"""Canonical enumerations for ActuGlyph v0.3.0 domain contracts."""

from __future__ import annotations

from enum import Enum


class SolverDecision(str, Enum):
    FEASIBLE = "FEASIBLE"
    BLOCKED = "BLOCKED"
    UNKNOWN = "UNKNOWN"
    INVALID = "INVALID"
    UNSUPPORTED = "UNSUPPORTED"


class TaskLifecycleStatus(str, Enum):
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
    VALID_PLAN = "VALID_PLAN"
    INVALID_PRECONDITION = "INVALID_PRECONDITION"
    GEOMETRIC_COLLISION = "GEOMETRIC_COLLISION"
    UNKNOWN_ACTION = "UNKNOWN_ACTION"
    GOAL_NOT_REACHED = "GOAL_NOT_REACHED"
    MALFORMED_RESPONSE = "MALFORMED_RESPONSE"
    UNSUPPORTED_OPERATION = "UNSUPPORTED_OPERATION"
    TIMEOUT = "TIMEOUT"


class ShapeKind(str, Enum):
    RECT = "rect"
    CIRCLE = "circle"
    POLYGON = "polygon"
    CAPSULE = "capsule"


class ActionType(str, Enum):
    TRANSLATE = "translate"
    ROTATE = "rotate"
    RELEASE_FASTENER = "release_fastener"
    REMOVE_COMPONENT = "remove_component"


class ContactPolicy(str, Enum):
    STRICT = "strict"
    STRICT_EXCEPT_DECLARED = "strict_except_declared"
    TOUCH_ALLOWED = "touch_allowed"


class ReasoningMechanism(str, Enum):
    TRANSLATIONAL_FEASIBILITY = "translational_feasibility"
    ROTATIONAL_CLEARANCE = "rotational_clearance"
    DEPENDENCY_PLANNING = "dependency_planning"
    MINIMUM_INTERVENTION = "minimum_intervention"
    ACTIVE_OBSERVATION = "active_observation"


class MutationOperator(str, Enum):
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
    FLIP = "flip"
    PRESERVE = "preserve"
    CHANGE_SET = "change_set"
    UNKNOWN = "unknown"


class DatasetSplit(str, Enum):
    DEVELOPMENT = "development"
    FIXED_TEST = "fixed_test"
    ADAPTIVE_DISCOVERY = "adaptive_discovery"
    TARGETED_CURRICULUM = "targeted_curriculum"
    HELD_OUT_CONFIRMATION = "held_out_confirmation"
    UNCERTAINTY_SUITE = "uncertainty_suite"


class AnswerType(str, Enum):
    CHOICE = "choice"
    BOOLEAN = "boolean"
    INTEGER = "integer"
    ACTION_PLAN = "action_plan"


class MonotonicityKind(str, Enum):
    NONDECREASING_FEASIBILITY = "nondecreasing_feasibility"
    NONINCREASING_FEASIBILITY = "nonincreasing_feasibility"
    NONMONOTONIC_OR_UNPROVEN = "nonmonotonic_or_unproven"


class OptimalityStatus(str, Enum):
    PROVEN_OPTIMAL = "PROVEN_OPTIMAL"
    PROVEN_TIED_OPTIMAL = "PROVEN_TIED_OPTIMAL"
    BEST_KNOWN_UNPROVEN = "BEST_KNOWN_UNPROVEN"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"
