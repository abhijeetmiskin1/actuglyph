"""Physics Eclipse 2.0 (Nonmonotonic-Safe Boundary Intelligence), Evidence-Backed Intelligence Atlas & Research Capsule 2.0 (Directive 16 & 17, N05, N12, N15).

- `wilson_ci_95`: Asymptotic 95% Wilson score confidence interval (explicitly NOT an exact Clopper-Pearson binomial CI).
- `discover_decision_boundary` (N05): Coarse uniform grid scan (`grid_samples=9`) detecting all feasible/blocked
  transition intervals and nonmonotonicity before bisecting the primary transition, explicitly noting finite-grid scope.
- `build_intelligence_atlas` (N12): Aggregates real archived pilot & benchmark artifacts with Wilson score 95% CIs
  and explicit `NOT_EVALUATED` markers (never fabricates model scores).
- `export_research_capsule` & `verify_research_capsule` (N15): Research Capsule 2.0 explicitly distinguishing
  `format_valid`, `hashes_match`, `physical_proof_valid`, and `reproducible_generation` so tampered geometry or
  verdicts fail even when an attacker recomputes SHA-256 checksums.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from actuglyph import __version__
from actuglyph.domain import to_jsonable
from actuglyph.geometry import solve_action
from actuglyph.twin.scene_dna import compute_scene_dna
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY


def wilson_ci_95(successes: int, total: int) -> Optional[Tuple[float, float]]:
    """Asymptotic 95% Wilson score confidence interval (z=1.96; NOT an exact Clopper-Pearson binomial interval; assumes independent trials)."""
    if total <= 0:
        return None
    z = 1.96
    p = successes / float(total)
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def discover_decision_boundary(
    template: str = "battery_bay",
    seed: int = 42,
    lo_margin_mm: float = -12.0,
    hi_margin_mm: float = 12.0,
    tolerance_mm: float = 0.25,
    visual_sep_mm: float = 2.0,
    max_iters: int = 16,
    grid_samples: int = 9,
) -> Dict[str, Any]:
    """Coarse grid scan + bisection to locate physical decision boundaries without blindly assuming global monotonicity (Directive 17 Sec 14, N05)."""
    if template not in TEMPLATE_REGISTRY or template == "service_assembly":
        raise ValueError(f"Template '{template}' does not support continuous margin bracketing")
    if not (math.isfinite(lo_margin_mm) and math.isfinite(hi_margin_mm)) or lo_margin_mm >= hi_margin_mm:
        raise ValueError("Require finite lo_margin_mm < hi_margin_mm")
    if grid_samples < 2 or grid_samples > 65:
        raise ValueError("grid_samples must be in [2, 65]")

    gen = TEMPLATE_REGISTRY[template]

    def _eval_margin(m: float) -> Tuple[str, bool, Any]:
        w, q = gen(seed, target_margin_mm=m)
        aid = w.goal_action_id or w.allowed_actions[0].id
        p = solve_action(w, aid)
        i = verify_action(w, aid)
        agreed, _, _ = check_agreement(p, i, world=w, action_id=aid)
        return (p.decision.value if agreed else "UNKNOWN"), agreed, (w, q)

    # Phase 1: Coarse uniform grid scan to detect multiple transitions / nonmonotonicity
    step = (hi_margin_mm - lo_margin_mm) / float(grid_samples - 1)
    grid_points: List[Dict[str, Any]] = []
    probes = 0
    for idx in range(grid_samples):
        m = round(lo_margin_mm + idx * step, 4)
        dec, ok, _ = _eval_margin(m)
        probes += 1
        grid_points.append({"margin_mm": m, "decision": dec, "agreed": ok})

    valid_pts = [g for g in grid_points if g["agreed"] and g["decision"] != "UNKNOWN"]
    transitions: List[Dict[str, Any]] = []
    for a, b in zip(valid_pts, valid_pts[1:]):
        if a["decision"] != b["decision"]:
            transitions.append({
                "lo_mm": a["margin_mm"],
                "hi_mm": b["margin_mm"],
                "lo_decision": a["decision"],
                "hi_decision": b["decision"],
            })

    if not transitions:
        return {
            "bracketed": False,
            "grid_samples": grid_samples,
            "transition_intervals": [],
            "monotonic_on_grid": True,
            "scope_note": "Finite grid scan only; not an exhaustive continuous-space proof.",
            "reason": "No decision transition detected across sampled grid",
        }

    monotonic_on_grid = len(transitions) == 1
    primary = transitions[0]
    lo, hi = float(primary["lo_mm"]), float(primary["hi_mm"])
    dec_lo = primary["lo_decision"]

    # Phase 2: Bisection within the primary bracketed transition interval
    for _ in range(max_iters):
        if hi - lo <= tolerance_mm:
            break
        mid = 0.5 * (lo + hi)
        dec_m, ok_m, _ = _eval_margin(mid)
        probes += 1
        if not ok_m or dec_m == "UNKNOWN":
            break
        if dec_m == dec_lo:
            lo = mid
        else:
            hi = mid

    threshold = round(0.5 * (lo + hi), 4)
    blocked_m = round(threshold - visual_sep_mm, 4)
    feasible_m = round(threshold + visual_sep_mm, 4)
    b_dec, b_ok, (w_b, _) = _eval_margin(blocked_m)
    f_dec, f_ok, (w_f, _) = _eval_margin(feasible_m)

    return {
        "bracketed": True,
        "template": template,
        "seed": seed,
        "grid_samples": grid_samples,
        "monotonic_on_grid": monotonic_on_grid,
        "transition_intervals": transitions,
        "scope_note": "Verified on finite grid + bisection bracket; not an exhaustive continuous-space proof.",
        "estimated_threshold_mm": threshold,
        "bracket_interval_mm": [round(lo, 4), round(hi, 4)],
        "probes_executed": probes,
        "visual_separation_mm": visual_sep_mm,
        "blocked_example": {
            "margin_mm": blocked_m,
            "decision": b_dec,
            "independent_agreed": b_ok,
            "scene_dna": compute_scene_dna(w_b)["scene_dna"],
        },
        "feasible_example": {
            "margin_mm": feasible_m,
            "decision": f_dec,
            "independent_agreed": f_ok,
            "scene_dna": compute_scene_dna(w_f)["scene_dna"],
        },
    }


def build_intelligence_atlas(repo_root: Path) -> Dict[str, Any]:
    """Build real evidence-backed Intelligence Atlas with asymptotic Wilson score 95% CIs (Directive 16 & 17, N12)."""
    pilot_eval = repo_root / "runs" / "pilot" / "evaluation_gemini.jsonl"
    pilot_priv = repo_root / "runs" / "pilot" / "private" / "tasks.jsonl"
    task_meta: Dict[str, Dict[str, Any]] = {}
    if pilot_priv.exists():
        for line in pilot_priv.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                task_meta[r.get("task_id", "")] = r

    dimensions: Dict[str, Dict[str, Any]] = {}
    total_req = 0
    total_valid = 0
    total_correct = 0
    total_429 = 0

    if pilot_eval.exists():
        for line in pilot_eval.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            total_req += 1
            tid = r.get("task_id", "")
            mech = str(task_meta.get(tid, {}).get("mechanism") or r.get("mechanism") or "unknown")
            dim = dimensions.setdefault(mech, {"requested": 0, "valid": 0, "correct": 0, "transport_errors": 0})
            dim["requested"] += 1
            if r.get("error") or r.get("transport_error") or (r.get("parsed_answer") is None and r.get("http_status") == 429):
                dim["transport_errors"] += 1
                total_429 += 1
                continue
            dim["valid"] += 1
            total_valid += 1
            if r.get("is_correct") or (r.get("parsed_answer") and r.get("parsed_answer") == r.get("reference_answer")):
                dim["correct"] += 1
                total_correct += 1

    atlas_rows = []
    for mech, d in sorted(dimensions.items()):
        atlas_rows.append({
            "dimension": mech,
            "partition": "PILOT_RECORDED_REAL_INFERENCE",
            "model": "gemini:gemini-3.5-flash-lite",
            "requested": d["requested"],
            "valid": d["valid"],
            "correct": d["correct"],
            "transport_errors": d["transport_errors"],
            "valid_accuracy": round(d["correct"] / d["valid"], 4) if d["valid"] else None,
            "valid_wilson_95_ci": wilson_ci_95(d["correct"], d["valid"]),
        })

    for label, path_str in (
        ("spatial_planning_3d_28_tasks", "runs/spatial-benchmark/manifest.json"),
        ("multiview_active_perception_24_tasks", "runs/multiview-spatial-v1/manifest.json"),
    ):
        mp = repo_root / path_str
        n_tasks = json.loads(mp.read_text(encoding="utf-8")).get("task_count", 0) if mp.exists() else 0
        atlas_rows.append({
            "dimension": label,
            "partition": "BENCHMARK_READY_NOT_YET_EVALUATED",
            "model": "NOT_EVALUATED",
            "requested": 0,
            "available_verified_tasks": n_tasks,
            "valid": 0,
            "correct": 0,
            "valid_accuracy": None,
            "valid_wilson_95_ci": None,
        })

    return {
        "atlas_version": __version__,
        "evidence_basis": "GENUINE_ARCHIVED_ARTIFACTS_ONLY",
        "ci_method": "wilson_score_asymptotic_95",
        "ci_note": "Asymptotic Wilson score intervals assuming independent trials; family-clustered CIs require larger multi-family cohorts.",
        "historical_pilot_summary": {
            "model": "gemini:gemini-3.5-flash-lite",
            "requested": total_req,
            "valid": total_valid,
            "correct": total_correct,
            "transport_errors": total_429,
            "completion_aware_accuracy": round(total_correct / total_req, 4) if total_req else None,
            "valid_accuracy": round(total_correct / total_valid, 4) if total_valid else None,
            "valid_wilson_95_ci": wilson_ci_95(total_correct, total_valid),
        },
        "dimensions": atlas_rows,
    }


def export_research_capsule(
    template: str = "battery_bay",
    seed: int = 42,
    target_margin_mm: float = 6.0,
    source_revision: str = "unknown",
) -> Dict[str, Any]:
    """Export a standalone reproducible Research Capsule 2.0 separating public evidence from private proof (N15)."""
    if template not in TEMPLATE_REGISTRY:
        raise ValueError(f"Unknown template '{template}'")
    gen = TEMPLATE_REGISTRY[template]
    world, question = gen(seed) if template == "service_assembly" else gen(seed, target_margin_mm=target_margin_mm)
    aid = world.goal_action_id or world.allowed_actions[0].id
    p_res = solve_action(world, aid)
    i_res = verify_action(world, aid)
    agreed, agree_msg, _ = check_agreement(p_res, i_res, world=world, action_id=aid)
    dna = compute_scene_dna(world)

    public_evidence = {
        "template": template,
        "seed": seed,
        "target_margin_mm": target_margin_mm,
        "question_id": question.question_id,
        "options": [{"id": o.id, "text": o.text} for o in question.options],
    }
    private_proof = {
        "canonical_world": to_jsonable(world),
        "scene_dna": dna["scene_dna"],
        "action_id": aid,
        "primary_decision": p_res.decision.value,
        "independent_decision": i_res.decision.value,
        "agreed": agreed,
        "agreement_note": agree_msg,
    }
    pub_sha = hashlib.sha256(json.dumps(public_evidence, sort_keys=True).encode("utf-8")).hexdigest()
    priv_sha = hashlib.sha256(json.dumps(private_proof, sort_keys=True).encode("utf-8")).hexdigest()

    return {
        "capsule_version": "2.0.0",
        "actuglyph_version": __version__,
        "source_revision": source_revision,
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "public_evidence": public_evidence,
        "private_proof": private_proof,
        "checksums": {"public_sha256": pub_sha, "private_sha256": priv_sha},
        "trust_model_note": "Checksums verify accidental corruption only; physical validity is independently re-proved by dual exact solvers during verify_research_capsule().",
    }


def verify_research_capsule(capsule: Dict[str, Any]) -> Dict[str, Any]:
    """Independently re-verify a Research Capsule 2.0 (format, checksums, reproducible generation, and physical proof).

    Even if an attacker tampers with `private_proof.primary_decision` OR geometry AND recomputes SHA-256
    checksums so `hashes_match=True`, `physical_proof_valid` and `verified` still return False because the
    checker independently regenerates the scene and re-runs both exact solvers.
    """
    errors: List[str] = []
    if not isinstance(capsule, dict):
        return {
            "verified": False,
            "format_valid": False,
            "hashes_match": False,
            "reproducible_generation": False,
            "physical_proof_valid": False,
            "errors": ["Capsule must be a JSON object"],
        }

    pub = capsule.get("public_evidence")
    priv = capsule.get("private_proof")
    cks = capsule.get("checksums")
    format_valid = isinstance(pub, dict) and isinstance(priv, dict) and isinstance(cks, dict)
    if not format_valid:
        return {
            "verified": False,
            "format_valid": False,
            "hashes_match": False,
            "reproducible_generation": False,
            "physical_proof_valid": False,
            "errors": ["Missing required capsule sections (public_evidence, private_proof, checksums)"],
        }

    pub_ok = hashlib.sha256(json.dumps(pub, sort_keys=True).encode("utf-8")).hexdigest() == cks.get("public_sha256")
    priv_ok = hashlib.sha256(json.dumps(priv, sort_keys=True).encode("utf-8")).hexdigest() == cks.get("private_sha256")
    hashes_match = pub_ok and priv_ok
    if not pub_ok:
        errors.append("public_evidence SHA-256 mismatch")
    if not priv_ok:
        errors.append("private_proof SHA-256 mismatch")

    tpl = pub.get("template")
    if tpl not in TEMPLATE_REGISTRY:
        errors.append(f"Unknown template '{tpl}'")
        return {
            "verified": False,
            "format_valid": True,
            "hashes_match": hashes_match,
            "reproducible_generation": False,
            "physical_proof_valid": False,
            "errors": errors,
        }

    try:
        gen = TEMPLATE_REGISTRY[tpl]
        w, _ = gen(pub["seed"]) if tpl == "service_assembly" else gen(pub["seed"], target_margin_mm=pub["target_margin_mm"])
        aid = w.goal_action_id or w.allowed_actions[0].id
        p = solve_action(w, aid)
        i = verify_action(w, aid)
        agreed, _, _ = check_agreement(p, i, world=w, action_id=aid)
        replayed_dna = compute_scene_dna(w)["scene_dna"]
    except Exception as exc:
        errors.append(f"Deterministic regeneration failed: {exc}")
        return {
            "verified": False,
            "format_valid": True,
            "hashes_match": hashes_match,
            "reproducible_generation": False,
            "physical_proof_valid": False,
            "errors": errors,
        }

    reproducible_generation = replayed_dna == priv.get("scene_dna")
    if not reproducible_generation:
        errors.append("Replayed SceneDNA does not match capsule private_proof")

    physical_proof_valid = (
        bool(agreed)
        and p.decision.value == priv.get("primary_decision")
        and i.decision.value == priv.get("independent_decision")
        and reproducible_generation
    )
    if not agreed:
        errors.append("Replayed dual verifiers disagreed")
    if p.decision.value != priv.get("primary_decision") or i.decision.value != priv.get("independent_decision"):
        errors.append("Replayed physical verdict does not match capsule private_proof")

    return {
        "verified": format_valid and hashes_match and reproducible_generation and physical_proof_valid,
        "format_valid": format_valid,
        "hashes_match": hashes_match,
        "reproducible_generation": reproducible_generation,
        "physical_proof_valid": physical_proof_valid,
        "errors": errors,
        "replayed_decision": p.decision.value,
        "replayed_scene_dna": replayed_dna,
    }
