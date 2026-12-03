"""Discovery Intelligence — Hardened Atomic Research Campaign Engine & Experiment Compiler (Directive 15 & 16, D01-D10, N01, N10, N11).

Hardening guarantees (Directive 16 Sec 8, 19, 20):
- File-locked (`fcntl.flock`) + atomic temp-file (`os.replace`) persistence preventing partial writes and concurrent budget races
- Immutable `frozen_config` with SHA-256 `frozen_config_hash` revalidation on every read/mutation
- Separate accounting for `requests_reserved`, `requests_attempted`, `completed_responses`, `valid_responses`, and `transport_errors`
- Full pause / resume / cancel lifecycle (cancelled campaigns reject any further budget reservation)
- Structural `scene_dna` cross-partition contamination checks (not merely numeric seed disjointness)
- Declarative `compile_experiment_spec` validator rejecting unsupported ops, NaN/Inf, oversized requests, and unsafe paths
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import math
import os
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Set, Tuple

from actuglyph import __version__
from actuglyph.domain import MutationOperator, SolverDecision
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.twin.certified_3d import Cuboid3D
from actuglyph.twin.pathforge import MovingBodyExtents, plan_certified_3d_path, verify_path_certificate
from actuglyph.twin.scene_dna import (
    check_cross_partition_contamination,
    compute_3d_scene_dna,
    compute_scene_dna,
)
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY

PARTITION_SEED_RANGES: Dict[str, Tuple[int, int]] = {
    "FIXED": (1, 9999),
    "DISCOVERY": (100000, 199999),
    "CONFIRMATION": (200000, 299999),
}

MAX_REQUEST_BUDGET = 500
MAX_SYNTH_TASKS = 24
SCHEMA_VERSION = "2.0.0"

SUPPORTED_WEAKNESS_TYPES = ("clearance_boundary", "appearance_sensitivity", "spatial_planning_detour")
SUPPORTED_PARTITIONS = ("DISCOVERY", "CONFIRMATION")


def _compute_config_hash(frozen_config: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(frozen_config, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _atomic_write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, sort_keys=True).encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


@contextmanager
def _campaign_lock(campaigns_dir: Path, campaign_id: str) -> Iterator[None]:
    campaigns_dir.mkdir(parents=True, exist_ok=True)
    lock_path = campaigns_dir / f".{campaign_id}.lock"
    with open(lock_path, "a+", encoding="utf-8") as lock_f:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)


def _validate_campaign_id(cid: str) -> str:
    if not cid or "/" in cid or "\\" in cid or ".." in cid or not cid.startswith("camp-"):
        raise ValueError(f"Invalid campaign_id '{cid}'")
    return cid


def validate_campaign_integrity(camp: Dict[str, Any]) -> Dict[str, Any]:
    """Revalidate frozen_config_hash and budget invariants on a loaded campaign record (N01)."""
    errors: List[str] = []
    fc = camp.get("frozen_config")
    if not isinstance(fc, dict):
        return {"valid": False, "errors": ["Missing or corrupted frozen_config"]}
    expected_hash = _compute_config_hash(fc)
    if camp.get("frozen_config_hash") != expected_hash:
        errors.append(f"frozen_config_hash mismatch (stored={camp.get('frozen_config_hash')}, computed={expected_hash})")
    usage = camp.get("usage", {})
    auth = int(usage.get("requests_authorized", 0))
    reserved = int(usage.get("requests_reserved", 0))
    rem = int(usage.get("remaining_budget", -1))
    if reserved > auth or rem < 0 or reserved + rem != auth:
        errors.append(f"Budget invariant violated (authorized={auth}, reserved={reserved}, remaining={rem})")
    return {"valid": len(errors) == 0, "errors": errors, "computed_config_hash": expected_hash}


def _load_validated_campaign(campaigns_dir: Path, campaign_id: str) -> Tuple[Path, Dict[str, Any]]:
    cid = _validate_campaign_id(campaign_id)
    cpath = campaigns_dir / f"{cid}.json"
    if not cpath.exists():
        raise FileNotFoundError(f"Campaign '{cid}' not found")
    try:
        camp = json.loads(cpath.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"Corrupted campaign JSON '{cid}': {exc}")
    check = validate_campaign_integrity(camp)
    if not check["valid"]:
        raise ValueError(f"Campaign integrity check failed: {'; '.join(check['errors'])}")
    return cpath, camp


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
    """Create and atomically persist a frozen versioned Research Campaign contract (D01-D03, N01)."""
    if request_budget < 0 or request_budget > MAX_REQUEST_BUDGET:
        raise ValueError(f"request_budget must be in [0, {MAX_REQUEST_BUDGET}]")
    if not math.isfinite(observation_budget) or observation_budget < 0:
        raise ValueError("observation_budget must be finite and non-negative")
    if generation_limit < 1 or generation_limit > MAX_SYNTH_TASKS:
        raise ValueError(f"generation_limit must be in [1, {MAX_SYNTH_TASKS}]")

    campaigns_dir.mkdir(parents=True, exist_ok=True)
    cid = f"camp-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    frozen_config = {
        "schema_version": SCHEMA_VERSION,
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
    config_hash = _compute_config_hash(frozen_config)

    record = {
        "schema_version": SCHEMA_VERSION,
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
            "requests_reserved": 0,
            "requests_attempted": 0,
            "completed_responses": 0,
            "valid_responses": 0,
            "transport_errors": 0,
            "verified_failures": 0,
            "remaining_budget": int(request_budget),
            "seen_idempotency_keys": [],
        },
        "partitions": {
            "FIXED": {"family_ids": ["fixed-320-locked"], "tasks": [], "task_count": 320},
            "DISCOVERY": {"family_ids": [], "tasks": []},
            "CONFIRMATION": {"family_ids": [], "tasks": []},
        },
        "live_evaluation_status": "BLOCKED_NEEDS_FRESH_AUTHORIZED_VLM_CREDENTIAL",
    }
    with _campaign_lock(campaigns_dir, cid):
        _atomic_write_json(campaigns_dir / f"{cid}.json", record)
    return record


def reserve_campaign_budget(
    campaigns_dir: Path,
    campaign_id: str,
    count: int = 1,
    idempotency_key: Optional[str] = None,
    payload_signature: Optional[str] = None,
) -> Dict[str, Any]:
    """Atomically reserve request budget under exclusive file lock (N01, N11, Directive 17 Sec 8).

    Guarantees concurrent threads AND processes can NEVER exceed `requests_authorized`,
    rejects conflicting payloads on reused idempotency keys, and rejects PAUSED/CANCELLED campaigns.
    """
    if count < 1:
        raise ValueError("Reservation count must be >= 1")
    cid = _validate_campaign_id(campaign_id)
    req_sig = f"{int(count)}|{payload_signature or ''}"
    with _campaign_lock(campaigns_dir, cid):
        cpath, camp = _load_validated_campaign(campaigns_dir, cid)
        if camp["campaign_status"] in ("PAUSED", "CANCELLED"):
            raise ValueError(f"Cannot reserve budget while campaign is {camp['campaign_status']}")
        usage = camp["usage"]
        seen_keys: List[str] = usage.setdefault("seen_idempotency_keys", [])
        seen_payloads: Dict[str, str] = usage.setdefault("seen_idempotency_payloads", {})
        if idempotency_key and idempotency_key in seen_keys:
            prev_sig = seen_payloads.get(idempotency_key)
            if prev_sig is not None and prev_sig != req_sig:
                raise ValueError(f"Idempotency key '{idempotency_key}' reused with conflicting payload")
            return {"reserved": False, "idempotent_duplicate": True, "remaining_budget": usage["remaining_budget"]}
        if usage["remaining_budget"] < count:
            raise ValueError(f"Budget exhausted: requested {count}, remaining {usage['remaining_budget']}")
        usage["requests_reserved"] += count
        usage["remaining_budget"] -= count
        if idempotency_key:
            seen_keys.append(idempotency_key)
            seen_payloads[idempotency_key] = req_sig
        camp["modified_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        _atomic_write_json(cpath, camp)
        return {
            "reserved": True,
            "idempotent_duplicate": False,
            "requests_reserved": usage["requests_reserved"],
            "remaining_budget": usage["remaining_budget"],
        }


def record_dispatch_outcome(
    campaigns_dir: Path,
    campaign_id: str,
    idempotency_key: str,
    outcome: str,
    is_correct: Optional[bool] = None,
) -> Dict[str, Any]:
    """Record post-reservation provider dispatch outcome atomically (Directive 19 Sec 9).

    Guarantees that `AMBIGUOUS_TIMEOUT` or `TRANSPORT_ERROR` after reservation NEVER silently
    restores/refunds `remaining_budget`, preserving conservative budget accounting under crashes.
    """
    valid_outcomes = ("COMPLETED_VALID", "AMBIGUOUS_TIMEOUT", "TRANSPORT_ERROR", "HTTP_429")
    if outcome not in valid_outcomes:
        raise ValueError(f"outcome must be one of {valid_outcomes}")
    cid = _validate_campaign_id(campaign_id)
    with _campaign_lock(campaigns_dir, cid):
        cpath, camp = _load_validated_campaign(campaigns_dir, cid)
        usage = camp["usage"]
        if idempotency_key not in usage.get("seen_idempotency_keys", []):
            raise ValueError(f"Unknown reservation idempotency_key '{idempotency_key}'")
        dispatch_log: Dict[str, Any] = usage.setdefault("dispatch_outcomes", {})
        if idempotency_key in dispatch_log:
            return {"recorded": False, "duplicate_outcome": True, "outcome": dispatch_log[idempotency_key]}

        usage["requests_attempted"] += 1
        if outcome == "COMPLETED_VALID":
            usage["completed_responses"] += 1
            usage["valid_responses"] += 1
            if is_correct is False:
                usage["verified_failures"] += 1
        else:
            usage["transport_errors"] += 1
            # Explicitly NEVER refund `remaining_budget` on ambiguous timeout or transport failure

        entry = {
            "outcome": outcome,
            "is_correct": is_correct,
            "budget_refunded": False,
            "recorded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        dispatch_log[idempotency_key] = entry
        camp["modified_at_utc"] = entry["recorded_at_utc"]
        _atomic_write_json(cpath, camp)
        return {
            "recorded": True,
            "duplicate_outcome": False,
            "remaining_budget": usage["remaining_budget"],
            "outcome": entry,
        }


def transition_campaign_status(campaigns_dir: Path, campaign_id: str, action: str) -> Dict[str, Any]:
    """Support pause, resume, and cancel lifecycle transitions atomically (N11)."""
    if action not in ("pause", "resume", "cancel"):
        raise ValueError("action must be pause, resume, or cancel")
    cid = _validate_campaign_id(campaign_id)
    with _campaign_lock(campaigns_dir, cid):
        cpath, camp = _load_validated_campaign(campaigns_dir, cid)
        cur = camp["campaign_status"]
        if cur == "CANCELLED" and action == "resume":
            raise ValueError("Cannot resume a CANCELLED campaign")
        new_status = {"pause": "PAUSED", "resume": "ACTIVE_RESUMED", "cancel": "CANCELLED"}[action]
        camp["campaign_status"] = new_status
        camp["modified_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        _atomic_write_json(cpath, camp)
        return {"campaign_id": cid, "previous_status": cur, "campaign_status": new_status}


ALLOWED_EXPERIMENT_SPEC_KEYS = {
    "name",
    "weakness_type",
    "partition",
    "request_budget",
    "generation_count",
    "margin_mm",
    "notes",
    "random_seed",
}


def compile_experiment_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Strict Declarative Experiment Compiler (Directive 16 & 17 Sec 11, Gate N10).

    Enforces a strict top-level key allowlist, rejects unknown fields, nested containers,
    executable keys, NaN/Inf, oversized budgets, and unsafe path tokens.
    """
    if not isinstance(spec, dict):
        return {"compiled": False, "errors": ["Specification must be a JSON object"]}

    errors: List[str] = []
    forbidden_keys = {"code", "script", "python", "shell", "command", "eval", "exec"}
    bad_keys = sorted(forbidden_keys & set(spec.keys()))
    if bad_keys:
        errors.append(f"Forbidden executable keys rejected: {bad_keys}")

    unknown_keys = sorted(set(spec.keys()) - ALLOWED_EXPERIMENT_SPEC_KEYS - forbidden_keys)
    if unknown_keys:
        errors.append(f"Unknown fields rejected by strict schema: {unknown_keys}")

    for k, v in spec.items():
        if isinstance(v, (dict, list)):
            errors.append(f"Nested container not permitted for field '{k}'")

    name = str(spec.get("name", "")).strip()
    if not name or len(name) > 120:
        errors.append("name must be 1..120 characters")
    if any(tok in name for tok in ("..", "/", "\\")):
        errors.append("name contains unsafe path characters")

    weakness = str(spec.get("weakness_type", "clearance_boundary"))
    if weakness not in SUPPORTED_WEAKNESS_TYPES:
        errors.append(f"Unsupported weakness_type '{weakness}'")

    partition = str(spec.get("partition", "DISCOVERY"))
    if partition not in SUPPORTED_PARTITIONS:
        errors.append(f"Unsupported partition '{partition}' (must be DISCOVERY or CONFIRMATION)")

    budget = spec.get("request_budget", 24)
    if not isinstance(budget, int) or isinstance(budget, bool) or not (0 <= budget <= MAX_REQUEST_BUDGET):
        errors.append(f"request_budget must be an integer in [0, {MAX_REQUEST_BUDGET}]")

    gen_count = spec.get("generation_count", 6)
    if not isinstance(gen_count, int) or isinstance(gen_count, bool) or not (1 <= gen_count <= MAX_SYNTH_TASKS):
        errors.append(f"generation_count must be an integer in [1, {MAX_SYNTH_TASKS}]")

    margin = spec.get("margin_mm", 3.0)
    if not isinstance(margin, (int, float)) or isinstance(margin, bool) or not math.isfinite(float(margin)) or abs(float(margin)) > 100.0:
        errors.append("margin_mm must be finite and within [-100, 100]")

    notes = str(spec.get("notes", ""))[:300]
    random_seed = spec.get("random_seed", 100100)
    if not isinstance(random_seed, int) or isinstance(random_seed, bool):
        errors.append("random_seed must be an integer")

    if errors:
        return {"compiled": False, "errors": errors}

    compiled_plan = {
        "schema_version": SCHEMA_VERSION,
        "name": name,
        "weakness_type": weakness,
        "partition": partition,
        "request_budget": budget,
        "generation_count": gen_count,
        "margin_mm": float(margin),
        "notes": notes,
        "random_seed": random_seed,
        "verification_policy": "dual_independent_exact_verification",
        "live_inference_opt_in_required": True,
    }
    return {
        "compiled": True,
        "errors": [],
        "spec_hash": _compute_config_hash(compiled_plan),
        "plan": compiled_plan,
    }


def create_hypothesis(
    campaigns_dir: Path,
    campaign_id: str,
    pattern_description: str,
    physical_variable: str,
    expected_relationship: str,
    success_threshold: float = 0.7,
    min_samples: int = 4,
) -> Dict[str, Any]:
    """Freeze a pre-registered behavioral research hypothesis inside a campaign before confirmation (Directive 17 Sec 20)."""
    if not (0.0 < success_threshold <= 1.0) or not math.isfinite(success_threshold):
        raise ValueError("success_threshold must be in (0, 1]")
    if min_samples < 1:
        raise ValueError("min_samples must be >= 1")
    cid = _validate_campaign_id(campaign_id)
    hid = f"hyp-{uuid.uuid4().hex[:8]}"
    frozen_spec = {
        "pattern_description": pattern_description[:300],
        "physical_variable": physical_variable[:80],
        "expected_relationship": expected_relationship[:300],
        "success_threshold": float(success_threshold),
        "min_samples": int(min_samples),
        "scope_note": "Behavioral hypothesis only; does not claim access to internal model cognition.",
    }
    record = {
        "hypothesis_id": hid,
        "frozen": True,
        "frozen_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "frozen_spec": frozen_spec,
        "frozen_spec_hash": _compute_config_hash(frozen_spec),
        "status": "FROZEN_AWAITING_CONFIRMATION",
        "evaluation": None,
    }
    with _campaign_lock(campaigns_dir, cid):
        cpath, camp = _load_validated_campaign(campaigns_dir, cid)
        camp.setdefault("hypotheses", []).append(record)
        camp["modified_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        _atomic_write_json(cpath, camp)
    return record


def evaluate_hypothesis(
    campaigns_dir: Path,
    campaign_id: str,
    hypothesis_id: str,
    confirmation_trials: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate a frozen hypothesis on held-out confirmation trials without mutating frozen_spec (Directive 17 Sec 20)."""
    cid = _validate_campaign_id(campaign_id)
    with _campaign_lock(campaigns_dir, cid):
        cpath, camp = _load_validated_campaign(campaigns_dir, cid)
        hyps = camp.get("hypotheses", [])
        target = next((h for h in hyps if h.get("hypothesis_id") == hypothesis_id), None)
        if target is None:
            raise KeyError(f"Hypothesis '{hypothesis_id}' not found")
        if _compute_config_hash(target["frozen_spec"]) != target.get("frozen_spec_hash"):
            raise ValueError("Frozen hypothesis integrity check failed")
        valid_trials = [t for t in confirmation_trials if not t.get("transport_error")]
        matched = sum(1 for t in valid_trials if t.get("supports_hypothesis"))
        min_n = int(target["frozen_spec"]["min_samples"])
        thresh = float(target["frozen_spec"]["success_threshold"])
        rate = round(matched / len(valid_trials), 4) if valid_trials else None
        if len(valid_trials) < min_n:
            outcome = "INCONCLUSIVE"
        elif rate is not None and rate >= thresh:
            outcome = "SUPPORTED"
        else:
            outcome = "UNSUPPORTED"
        target["status"] = outcome
        target["evaluation"] = {
            "evaluated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "total_trials": len(confirmation_trials),
            "valid_trials": len(valid_trials),
            "supporting_trials": matched,
            "support_rate": rate,
            "outcome": outcome,
            "behavioral_disclaimer": "Observed behavioral outcome on confirmation trials; not a claim about internal model cognition.",
        }
        camp["modified_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        _atomic_write_json(cpath, camp)
        return target


def list_research_campaigns(campaigns_dir: Path) -> List[Dict[str, Any]]:
    if not campaigns_dir.exists():
        return []
    out = []
    for p in sorted(campaigns_dir.glob("camp-*.json"), reverse=True)[:50]:
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return out


def extract_failure_fingerprints(repo_root: Path) -> Dict[str, Any]:
    """Group genuine archived pilot failures by explicit behavioral characteristics (D04, D05, Sec 18)."""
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
        genome_cat = (
            "action_dependency_error" if "dependency" in mech
            else ("intermediate_motion_collision_error" if "rotational" in mech else "clearance_misunderstanding")
        )
        key = f"{mech}|{tpl}|{mut}"
        grp = groups.setdefault(
            key,
            {
                "fingerprint_id": f"fp-{hashlib.sha256(key.encode('utf-8')).hexdigest()[:8]}",
                "failure_genome_category": genome_cat,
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
    """Generate independently verified targeted tasks with structural SceneDNA contamination checks (D06, D07, N02)."""
    if partition not in SUPPORTED_PARTITIONS:
        raise ValueError("Synthesized tasks must target DISCOVERY or CONFIRMATION partition (FIXED is locked)")
    if weakness_type not in SUPPORTED_WEAKNESS_TYPES:
        raise ValueError(f"Unsupported weakness_type '{weakness_type}'")

    cid = _validate_campaign_id(campaign_id)
    with _campaign_lock(campaigns_dir, cid):
        cpath, camp = _load_validated_campaign(campaigns_dir, cid)
        if camp["campaign_status"] == "CANCELLED":
            raise ValueError("Cannot synthesize tasks for a CANCELLED campaign")

        limit = min(int(count), int(camp["frozen_config"]["generation_limit"]), MAX_SYNTH_TASKS)
        seed_lo, seed_hi = PARTITION_SEED_RANGES[partition]
        existing_fams: Set[str] = set(camp["partitions"]["FIXED"]["family_ids"])
        existing_fams |= set(camp["partitions"]["DISCOVERY"]["family_ids"])
        existing_fams |= set(camp["partitions"]["CONFIRMATION"]["family_ids"])

        existing_dnas: Set[str] = {
            t["scene_dna"]
            for p_name in ("FIXED", "DISCOVERY", "CONFIRMATION")
            for t in camp["partitions"][p_name].get("tasks", [])
            if t.get("scene_dna")
        }

        accepted: List[Dict[str, Any]] = []
        rejected: List[Dict[str, Any]] = []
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
                wall_h = 52.0 + (i * 6.0) + (0.0 if partition == "DISCOVERY" else 3.0)
                obs = [Cuboid3D(f"wall_{seed}", 60.0, 0.0, 10.0, 24.0, wall_h, 36.0)]
                dna = compute_3d_scene_dna(ext, obs, (0, 0, 10), (120, 0, 10))["scene_dna"]
                if dna in existing_dnas:
                    rejected.append({"seed": seed, "reason": f"Structural SceneDNA contamination ({dna})"})
                    continue
                cert = plan_certified_3d_path("payload", ext, (0, 0, 10), (120, 0, 10), obs, bounds, step_mm=20.0, clearance_mm=2.0)
                audit = verify_path_certificate(cert, ext, obs, bounds) if cert["path_positions"] else {"verified": False}
                if not audit["verified"]:
                    rejected.append({"seed": seed, "reason": "Independent path certificate audit failed"})
                    continue
                existing_dnas.add(dna)
                accepted.append({
                    "task_id": f"disc-sp-{seed}",
                    "family_id": fam_id,
                    "scene_dna": dna,
                    "partition": partition,
                    "weakness_type": weakness_type,
                    "scene_hash": cert["scene_hash"],
                    "verified_cost_mm": cert["total_declared_cost_mm"],
                    "optimality_classification": cert["optimality_classification"],
                    "independent_verified": True,
                })
            else:
                tpl_name = "battery_bay" if i % 2 == 0 else "tool_station"
                part_offset = 0.0 if partition == "DISCOVERY" else 1.25
                margin = (2.5 + part_offset + i * 0.5) if i % 2 == 0 else (-2.5 - part_offset - i * 0.5)
                world, _ = TEMPLATE_REGISTRY[tpl_name](seed, target_margin_mm=margin)
                if weakness_type == "appearance_sensitivity":
                    world, _, _ = apply_mutation(world, MutationOperator.RECOLOR, {"palette": "high_contrast"})
                dna = compute_scene_dna(world)["scene_dna"]
                if dna in existing_dnas:
                    rejected.append({"seed": seed, "reason": f"Structural SceneDNA duplicate/contamination ({dna})"})
                    continue
                aid = world.goal_action_id or world.allowed_actions[0].id
                p_res = solve_action(world, aid)
                i_res = verify_action(world, aid)
                agreed, msg, _ = check_agreement(p_res, i_res, world=world, action_id=aid)
                if not agreed or p_res.decision == SolverDecision.UNKNOWN:
                    rejected.append({"seed": seed, "reason": f"Independent verifier rejected: {msg}"})
                    continue
                existing_dnas.add(dna)
                accepted.append({
                    "task_id": f"disc-{tpl_name[:2]}-{seed}",
                    "family_id": fam_id,
                    "scene_dna": dna,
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
        _atomic_write_json(cpath, camp)

    isolation = verify_partition_isolation(camp)
    return {
        "campaign_id": cid,
        "partition": partition,
        "weakness_type": weakness_type,
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "accepted": accepted,
        "rejected": rejected,
        "partition_isolation": isolation,
    }


def verify_partition_isolation(campaign: Dict[str, Any]) -> Dict[str, Any]:
    """Verify zero family_id AND zero structural SceneDNA overlap across FIXED/DISCOVERY/CONFIRMATION (D07, N02)."""
    part_records = {
        p_name: campaign["partitions"][p_name].get("tasks", [])
        for p_name in ("FIXED", "DISCOVERY", "CONFIRMATION")
    }
    dna_check = check_cross_partition_contamination(part_records)
    f_fixed = set(campaign["partitions"]["FIXED"]["family_ids"])
    f_disc = set(campaign["partitions"]["DISCOVERY"]["family_ids"])
    f_conf = set(campaign["partitions"]["CONFIRMATION"]["family_ids"])
    ov_fd = sorted(f_fixed & f_disc)
    ov_fc = sorted(f_fixed & f_conf)
    ov_dc = sorted(f_disc & f_conf)
    clean = dna_check["clean"] and not (ov_fd or ov_fc or ov_dc)
    return {
        "isolated": clean,
        "fixed_families": len(f_fixed),
        "discovery_families": len(f_disc),
        "confirmation_families": len(f_conf),
        "family_overlaps": {"fixed_discovery": ov_fd, "fixed_confirmation": ov_fc, "discovery_confirmation": ov_dc},
        "scene_dna_check": dna_check,
    }


def compute_discovery_comparison_metrics(
    targeted_records: List[Dict[str, Any]],
    random_records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute fair exploratory discovery vs random baseline metrics (D09, N09)."""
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
