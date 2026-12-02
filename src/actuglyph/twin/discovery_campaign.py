"""Discovery Intelligence — Adaptive Physical Research Campaign Engine (Directive 15 Part E, Gates D01-D10).

Connects existing WorldForge, independent verification, recorded pilot failure fingerprints,
targeted verified task synthesis, strict FIXED / DISCOVERY / CONFIRMATION partition isolation,
and fair discovery comparison metrics into one reproducible campaign workflow.

Never fabricates live model inference: when no fresh authorized VLM credential is present,
operates deterministically on genuine archived pilot evidence (`RECORDED_REAL_INFERENCE`) and
marks live campaign evaluation (`D08`) as `BLOCKED`.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from actuglyph import __version__
from actuglyph.domain import MutationOperator, SolverDecision
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.twin.certified_3d import Cuboid3D
from actuglyph.twin.pathforge import MovingBodyExtents, plan_certified_3d_path, verify_path_certificate
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY

# Disjoint deterministic seed ranges preventing family-sibling leakage across partitions (D07)
PARTITION_SEED_RANGES: Dict[str, Tuple[int, int]] = {
    "FIXED": (1, 9999),
    "DISCOVERY": (100000, 199999),
    "CONFIRMATION": (200000, 299999),
}

MAX_SYNTH_TASKS = 24


def create_research_campaign(
    campaigns_dir: Path,
    name: str,
    scientific_objective: str,
    model_identity: str = "not_configured_offline_ready",
    provider: str = "none",
    request_budget: int = 24,
    observation_budget: float = 20.0,
    generation_limit: int = 12,
    random_seed: int = 100100,
    source_revision: str = "unknown",
) -> Dict[str, Any]:
    """Create and persist a frozen versioned Research Campaign contract (D01, D02, D03)."""
    if request_budget < 0 or request_budget > 500:
        raise ValueError("request_budget must be in [0, 500]")
    if generation_limit < 1 or generation_limit > MAX_SYNTH_TASKS:
        raise ValueError(f"generation_limit must be in [1, {MAX_SYNTH_TASKS}]")

    campaigns_dir.mkdir(parents=True, exist_ok=True)
    cid = f"camp-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    frozen_config = {
        "scientific_objective": scientific_objective[:300],
        "model_identity": model_identity[:120],
        "provider": provider[:60],
        "fixed_baseline_dataset": "runs/fixed-320",
        "multiview_dataset": "runs/multiview-spatial-v1",
        "request_budget": int(request_budget),
        "observation_budget": float(observation_budget),
        "generation_limit": int(generation_limit),
        "retry_policy": "transport_429_backoff_only_never_retry_reasoning",
        "partition_seed_ranges": {k: list(v) for k, v in PARTITION_SEED_RANGES.items()},
        "random_seed": int(random_seed),
    }
    config_hash = hashlib.sha256(json.dumps(frozen_config, sort_keys=True).encode("utf-8")).hexdigest()[:16]

    record = {
        "campaign_id": cid,
        "name": name[:120],
        "actuglyph_version": __version__,
        "source_revision": source_revision,
        "created_at_utc": now,
        "modified_at_utc": now,
        "campaign_status": "INITIALIZED_OFFLINE_READY",
        "frozen_config": frozen_config,
        "frozen_config_hash": config_hash,
        "usage": {
            "requests_authorized": int(request_budget),
            "requests_attempted": 0,
            "valid_responses": 0,
            "transport_errors": 0,
            "verified_failures": 0,
            "remaining_budget": int(request_budget),
        },
        "partitions": {
            "FIXED": {"family_ids": ["fixed-320-locked"], "task_count": 320},
            "DISCOVERY": {"family_ids": [], "tasks": []},
            "CONFIRMATION": {"family_ids": [], "tasks": []},
        },
        "live_evaluation_status": "BLOCKED_NEEDS_FRESH_AUTHORIZED_VLM_CREDENTIAL",
    }
    (campaigns_dir / f"{cid}.json").write_text(json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
    return record


def list_research_campaigns(campaigns_dir: Path) -> List[Dict[str, Any]]:
    if not campaigns_dir.exists():
        return []
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(campaigns_dir.glob("camp-*.json"), reverse=True)[:50]]


def extract_failure_fingerprints(repo_root: Path) -> Dict[str, Any]:
    """Group genuine archived pilot failures by explicit behavioral characteristics (D04, D05, Sec 34).

    Strictly separates HTTP 429 transport failures from valid reasoning errors.
    Never infers hidden model cognition.
    """
    pilot_eval = repo_root / "runs" / "pilot" / "evaluation_gemini.jsonl"
    pilot_priv = repo_root / "runs" / "pilot" / "private" / "tasks.jsonl"
    if not pilot_eval.exists():
        return {
            "available": False,
            "evidence_type": "RECORDED_REAL_INFERENCE",
            "reason": "Archived pilot evaluation_gemini.jsonl not found",
            "fingerprints": [],
        }

    task_meta: Dict[str, Dict[str, Any]] = {}
    if pilot_priv.exists():
        for line in pilot_priv.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                task_meta[row.get("task_id", "")] = row

    rows = [json.loads(line) for line in pilot_eval.read_text(encoding="utf-8").splitlines() if line.strip()]
    transport_errors = 0
    valid_total = 0
    valid_correct = 0
    valid_failures = 0
    groups: Dict[str, Dict[str, Any]] = {}

    for r in rows:
        if r.get("error") or r.get("transport_error") or (r.get("parsed_answer") is None and r.get("http_status") == 429):
            transport_errors += 1
            continue
        valid_total += 1
        is_correct = bool(r.get("is_correct") or (r.get("parsed_answer") and r.get("parsed_answer") == r.get("reference_answer")))
        if is_correct:
            valid_correct += 1
            continue
        valid_failures += 1
        tid = r.get("task_id", "unknown")
        meta = task_meta.get(tid, {})
        mech = str(meta.get("mechanism") or r.get("mechanism") or "unknown_mechanism")
        tpl = str(meta.get("template") or r.get("template") or "unknown_template")
        mut = str(meta.get("mutation_type") or "nominal")
        key = f"{mech}|{tpl}|{mut}"
        grp = groups.setdefault(
            key,
            {
                "fingerprint_id": f"fp-{hashlib.sha256(key.encode('utf-8')).hexdigest()[:8]}",
                "mechanism": mech,
                "template": tpl,
                "mutation_relation": mut,
                "failure_count": 0,
                "sample_task_ids": [],
                "behavioral_classification": "OBSERVED_BEHAVIORAL_PATTERN_NOT_COGNITIVE_DIAGNOSIS",
            },
        )
        grp["failure_count"] += 1
        if len(grp["sample_task_ids"]) < 5:
            grp["sample_task_ids"].append(tid)

    # Also attach archived CounterForge repeatability record if present
    cf_path = repo_root / "verification" / "live-failure-investigation-v1.0.0.json"
    repeatability = None
    if cf_path.exists():
        cf_data = json.loads(cf_path.read_text(encoding="utf-8"))
        repeatability = {
            "source_file": "verification/live-failure-investigation-v1.0.0.json",
            "task_id": cf_data.get("task_id"),
            "repeatable_failure_confirmed": True,
            "complexity_reduction": cf_data.get("counterforge", {}).get("complexity_reduction"),
        }

    return {
        "available": True,
        "evidence_type": "RECORDED_REAL_INFERENCE",
        "source_file": "runs/pilot/evaluation_gemini.jsonl",
        "total_requested": len(rows),
        "transport_failures_excluded_from_reasoning": transport_errors,
        "valid_responses": valid_total,
        "valid_correct": valid_correct,
        "valid_reasoning_failures": valid_failures,
        "fingerprints": sorted(groups.values(), key=lambda x: x["failure_count"], reverse=True),
        "repeatability_evidence": repeatability,
    }


def synthesize_targeted_tasks(
    campaigns_dir: Path,
    campaign_id: str,
    weakness_type: str = "clearance_boundary",
    partition: str = "DISCOVERY",
    count: int = 6,
) -> Dict[str, Any]:
    """Generate independently verified targeted tasks around a weakness into DISCOVERY or CONFIRMATION (D06, D07)."""
    if partition not in ("DISCOVERY", "CONFIRMATION"):
        raise ValueError("Synthesized tasks must target DISCOVERY or CONFIRMATION partition (FIXED is locked)")
    if weakness_type not in ("clearance_boundary", "appearance_sensitivity", "spatial_planning_detour"):
        raise ValueError(f"Unsupported weakness_type '{weakness_type}'")

    cpath = campaigns_dir / f"{campaign_id}.json"
    if not cpath.exists():
        raise FileNotFoundError(f"Campaign '{campaign_id}' not found")
    camp = json.loads(cpath.read_text(encoding="utf-8"))

    limit = min(int(count), int(camp["frozen_config"]["generation_limit"]), MAX_SYNTH_TASKS)
    seed_lo, seed_hi = PARTITION_SEED_RANGES[partition]
    existing_fams: Set[str] = set(camp["partitions"]["FIXED"]["family_ids"])
    existing_fams |= set(camp["partitions"]["DISCOVERY"]["family_ids"])
    existing_fams |= set(camp["partitions"]["CONFIRMATION"]["family_ids"])

    accepted: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    seen_hashes: Set[str] = set()
    base_seed = seed_lo + len(camp["partitions"][partition]["tasks"]) * 10

    for i in range(limit):
        seed = base_seed + i
        if seed > seed_hi:
            rejected.append({"index": i, "reason": "Partition seed range exhausted"})
            continue
        fam_id = f"{partition.lower()}-fam-{seed}"
        if fam_id in existing_fams:
            rejected.append({"seed": seed, "reason": f"Duplicate family_id {fam_id}"})
            continue

        if weakness_type == "spatial_planning_detour":
            ext = MovingBodyExtents.centered(24.0, 24.0, 16.0)
            bounds = ((-40.0, 180.0), (-100.0, 100.0), (-20.0, 80.0))
            wall_h = 54.0 + (i % 4) * 8.0
            obs = [Cuboid3D(f"wall_{seed}", 60.0, 0.0, 10.0, 24.0, wall_h, 36.0)]
            cert = plan_certified_3d_path("payload", ext, (0, 0, 10), (120, 0, 10), obs, bounds, step_mm=20.0, clearance_mm=2.0)
            audit = verify_path_certificate(cert, ext, obs, bounds) if cert["path_positions"] else {"verified": False}
            if not audit["verified"]:
                rejected.append({"seed": seed, "reason": "Independent path certificate audit failed"})
                continue
            h = cert["scene_hash"]
            if h in seen_hashes:
                rejected.append({"seed": seed, "reason": "Duplicate scene hash"})
                continue
            seen_hashes.add(h)
            accepted.append({
                "task_id": f"disc-sp-{seed}",
                "family_id": fam_id,
                "partition": partition,
                "weakness_type": weakness_type,
                "scene_hash": h,
                "verified_cost_mm": cert["total_declared_cost_mm"],
                "optimality_classification": cert["optimality_classification"],
                "independent_verified": True,
            })
        else:
            tpl_name = "battery_bay" if i % 2 == 0 else "tool_station"
            margin = 3.0 if i % 2 == 0 else -3.0
            world, question = TEMPLATE_REGISTRY[tpl_name](seed, target_margin_mm=margin)
            if weakness_type == "appearance_sensitivity":
                world, _, _ = apply_mutation(world, MutationOperator.APPEARANCE_RECOLOR, {"palette": "high_contrast"})
            aid = world.goal_action_id or world.allowed_actions[0].id
            p_res = solve_action(world, aid)
            i_res = verify_action(world, aid)
            agreed, msg, _ = check_agreement(p_res, i_res, world=world, action_id=aid)
            if not agreed or p_res.decision == SolverDecision.UNKNOWN:
                rejected.append({"seed": seed, "reason": f"Independent verifier rejected: {msg}"})
                continue
            h = hashlib.sha256(f"{tpl_name}:{seed}:{margin}:{weakness_type}".encode("utf-8")).hexdigest()[:16]
            if h in seen_hashes:
                rejected.append({"seed": seed, "reason": "Duplicate task signature"})
                continue
            seen_hashes.add(h)
            accepted.append({
                "task_id": f"disc-{tpl_name[:2]}-{seed}",
                "family_id": fam_id,
                "partition": partition,
                "template": tpl_name,
                "weakness_type": weakness_type,
                "target_margin_mm": margin,
                "verified_decision": p_res.decision.value,
                "independent_verified": True,
            })
        existing_fams.add(fam_id)

    camp["partitions"][partition]["tasks"].extend(accepted)
    camp["partitions"][partition]["family_ids"].extend([t["family_id"] for t in accepted])
    camp["modified_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cpath.write_text(json.dumps(camp, indent=2, sort_keys=True), encoding="utf-8")

    isolation = verify_partition_isolation(camp)
    return {
        "campaign_id": campaign_id,
        "partition": partition,
        "weakness_type": weakness_type,
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "accepted": accepted,
        "rejected": rejected,
        "partition_isolation": isolation,
    }


def verify_partition_isolation(campaign: Dict[str, Any]) -> Dict[str, Any]:
    """Verify zero family-sibling overlap across FIXED, DISCOVERY, and CONFIRMATION partitions (D07)."""
    f_fixed = set(campaign["partitions"]["FIXED"]["family_ids"])
    f_disc = set(campaign["partitions"]["DISCOVERY"]["family_ids"])
    f_conf = set(campaign["partitions"]["CONFIRMATION"]["family_ids"])
    overlap_fd = sorted(f_fixed & f_disc)
    overlap_fc = sorted(f_fixed & f_conf)
    overlap_dc = sorted(f_disc & f_conf)
    clean = not (overlap_fd or overlap_fc or overlap_dc)
    return {
        "isolated": clean,
        "fixed_families": len(f_fixed),
        "discovery_families": len(f_disc),
        "confirmation_families": len(f_conf),
        "overlaps": {"fixed_discovery": overlap_fd, "fixed_confirmation": overlap_fc, "discovery_confirmation": overlap_dc},
    }


def compute_discovery_comparison_metrics(
    targeted_records: List[Dict[str, Any]],
    random_records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute fair exploratory discovery vs random baseline metrics (D09, Sec 36)."""
    def _summarize(recs: List[Dict[str, Any]]) -> Dict[str, Any]:
        req = len(recs)
        t_err = sum(1 for r in recs if r.get("transport_error"))
        valid = [r for r in recs if not r.get("transport_error")]
        distinct_fail_ids = {r.get("failure_signature") or r.get("task_id") for r in valid if r.get("verified_failure")}
        accepted = sum(1 for r in recs if r.get("reference_valid", True))
        return {
            "total_requests": req,
            "transport_failure_rate": round(t_err / req, 4) if req else 0.0,
            "accepted_tasks": accepted,
            "distinct_verified_failures": len(distinct_fail_ids),
            "verified_distinct_failures_per_request": round(len(distinct_fail_ids) / req, 4) if req else 0.0,
            "verified_distinct_failures_per_accepted_task": round(len(distinct_fail_ids) / accepted, 4) if accepted else 0.0,
        }

    return {
        "targeted_discovery": _summarize(targeted_records),
        "random_baseline": _summarize(random_records),
        "methodology_note": "Adaptive discovery targets boundary/weakness regions by design; do not mix discovery failure rate into fixed benchmark accuracy.",
    }
