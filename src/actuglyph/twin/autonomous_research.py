"""Autonomous Discovery Autopilot, Adaptive Frontier Search & Structural Difficulty Intelligence (Directive 18 Sec 14, 15, 16, 19).

Reuses ActuGlyph's existing hardened campaign engine (`discovery_campaign.py`), SceneDNA 2.0 (`scene_dna.py`),
and Research Capsule 2.0 / Intelligence Atlas (`boundary_and_capsule.py`) with zero external optimization bloat.

Strict scientific honesty guardrails:
- Structural difficulty (`compute_structural_difficulty`) is strictly separated from empirical model difficulty.
- Offline autopilot runs without a live authorized model evaluator pause truthfully at `AWAITING_AUTHORIZED_LIVE_INFERENCE`.
- Deterministic fixture evaluations are permanently tagged `DETERMINISTIC_FIXTURE_NOT_REAL_MODEL_DATA` and never mixed
  into archived or live scientific model reports.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

from actuglyph import __version__
from actuglyph.domain import World
from actuglyph.geometry import solve_action
from actuglyph.twin.boundary_and_capsule import (
    build_intelligence_atlas,
    export_research_capsule,
    verify_research_capsule,
)
from actuglyph.twin.discovery_campaign import (
    SUPPORTED_WEAKNESS_TYPES,
    compile_experiment_spec,
    compute_discovery_comparison_metrics,
    create_hypothesis,
    create_research_campaign,
    evaluate_hypothesis,
    reserve_campaign_budget,
    synthesize_targeted_tasks,
    verify_partition_isolation,
)
from actuglyph.twin.scene_dna import compute_scene_dna
from actuglyph.verifier import check_agreement, verify_action


def compute_structural_difficulty(world: World) -> Dict[str, Any]:
    """Characterize objective structural task complexity strictly separate from empirical model difficulty (Directive 18 Sec 19)."""
    aid = world.goal_action_id or world.allowed_actions[0].id
    p_res = solve_action(world, aid)
    i_res = verify_action(world, aid)
    agreed, _, _ = check_agreement(p_res, i_res, world=world, action_id=aid)

    n_components = len(world.components)
    n_non_distractors = sum(1 for c in world.components if not getattr(c, "is_distractor", False))
    n_active_attachments = sum(1 for a in world.attachments if a.active)
    n_actions = len(world.allowed_actions)
    signed_margin = getattr(getattr(p_res, "witness", None), "signed_margin_mm", None)
    if signed_margin is None and isinstance(getattr(p_res, "details", None), dict):
        signed_margin = p_res.details.get("signed_margin_mm")

    # Tight boundary proximity increases structural precision requirement
    margin_term = 0.0
    if signed_margin is not None and math.isfinite(float(signed_margin)):
        margin_term = round(max(0.0, 1.0 - min(abs(float(signed_margin)), 20.0) / 20.0), 4)

    # Deterministic, transparent structural complexity index in [0, 1]
    score = min(
        1.0,
        round(
            0.25 * min(n_non_distractors / 8.0, 1.0)
            + 0.25 * min(n_active_attachments / 4.0, 1.0)
            + 0.20 * min(n_actions / 5.0, 1.0)
            + 0.30 * margin_term,
            4,
        ),
    )
    tier = "HIGH" if score >= 0.65 else ("MODERATE" if score >= 0.35 else "LOW")

    return {
        "structural_score": score,
        "structural_tier": tier,
        "features": {
            "component_count": n_components,
            "non_distractor_components": n_non_distractors,
            "active_attachments": n_active_attachments,
            "action_count": n_actions,
            "signed_margin_mm": signed_margin,
            "boundary_proximity_factor": margin_term,
            "independent_verified": agreed,
        },
        "scene_dna": compute_scene_dna(world)["scene_dna"],
        "empirical_model_difficulty": "NOT_EVALUATED_UNTIL_GENUINE_MODEL_RESPONSES",
        "separation_note": "Structural complexity reflects canonical geometry and constraints only; it is not an empirical AI difficulty score.",
    }


class AdaptiveFrontierBandit:
    """Lightweight UCB1 + SceneDNA novelty arm selector across physical weakness families (Directive 18 Sec 16)."""

    def __init__(self, arms: Optional[List[str]] = None, exploration_c: float = 1.2) -> None:
        self.arms: List[str] = list(arms or SUPPORTED_WEAKNESS_TYPES)
        self.exploration_c = float(exploration_c)
        self.pulls: Dict[str, int] = {a: 0 for a in self.arms}
        self.rewards: Dict[str, float] = {a: 0.0 for a in self.arms}
        self.seen_failure_dnas: Set[str] = set()
        self.total_pulls: int = 0

    def select_arm(self) -> str:
        # Ensure each arm is explored at least once before UCB1 scoring
        for a in self.arms:
            if self.pulls[a] == 0:
                return a
        best_arm = self.arms[0]
        best_score = -1.0
        for a in self.arms:
            mean_r = self.rewards[a] / self.pulls[a]
            bonus = self.exploration_c * math.sqrt(math.log(max(1, self.total_pulls)) / self.pulls[a])
            ucb = mean_r + bonus
            if ucb > best_score:
                best_score = ucb
                best_arm = a
        return best_arm

    def update(self, arm: str, verified_failure: bool, scene_dna: str, reference_valid: bool = True) -> float:
        self.pulls[arm] += 1
        self.total_pulls += 1
        # Reward ONLY independently verified, structurally novel confirmed failures
        reward = 0.0
        if reference_valid and verified_failure and scene_dna not in self.seen_failure_dnas:
            self.seen_failure_dnas.add(scene_dna)
            reward = 1.0
        elif reference_valid and verified_failure:
            reward = 0.1  # Diminishing return for duplicate failure signature
        self.rewards[arm] += reward
        return reward

    def summary(self) -> Dict[str, Any]:
        return {
            "total_pulls": self.total_pulls,
            "unique_failure_dnas": len(self.seen_failure_dnas),
            "per_arm": {
                a: {
                    "pulls": self.pulls[a],
                    "cumulative_reward": round(self.rewards[a], 4),
                    "mean_reward": round(self.rewards[a] / self.pulls[a], 4) if self.pulls[a] else 0.0,
                }
                for a in self.arms
            },
        }


def run_adaptive_vs_random_fixture_comparison(
    campaigns_dir: Path,
    budget: int = 9,
) -> Dict[str, Any]:
    """Validate AdaptiveFrontierBandit vs uniform round-robin baseline under matched budget on an explicit deterministic fixture (Sec 16).

    NEVER presented as real model evaluation data — strictly tests the search algorithm & accounting.
    """
    if budget < 3 or budget > 18:
        raise ValueError("Fixture comparison budget must be in [3, 18]")

    def _deterministic_fixture_oracle(task: Dict[str, Any]) -> bool:
        # Synthetic fixture weakness concentrated in `clearance_boundary` near tight margins
        return task.get("weakness_type") == "clearance_boundary" and abs(float(task.get("target_margin_mm", 99.0))) <= 6.0

    # Adaptive run
    camp_a = create_research_campaign(campaigns_dir, "Adaptive Fixture", "Bandit validation", request_budget=budget, generation_limit=24)
    bandit = AdaptiveFrontierBandit()
    adaptive_records: List[Dict[str, Any]] = []
    for step in range(budget):
        arm = bandit.select_arm()
        syn = synthesize_targeted_tasks(campaigns_dir, camp_a["campaign_id"], weakness_type=arm, partition="DISCOVERY", count=1)
        reserve_campaign_budget(campaigns_dir, camp_a["campaign_id"], count=1, idempotency_key=f"adapt-{step}", payload_signature=arm)
        if syn["accepted"]:
            t = syn["accepted"][0]
            failed = _deterministic_fixture_oracle(t)
            bandit.update(arm, failed, t["scene_dna"], reference_valid=True)
            adaptive_records.append({
                "task_id": t["task_id"],
                "failure_signature": t["scene_dna"],
                "verified_failure": failed,
                "reference_valid": True,
                "transport_error": False,
            })
        else:
            bandit.update(arm, False, f"rej-{step}", reference_valid=False)
            adaptive_records.append({"task_id": f"rej-{step}", "verified_failure": False, "reference_valid": False, "transport_error": False})

    # Matched-budget uniform baseline
    camp_r = create_research_campaign(campaigns_dir, "Uniform Fixture", "Uniform baseline validation", request_budget=budget, generation_limit=24)
    random_records: List[Dict[str, Any]] = []
    arms = list(SUPPORTED_WEAKNESS_TYPES)
    for step in range(budget):
        arm = arms[step % len(arms)]
        syn = synthesize_targeted_tasks(campaigns_dir, camp_r["campaign_id"], weakness_type=arm, partition="DISCOVERY", count=1)
        reserve_campaign_budget(campaigns_dir, camp_r["campaign_id"], count=1, idempotency_key=f"rand-{step}", payload_signature=arm)
        if syn["accepted"]:
            t = syn["accepted"][0]
            failed = _deterministic_fixture_oracle(t)
            random_records.append({
                "task_id": t["task_id"],
                "failure_signature": t["scene_dna"],
                "verified_failure": failed,
                "reference_valid": True,
                "transport_error": False,
            })
        else:
            random_records.append({"task_id": f"rej-{step}", "verified_failure": False, "reference_valid": False, "transport_error": False})

    metrics = compute_discovery_comparison_metrics(adaptive_records, random_records)
    return {
        "evidence_type": "DETERMINISTIC_FIXTURE_ALGORITHM_VALIDATION_NOT_REAL_MODEL_DATA",
        "matched_budget": budget,
        "bandit_summary": bandit.summary(),
        "comparison": metrics,
    }


def run_discovery_autopilot(
    campaigns_dir: Path,
    repo_root: Path,
    spec: Dict[str, Any],
    hypothesis_pattern: str = "Tight clearance margins increase verified failure rate",
    physical_variable: str = "target_margin_mm",
    expected_relationship: str = "failure rate increases near 0 mm boundary",
    fixture_evaluator: Optional[Callable[[Dict[str, Any]], bool]] = None,
) -> Dict[str, Any]:
    """Single-call integrated Discovery Autopilot orchestrating compile -> campaign -> hypothesis -> synth -> verify -> reserve -> capsule (Sec 14 & 15).

    If `fixture_evaluator` is None, executes all offline verification stages and pauses truthfully at
    `AWAITING_AUTHORIZED_LIVE_INFERENCE` (never fabricating model predictions).
    """
    compiled = compile_experiment_spec(spec)
    if not compiled["compiled"]:
        raise ValueError(f"Experiment spec rejected: {'; '.join(compiled['errors'])}")
    plan = compiled["plan"]

    camp = create_research_campaign(
        campaigns_dir,
        name=plan["name"],
        scientific_objective=f"Autopilot falsification: {hypothesis_pattern[:140]}",
        request_budget=plan["request_budget"],
        generation_limit=plan["generation_count"],
        random_seed=plan["random_seed"],
    )
    cid = camp["campaign_id"]

    hyp = create_hypothesis(
        campaigns_dir,
        cid,
        pattern_description=hypothesis_pattern,
        physical_variable=physical_variable,
        expected_relationship=expected_relationship,
        success_threshold=0.5,
        min_samples=2,
    )

    disc = synthesize_targeted_tasks(
        campaigns_dir, cid, weakness_type=plan["weakness_type"], partition="DISCOVERY", count=min(2, plan["generation_count"])
    )
    conf = synthesize_targeted_tasks(
        campaigns_dir, cid, weakness_type=plan["weakness_type"], partition="CONFIRMATION", count=min(2, plan["generation_count"])
    )

    stages_completed = [
        "1_validate_experiment_spec",
        "2_freeze_campaign_config",
        "3_freeze_hypothesis",
        "4_generate_and_dual_verify_discovery",
        "5_generate_and_dual_verify_confirmation",
        "6_verify_scenedna_partition_isolation",
    ]

    capsule = export_research_capsule(
        template="battery_bay", seed=42, target_margin_mm=plan["margin_mm"], source_revision=__version__
    )
    capsule_ver = verify_research_capsule(capsule)
    atlas = build_intelligence_atlas(repo_root)

    if fixture_evaluator is None:
        return {
            "autopilot_status": "PAUSED_AWAITING_AUTHORIZED_LIVE_INFERENCE",
            "evidence_type": "OFFLINE_VERIFIED_INFRASTRUCTURE_NO_LIVE_MODEL",
            "campaign_id": cid,
            "spec_hash": compiled["spec_hash"],
            "hypothesis_id": hyp["hypothesis_id"],
            "hypothesis_status": hyp["status"],
            "discovery_accepted": disc["accepted_count"],
            "confirmation_accepted": conf["accepted_count"],
            "partition_isolated": conf["partition_isolation"]["isolated"],
            "stages_completed": stages_completed + ["7_export_and_verify_research_capsule", "8_load_intelligence_atlas"],
            "capsule_verified": capsule_ver["verified"],
            "atlas_pilot_requests": atlas["historical_pilot_summary"]["requested"],
            "next_prerequisite": "Supply an approved rotated VLM credential or verified local vision endpoint to execute inference stages.",
        }

    # Explicitly labeled offline fixture execution for end-to-end pipeline verification
    trials = []
    for idx, t in enumerate(conf["accepted"]):
        reserve_campaign_budget(campaigns_dir, cid, count=1, idempotency_key=f"ap-conf-{idx}", payload_signature=t["task_id"])
        trials.append({"task_id": t["task_id"], "supports_hypothesis": bool(fixture_evaluator(t))})
    hyp_eval = evaluate_hypothesis(campaigns_dir, cid, hyp["hypothesis_id"], trials)

    return {
        "autopilot_status": "COMPLETED_FIXTURE_VALIDATION_ONLY",
        "evidence_type": "DETERMINISTIC_FIXTURE_NOT_REAL_MODEL_DATA",
        "campaign_id": cid,
        "spec_hash": compiled["spec_hash"],
        "hypothesis_id": hyp["hypothesis_id"],
        "hypothesis_status": hyp_eval["status"],
        "discovery_accepted": disc["accepted_count"],
        "confirmation_accepted": conf["accepted_count"],
        "partition_isolated": conf["partition_isolation"]["isolated"],
        "stages_completed": stages_completed
        + [
            "7_reserve_atomic_budget",
            "8_fixture_confirmation_evaluation",
            "9_export_and_verify_research_capsule",
            "10_load_intelligence_atlas",
        ],
        "capsule_verified": capsule_ver["verified"],
        "completed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
