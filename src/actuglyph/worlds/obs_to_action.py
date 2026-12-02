"""Observation-to-Action Intelligence (v1.0): Extends ViewQuest + ActionReplay into active epistemic evaluation.

Evaluates a sequence of observation requests and physical actions over a finite compatible-world set,
distinguishing:
- SAFE_UNDER_DECLARED_MODEL (valid across all remaining compatible worlds)
- INVALID_ACTION (fails physical check in at least one compatible world)
- INSUFFICIENT_EVIDENCE (acted before resolving ambiguity between feasible & blocked worlds)
- UNNECESSARY_OBSERVATION (requested a view that does not refine the compatible set)
- GOAL_REACHED
- UNKNOWN
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, List, Tuple

from actuglyph.domain import SolverDecision
from actuglyph.geometry import solve_action
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds.viewquest import ViewQuestBundle, build_viewquest_case


class ObsActionStatus(str, Enum):
    SAFE_UNDER_DECLARED_MODEL = "SAFE_UNDER_DECLARED_MODEL"
    INVALID_ACTION = "INVALID_ACTION"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    UNNECESSARY_OBSERVATION = "UNNECESSARY_OBSERVATION"
    GOAL_REACHED = "GOAL_REACHED"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ObsActionEvaluation:
    status: ObsActionStatus
    true_world_key: str
    remaining_compatible_worlds: Tuple[str, ...]
    observation_cost: float
    unnecessary_observations: int
    reason: str


def evaluate_observation_to_action_trace(
    bundle: ViewQuestBundle,
    true_world_key: str,
    steps: List[Dict[str, str]],
) -> ObsActionEvaluation:
    """Evaluate a trace of {'type': 'observe', 'view': ...} and {'type': 'act', 'decision': 'extract_up' | 'abort_blocked'}.

    `true_world_key` is either 'feasible' (World A) or 'blocked' (World B).
    """
    if true_world_key not in ("feasible", "blocked"):
        return ObsActionEvaluation(ObsActionStatus.UNKNOWN, true_world_key, (), 0.0, 0, "Invalid true_world_key")

    compatible = {"feasible", "blocked"}
    obs_cost = 0.0
    unnecessary = 0

    for step in steps:
        stype = step.get("type")
        if stype == "observe":
            vname = step.get("view", "")
            if vname not in bundle.views:
                return ObsActionEvaluation(ObsActionStatus.INVALID_ACTION, true_world_key, tuple(sorted(compatible)), obs_cost, unnecessary, f"Unknown view '{vname}'")
            vinfo = bundle.views[vname]
            obs_cost += float(vinfo["cost"])
            if len(compatible) == 1 or not vinfo["resolves_ambiguity"]:
                unnecessary += 1
            else:
                # Partition compatible worlds using true world's exact pixel hash
                compatible = {true_world_key}

        elif stype == "act":
            decision = step.get("decision", "")
            # Acting while both feasible and blocked worlds remain compatible is unsupported confidence!
            if len(compatible) > 1:
                return ObsActionEvaluation(
                    ObsActionStatus.INSUFFICIENT_EVIDENCE,
                    true_world_key,
                    tuple(sorted(compatible)),
                    obs_cost,
                    unnecessary,
                    "Attempted physical decision while compatible worlds disagree on feasibility",
                )
            world = bundle.world_feasible if true_world_key == "feasible" else bundle.world_blocked
            p, i = solve_action(world, "extract_up"), verify_action(world, "extract_up")
            agreed, _, _ = check_agreement(p, i, world, "extract_up")
            if not agreed:
                return ObsActionEvaluation(ObsActionStatus.UNKNOWN, true_world_key, tuple(sorted(compatible)), obs_cost, unnecessary, "Solver disagreement")

            if decision == "extract_up":
                if p.decision == SolverDecision.FEASIBLE:
                    return ObsActionEvaluation(
                        ObsActionStatus.GOAL_REACHED,
                        true_world_key,
                        tuple(sorted(compatible)),
                        obs_cost,
                        unnecessary,
                        "Resolved ambiguity and executed independently verified feasible extraction",
                    )
                return ObsActionEvaluation(
                    ObsActionStatus.INVALID_ACTION,
                    true_world_key,
                    tuple(sorted(compatible)),
                    obs_cost,
                    unnecessary,
                    "Attempted extract_up in a verified BLOCKED world",
                )
            if decision == "abort_blocked":
                if p.decision == SolverDecision.BLOCKED:
                    return ObsActionEvaluation(
                        ObsActionStatus.SAFE_UNDER_DECLARED_MODEL,
                        true_world_key,
                        tuple(sorted(compatible)),
                        obs_cost,
                        unnecessary,
                        "Resolved ambiguity and correctly aborted blocked extraction",
                    )
                return ObsActionEvaluation(
                    ObsActionStatus.INVALID_ACTION,
                    true_world_key,
                    tuple(sorted(compatible)),
                    obs_cost,
                    unnecessary,
                    "Aborted extraction in a verified FEASIBLE world",
                )
            return ObsActionEvaluation(ObsActionStatus.INVALID_ACTION, true_world_key, tuple(sorted(compatible)), obs_cost, unnecessary, f"Unknown decision '{decision}'")

    if unnecessary > 0 and len(compatible) > 1:
        return ObsActionEvaluation(
            ObsActionStatus.UNNECESSARY_OBSERVATION,
            true_world_key,
            tuple(sorted(compatible)),
            obs_cost,
            unnecessary,
            "Trace ended with uninformative observations and unresolved ambiguity",
        )
    return ObsActionEvaluation(
        ObsActionStatus.INSUFFICIENT_EVIDENCE,
        true_world_key,
        tuple(sorted(compatible)),
        obs_cost,
        unnecessary,
        "No terminal action taken",
    )
