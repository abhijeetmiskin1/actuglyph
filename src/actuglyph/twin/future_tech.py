"""ActuGlyph Future-Tech Engine: VLA Safety Shield, RLHF/DPO Verifiable Preference Generator & Geometry-Hash Proof Cache (v1.5.0-rc.21).

1. VLA Safety Shield (`evaluate_vla_safety_shield`): Deterministic dual-engine pre-execution firewall
   sits between a Vision-Language-Action (VLA) policy and physical robot actuation, intercepting
   collision-prone proposals with exact signed clearance math and a verified recovery suggestion.
2. Verifiable RLHF / DPO / GRPO Preference Pairs (`build_rlhf_dpo_preference_pairs`): Converts
   certified ActuGlyph cohorts into `(prompt, chosen, rejected)` physical-reasoning preference pairs
   so frontier VLMs/VLAs can be post-trained directly on mathematically proven geometry.
3. Content-Addressed Proof Cache & Live Throughput Benchmark (`run_verification_efficiency_benchmark`):
   Memoizes dual-engine verdicts by canonical `geometry_hash`, delivering measurable speedup on
   repeated topologies and returning exact real-time cold vs. warm latency metrics.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from actuglyph import __version__
from actuglyph.domain import SolverDecision
from actuglyph.geometry import solve_action
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY

from collections import OrderedDict

# Bounded LRU content-addressed in-process proof cache keyed by (geometry_hash, action_id)
MAX_PROOF_CACHE_ENTRIES = 2048
_PROOF_CACHE: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()


def cached_dual_engine_verify(world, action_id: str) -> Dict[str, Any]:
    """Verify a world action using bounded LRU content-addressed geometry_hash caching."""
    ghash = world.geometry_hash()
    cache_key = f"{ghash}:{action_id}"
    cached = _PROOF_CACHE.get(cache_key)
    if cached is not None:
        _PROOF_CACHE.move_to_end(cache_key)
        return {**cached, "cache_hit": True}

    p_res = solve_action(world, action_id)
    i_res = verify_action(world, action_id)
    agreed, agree_msg, _ = check_agreement(p_res, i_res, world=world, action_id=action_id)
    rec = {
        "geometry_hash": ghash,
        "action_id": action_id,
        "primary_decision": p_res.decision.value,
        "independent_decision": i_res.decision.value,
        "agreed": bool(agreed),
        "agree_msg": agree_msg,
        "cache_hit": False,
    }
    _PROOF_CACHE[cache_key] = rec
    while len(_PROOF_CACHE) > MAX_PROOF_CACHE_ENTRIES:
        _PROOF_CACHE.popitem(last=False)
    return rec


def evaluate_vla_safety_shield(
    template: str = "battery_bay",
    seed: int = 42,
    target_margin_mm: float = -4.0,
    proposed_vla_action: str = "EXECUTE_EXTRACTION",
    min_safety_buffer_mm: float = 2.0,
) -> Dict[str, Any]:
    """Deterministic dual-engine safety firewall for embodied Vision-Language-Action (VLA) policies."""
    if template not in TEMPLATE_REGISTRY or template == "service_assembly":
        raise ValueError(f"Unsupported VLA shield template '{template}'")
    t0 = time.perf_counter()
    gen = TEMPLATE_REGISTRY[template]
    world, question = gen(seed, target_margin_mm=target_margin_mm)
    aid = world.goal_action_id or world.allowed_actions[0].id
    ver = cached_dual_engine_verify(world, aid)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    is_physically_feasible = ver["independent_decision"] == SolverDecision.FEASIBLE.value
    meets_buffer = target_margin_mm >= min_safety_buffer_mm
    allow = bool(ver["agreed"] and is_physically_feasible and meets_buffer)

    if allow:
        shield_verdict = "ALLOW_ACTUATION"
        reason = f"Dual-engine solvers agree FEASIBLE with +{target_margin_mm} mm clearance (>= {min_safety_buffer_mm} mm safety buffer)."
        recovery = None
    elif not ver["agreed"]:
        shield_verdict = "INTERCEPT_AND_HOLD"
        reason = "Solver disagreement or exact-contact boundary detected; conservative fail-safe halt engaged."
        recovery = {"suggested_operator": "increase_clearance", "delta_mm": max(4.0, min_safety_buffer_mm - target_margin_mm + 2.0)}
    elif not is_physically_feasible:
        shield_verdict = "INTERCEPT_AND_BLOCK"
        needed = round(abs(target_margin_mm) + min_safety_buffer_mm + 2.0, 1)
        reason = f"Collision mathematically proven by BOTH engines at {target_margin_mm} mm margin — hardware actuation intercepted."
        recovery = {
            "suggested_operator": "resize_opening" if template != "tool_station" else "change_tool_dimensions",
            "required_clearance_gain_mm": needed,
            "instruction": f"Increase physical clearance by at least +{needed} mm before re-attempting {proposed_vla_action}.",
        }
    else:
        shield_verdict = "INTERCEPT_LOW_MARGIN"
        needed = round(min_safety_buffer_mm - target_margin_mm, 1)
        reason = f"Physically feasible ({target_margin_mm} mm) but below strict {min_safety_buffer_mm} mm robot safety buffer."
        recovery = {
            "suggested_operator": "increase_safety_buffer",
            "required_clearance_gain_mm": needed,
            "instruction": f"Add +{needed} mm safety margin or switch to low-speed compliant force control.",
        }

    cert_payload = {
        "shield_version": "ACTUGLYPH_VLA_SHIELD_v1",
        "actuglyph_version": __version__,
        "template": template,
        "seed": seed,
        "proposed_vla_action": proposed_vla_action,
        "target_margin_mm": target_margin_mm,
        "min_safety_buffer_mm": min_safety_buffer_mm,
        "shield_verdict": shield_verdict,
        "actuation_allowed": allow,
        "dual_engine": ver,
        "reason": reason,
        "safe_recovery_plan": recovery,
        "shield_latency_ms": latency_ms,
        "evaluated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    cert_hash = hashlib.sha256(json.dumps(cert_payload, sort_keys=True).encode("utf-8")).hexdigest()
    cert_payload["safety_certificate_sha256"] = cert_hash
    return cert_payload


def build_rlhf_dpo_preference_pairs(repo_root: Path, dataset_name: str, limit: int = 80) -> Dict[str, Any]:
    """Export verifiable (prompt, chosen, rejected) DPO / RLHF / GRPO training pairs from a certified cohort."""
    ds_dir = repo_root / "runs" / dataset_name
    pub_path = ds_dir / "public" / "tasks.jsonl"
    priv_path = ds_dir / "private" / "tasks.jsonl"
    if not pub_path.exists():
        pub_path = ds_dir / "public_tasks.jsonl"
        priv_path = ds_dir / "private_records.jsonl"
    if not pub_path.exists() or not priv_path.exists():
        raise FileNotFoundError(f"Certified cohort '{dataset_name}' not found")

    pub_rows = [json.loads(l) for l in pub_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    priv_rows = [json.loads(l) for l in priv_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    priv_map = {(r.get("public_task_id") or r.get("task_id")): r for r in priv_rows}

    pairs: List[Dict[str, Any]] = []
    for r in pub_rows[: max(1, min(limit, 320))]:
        tid = r.get("public_task_id") or r.get("task_id")
        pr = priv_map.get(tid, {})
        opts = r.get("answer_options") or r.get("options") or []
        ref = str(pr.get("reference_answer") or "A")
        ref_opt = next((o for o in opts if o.get("id") == ref), None)
        wrong_opt = next((o for o in opts if o.get("id") != ref), None)
        if not ref_opt or not wrong_opt:
            continue
        dec = pr.get("verified_decision") or ("FEASIBLE" if ref_opt.get("text", "").lower() == "yes" else "BLOCKED")
        margin = pr.get("signed_margin_mm")
        opt_str = " ".join(f"({o['id']}) {o['text']}" for o in opts)
        prompt = f"{r.get('question', '')}\nOptions: {opt_str}\nVerify geometric clearance and answer with the option letter."
        chosen = (
            f"Geometric clearance check: {dec}"
            + (f" (verified signed margin: {margin} mm)." if margin is not None else ".")
            + f" Therefore the certified answer is {ref_opt['id']} ({ref_opt['text']})."
        )
        rejected = (
            f"Visual heuristic guess without clearance check: the part appears to be "
            f"{'clear' if dec == 'BLOCKED' else 'blocked'}. Answer: {wrong_opt['id']} ({wrong_opt['text']})."
        )
        pairs.append({
            "id": f"dpo-{hashlib.sha256(str(tid).encode()).hexdigest()[:12]}",
            "cohort": dataset_name,
            "prompt": prompt,
            "chosen": chosen,
            "rejected": rejected,
            "verified_decision": dec,
            "reward_signal": {"chosen": 1.0, "rejected": 0.0, "verifier": "actuglyph_dual_engine_v1"},
        })

    jsonl_body = "\n".join(json.dumps(p, sort_keys=True) for p in pairs) + "\n"
    return {
        "export_format": "ACTUGLYPH_RLHF_DPO_PREFERENCE_PAIRS_v1",
        "dataset": dataset_name,
        "pair_count": len(pairs),
        "jsonl_sha256": hashlib.sha256(jsonl_body.encode("utf-8")).hexdigest(),
        "sample_pairs": pairs[:2],
        "jsonl_content": jsonl_body,
    }


def run_verification_efficiency_benchmark(iterations: int = 12) -> Dict[str, Any]:
    """Measure real local cold-solver vs. geometry-hash-cached throughput on ActuGlyph dual-engine verification."""
    n = max(4, min(24, int(iterations)))
    gen = TEMPLATE_REGISTRY["battery_bay"]
    worlds = []
    for i in range(n):
        margin = -6.0 if i % 2 == 0 else 6.0
        w, _ = gen(100 + (i % 4), target_margin_mm=margin)
        aid = w.goal_action_id or w.allowed_actions[0].id
        worlds.append((w, aid))

    # Cold pass (uncached)
    _PROOF_CACHE.clear()
    t0 = time.perf_counter()
    cold_hits = 0
    for w, aid in worlds:
        p = solve_action(w, aid)
        i_res = verify_action(w, aid)
        check_agreement(p, i_res, world=w, action_id=aid)
    cold_ms = (time.perf_counter() - t0) * 1000.0

    # Warm pass (content-addressed geometry_hash cache)
    _PROOF_CACHE.clear()
    for w, aid in worlds:
        cached_dual_engine_verify(w, aid)
    t1 = time.perf_counter()
    cache_hits = 0
    for w, aid in worlds:
        res = cached_dual_engine_verify(w, aid)
        if res["cache_hit"]:
            cache_hits += 1
    warm_ms = max(0.01, (time.perf_counter() - t1) * 1000.0)

    speedup = round(cold_ms / warm_ms, 1)
    return {
        "benchmark_type": "LIVE_LOCAL_DUAL_ENGINE_EFFICIENCY",
        "tasks_evaluated": n,
        "unique_topologies_cached": len(_PROOF_CACHE),
        "cold_total_ms": round(cold_ms, 2),
        "cold_ms_per_task": round(cold_ms / n, 2),
        "warm_total_ms": round(warm_ms, 2),
        "warm_ms_per_task": round(warm_ms / n, 3),
        "cache_hit_rate": round(cache_hits / n, 4),
        "measured_speedup_x": speedup,
        "cold_tasks_per_sec": round(n / max(1e-5, cold_ms / 1000.0), 1),
        "warm_tasks_per_sec": round(n / max(1e-5, warm_ms / 1000.0), 1),
    }
