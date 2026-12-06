"""Research Studio Pro backend API routes (real evidence, paginated datasets, failure microscope, CausalMatrix, ActionReplay)."""

from __future__ import annotations

import base64
import json
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from actuglyph import __version__
from actuglyph.datasets import verify_dataset
from actuglyph.domain import SolverDecision, to_jsonable
from actuglyph.metrics import audit_structural_diversity, compute_evaluation_metrics
from actuglyph.mutations import build_factorial_family
from actuglyph.planner.replay import replay_plan
from actuglyph.render import render_public_png
from actuglyph.verifier import verify_action
from actuglyph.worlds import generate_composed_wrench_and_extract, generate_service_assembly
from actuglyph.worlds.structural_catalog import verify_composed_mechanism_necessity

router = APIRouter(tags=["Research Studio Pro"])

REPO_ROOT = Path(__file__).resolve().parents[3]
RUNS_DIR = REPO_ROOT / "runs"
VER_DIR = REPO_ROOT / "verification"

ALLOWED_EVIDENCE: Dict[str, Path] = {
    "research_report": REPO_ROOT / "docs" / "submission" / "RESEARCH_REPORT.md",
    "acceptance_matrix": REPO_ROOT / "docs" / "submission" / "ACCEPTANCE_MATRIX_v1.0.0.md",
    "submission_checklist": REPO_ROOT / "docs" / "submission" / "historical" / "FINAL_SUBMISSION_CHECKLIST_v1.0.0.md",
    "presentation_outline": REPO_ROOT / "docs" / "submission" / "PRESENTATION_OUTLINE.md",
    "demo_script": REPO_ROOT / "docs" / "submission" / "DEMO_SCRIPT.md",
    "jury_qa": REPO_ROOT / "docs" / "submission" / "JURY_QA.md",
    "release_validation": REPO_ROOT / "docs" / "evaluation" / "RELEASE_VALIDATION.md",
    "release_provenance": REPO_ROOT / "docs" / "release" / "RELEASE_PROVENANCE.md",
    "v1_acceptance": VER_DIR / "v1.0.0-acceptance.json",
    "performance_baseline": VER_DIR / "performance-v1.0.0-rc.2.json",
    "live_failure_investigation": VER_DIR / "live-failure-investigation-v1.0.0.json",
    "fingerprint": VER_DIR / "physical-intelligence-fingerprint-v1.0.0.json",
    "human_disagreement_audit": VER_DIR / "human-disagreement-audit-v1.1.0.json",
    "integrated_demo": VER_DIR / "integrated-demo-v1.0.0-rc.3.json",
    "pilot_report": RUNS_DIR / "pilot" / "REPORT_gemini_3_5_flash_lite.md",
}


class CausalMatrixRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    margin_magnitude_mm: float = 6.0


class ActionReplayRequest(BaseModel):
    seed: int = 44
    bracket_blocks: bool = True
    plan_action_ids: List[str] = ["release_f1", "remove_bracket_b1", "extract_module_m1"]


class ComposedRequest(BaseModel):
    seed: int = 4242
    wrench_blocked: bool = True


def _safe_name(val: str) -> str:
    if not val or "/" in val or "\\" in val or ".." in val:
        raise HTTPException(status_code=400, detail="Invalid identifier")
    return val


ALL_COHORTS = (
    "smoke",
    "pilot",
    "fixed-320",
    "structural-generalization",
    "compositional-physics-v1",
    "compositional-physics-v2",
    "compositional-physics-v3-clean",
    "compositional-physics-v3.1-debiased",
)


@router.get("/v1/studio/overview")
def studio_overview() -> Dict[str, Any]:
    datasets = []
    total_verified_tasks = 0
    for name in ALL_COHORTS:
        d = RUNS_DIR / name
        mpath = d / "manifest.json"
        if mpath.exists():
            m = json.loads(mpath.read_text(encoding="utf-8"))
            acc = int(m.get("accepted_tasks", 0))
            total_verified_tasks += acc
            datasets.append(
                {
                    "name": name,
                    "dataset_id": m.get("dataset_id") or m.get("benchmark_id") or name,
                    "accepted_tasks": acc,
                    "families": len(m.get("family_ids", [])) or int(m.get("canonical_core_topologies", 0) or m.get("unique_core_physical_structures", 0)),
                    "manifest_sha256": (m.get("manifest_sha256") or m.get("public_tasks_sha256") or "")[:16],
                    "created_at_utc": m.get("created_at_utc", ""),
                    "vnas": m.get("visual_necessity_anti_shortcut_score"),
                }
            )

    eval_path = RUNS_DIR / "pilot" / "evaluation_gemini.jsonl"
    eval_metrics = compute_evaluation_metrics(RUNS_DIR / "pilot", eval_path) if eval_path.exists() else None

    fp_path = VER_DIR / "physical-intelligence-fingerprint-v1.0.0.json"
    fp = json.loads(fp_path.read_text(encoding="utf-8")) if fp_path.exists() else None

    sg_path = RUNS_DIR / "structural-generalization" / "structural_generalization_report.json"
    sg = json.loads(sg_path.read_text(encoding="utf-8")) if sg_path.exists() else None

    human_audit = studio_human_disagreements()

    return {
        "version": __version__,
        "total_verified_tasks": total_verified_tasks,
        "datasets": datasets,
        "structural_generalization_core_structures": sg["diversity_audit"]["unique_core_physical_structures"] if sg else 0,
        "structural_generalization_dependency_graphs": sg["diversity_audit"]["unique_dependency_graphs"] if sg else 0,
        "real_evaluation_present": bool(eval_metrics and not eval_metrics.get("contains_mock", False)),
        "real_evaluation_summary": eval_metrics,
        "fingerprint_reporting_tiers": fp.get("reporting_tiers") if fp else None,
        "human_review_summary": {
            "total_submitted": human_audit["total_submitted"],
            "unique_reviewers": len(human_audit["unique_reviewers"]),
            "agreement_rate": human_audit["agreement_rate"],
            "statuses": human_audit["statuses"],
        },
    }


_DIVERSITY_CACHE: Dict[str, tuple[int, Dict[str, Any]]] = {}


def _cached_diversity(name: str, d: Path) -> Dict[str, Any]:
    priv = d / "private" / "tasks.jsonl"
    if not priv.exists():
        return {}
    mtime_ns = priv.stat().st_mtime_ns
    hit = _DIVERSITY_CACHE.get(name)
    if hit is not None and hit[0] == mtime_ns:
        return hit[1]
    div = audit_structural_diversity(d)
    _DIVERSITY_CACHE[name] = (mtime_ns, div)
    return div


@router.get("/v1/studio/datasets")
def studio_datasets() -> Dict[str, Any]:
    items = []
    for name in ALL_COHORTS:
        d = RUNS_DIR / name
        mpath = d / "manifest.json"
        if not mpath.exists():
            continue
        m = json.loads(mpath.read_text(encoding="utf-8"))
        div = _cached_diversity(name, d)
        items.append(
            {
                "name": name,
                "dataset_id": m.get("dataset_id") or m.get("benchmark_id") or name,
                "generator_version": m.get("generator_version") or m.get("actuglyph_version"),
                "created_at_utc": m.get("created_at_utc"),
                "accepted_tasks": m.get("accepted_tasks", 0),
                "families": len(m.get("family_ids", [])) or int(m.get("canonical_core_topologies", 0) or m.get("unique_core_physical_structures", 0)),
                "mechanisms": m.get("mechanism_counts", {}),
                "manifest_sha256": m.get("manifest_sha256") or m.get("public_tasks_sha256") or "",
                "vnas": m.get("visual_necessity_anti_shortcut_score"),
                "shortcut_classification": m.get("shortcut_audit_classification"),
                "diversity": div,
            }
        )
    return {"datasets": items}


@router.get("/v1/studio/datasets/{dataset_name}/tasks")
def studio_dataset_tasks(
    dataset_name: str,
    page: int = 1,
    page_size: int = 12,
    mechanism: str = "",
    q: str = "",
) -> Dict[str, Any]:
    dname = _safe_name(dataset_name)
    pub_path = RUNS_DIR / dname / "public" / "tasks.jsonl"
    is_compositional = False
    if not pub_path.exists():
        pub_path = RUNS_DIR / dname / "public_tasks.jsonl"
        is_compositional = True
    if not pub_path.exists():
        raise HTTPException(status_code=404, detail="Dataset public tasks not found")

    page = max(1, page)
    page_size = max(1, min(page_size, 48))
    rows = [json.loads(l) for l in pub_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    if mechanism:
        rows = [r for r in rows if (r.get("mechanism") or r.get("mechanism_family") or "compositional_physics") == mechanism]
    if q:
        ql = q.strip().lower()
        rows = [
            r for r in rows
            if ql in (r.get("task_id") or r.get("public_task_id") or "").lower()
            or ql in (r.get("question") or "").lower()
        ]

    total = len(rows)
    start = (page - 1) * page_size
    sliced = rows[start : start + page_size]
    public_items = []
    for r in sliced:
        tid = r.get("task_id") or r.get("public_task_id") or "task"
        img_name = Path(r.get("image_relpath", "")).name if r.get("image_relpath") else ""
        public_items.append(
            {
                "task_id": tid,
                "mechanism": r.get("mechanism") or r.get("mechanism_family") or "compositional_physics",
                "question": r.get("question", ""),
                "options": r.get("options") or r.get("answer_options") or [],
                "image_sha256": r.get("image_sha256", ""),
                "image_url": f"/v1/studio/datasets/{dname}/images/{img_name}" if img_name and not is_compositional else "",
                "partition": r.get("partition"),
            }
        )
    return {"dataset": dname, "page": page, "page_size": page_size, "total": total, "items": public_items}


@router.get("/v1/studio/datasets/{dataset_name}/images/{filename}")
def studio_dataset_image(dataset_name: str, filename: str) -> FileResponse:
    dname = _safe_name(dataset_name)
    fname = _safe_name(filename)
    img_path = (RUNS_DIR / dname / "public" / "images" / fname).resolve()
    if not str(img_path).startswith(str((RUNS_DIR / dname / "public" / "images").resolve())) or not img_path.exists():
        raise HTTPException(status_code=404, detail="Public task image not found")
    return FileResponse(str(img_path), media_type="image/png")


@router.post("/v1/studio/datasets/{dataset_name}/verify")
def studio_verify_dataset(dataset_name: str) -> Dict[str, Any]:
    dname = _safe_name(dataset_name)
    ds_dir = RUNS_DIR / dname
    if not (ds_dir / "manifest.json").exists():
        raise HTTPException(status_code=404, detail="Dataset not found")
    rep = verify_dataset(ds_dir)
    return {
        "dataset": dname,
        "passed": rep.passed,
        "checked_tasks": rep.checked_tasks,
        "checked_certificates": rep.checked_certificates,
        "errors": list(rep.errors),
    }


@router.get("/v1/studio/evaluations")
def studio_evaluations() -> Dict[str, Any]:
    eval_path = RUNS_DIR / "pilot" / "evaluation_gemini.jsonl"
    if not eval_path.exists():
        return {"status": "empty", "records": [], "metrics": None}
    metrics = compute_evaluation_metrics(RUNS_DIR / "pilot", eval_path)
    rows = [json.loads(l) for l in eval_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    safe_rows = [
        {
            "task_id": r["task_id"],
            "family_id": r["family_id"],
            "model_id": r["model_id"],
            "parsed_answer": r["parsed_answer"],
            "reference_answer": r["reference_answer"],
            "is_correct": r["is_correct"],
            "parse_error": r["parse_error"],
            "transport_error": r["transport_error"],
            "latency_ms": r["latency_ms"],
            "raw_response": (r.get("raw_response") or "")[:120],
        }
        for r in rows
    ]
    return {
        "status": "recorded",
        "source_mode": "RECORDED_GENUINE_EVALUATION",
        "evaluation_tier": "OFFICIAL_FRONTIER_EVALUATION",
        "dataset": "runs/pilot",
        "metrics": metrics,
        "records": safe_rows,
    }


@router.get("/v1/studio/failures")
def studio_failures() -> Dict[str, Any]:
    diag_path = VER_DIR / "live-failure-investigation-v1.0.0.json"
    if not diag_path.exists():
        return {"status": "empty"}
    data = json.loads(diag_path.read_text(encoding="utf-8"))
    tid = data["counterforge"]["source_task_id"]
    img_dir = RUNS_DIR / "pilot" / "diagnostics" / tid
    images: Dict[str, str] = {}
    for fname in ("cf_orig.png", "cf_step_1.png", "cf_step_2.png"):
        fp = img_dir / fname
        if fp.exists():
            images[fname] = "data:image/png;base64," + base64.b64encode(fp.read_bytes()).decode("ascii")
    return {
        "status": "recorded",
        "source_mode": "RECORDED_GENUINE_INVESTIGATION",
        "investigation": data,
        "images": images,
        "scientific_note": (
            "These diagnostic results describe observed behavior under the tested interventions. "
            "They do not establish global minimality or the model's internal reasoning mechanism."
        ),
    }


@router.get("/v1/studio/fingerprint")
def studio_fingerprint() -> Dict[str, Any]:
    fp_path = VER_DIR / "physical-intelligence-fingerprint-v1.0.0.json"
    if not fp_path.exists():
        return {"status": "empty"}
    return json.loads(fp_path.read_text(encoding="utf-8"))


@router.get("/v1/studio/human-audit/disagreements")
def studio_human_disagreements() -> Dict[str, Any]:
    sub_path = RUNS_DIR / "human-audit" / "submitted_reviews.jsonl"
    priv_path = RUNS_DIR / "smoke" / "private" / "tasks.jsonl"
    pub_path = RUNS_DIR / "smoke" / "public" / "tasks.jsonl"
    if not sub_path.exists():
        return {
            "total_submitted": 0,
            "unique_reviewers": [],
            "agreed": 0,
            "disagreed": 0,
            "agreement_rate": None,
            "statuses": {
                "review_procedure": "NOT_STARTED",
                "human_certificate_agreement": None,
                "visual_validity": "PENDING_HUMAN_REVIEW",
            },
            "disagreements": [],
        }

    subs = [json.loads(l) for l in sub_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    priv_map = {r["task_id"]: r for r in (json.loads(l) for l in priv_path.read_text(encoding="utf-8").splitlines() if l.strip())} if priv_path.exists() else {}
    pub_map = {r["task_id"]: r for r in (json.loads(l) for l in pub_path.read_text(encoding="utf-8").splitlines() if l.strip())} if pub_path.exists() else {}

    disagreements = []
    ans_dist: Counter = Counter()
    by_mech: Counter = Counter()
    dis_mech: Counter = Counter()
    for s in subs:
        tid = s["public_task_id"]
        pr = priv_map.get(tid, {})
        pu = pub_map.get(tid, {})
        mech = pu.get("mechanism", "unknown")
        by_mech[mech] += 1
        ans_dist[s["reviewer_answer"]] += 1
        ref = pr.get("reference_answer")
        if ref is not None and s["reviewer_answer"] != ref:
            dis_mech[mech] += 1
            disagreements.append(
                {
                    "task_id": tid,
                    "mechanism": mech,
                    "template": pr.get("provenance", {}).get("template"),
                    "signed_margin_mm": pr.get("signed_margin_mm"),
                    "reviewer_id": s.get("reviewer_id", "reviewer-default"),
                    "reviewer_answer": s["reviewer_answer"],
                    "reference_answer": ref,
                    "confidence": s.get("reviewer_confidence"),
                    "ambiguity_flag": s.get("ambiguity_flag"),
                }
            )

    agreed = len(subs) - len(disagreements)
    rate = round(agreed / len(subs), 4) if subs else None
    all_same_default = len(ans_dist) == 1 and len(subs) >= 10
    finding = (
        "All 20 submissions recorded option 'A', which was pre-selected by default in the v1.0.0 dropdown. "
        "This creates a credible risk of response bias or accidental submission, though it does not conclusively prove "
        "that pre-selection caused every response. Original records are preserved untouched; a fresh blind review with "
        "explicit unselected choice cards is required before visual validity can be claimed."
        if all_same_default
        else "Disagreements require case-by-case visual and semantic inspection."
    )
    classification_flags = ["REVIEW_PROCEDURE_COMPLETED"] if len(subs) >= 20 else ["REVIEW_IN_PROGRESS"]
    if all_same_default:
        classification_flags.append("POTENTIALLY_COMPROMISED_BY_DEFAULT_SELECTION")
    if rate is None or rate < 0.85 or all_same_default:
        classification_flags.extend(["VISUAL_VALIDITY_NOT_ESTABLISHED", "FRESH_BLIND_REVIEW_REQUIRED"])
    else:
        classification_flags.append("VISUAL_VALIDITY_ESTABLISHED")

    fresh_path = RUNS_DIR / "human-audit" / "blind_review_fresh_v2.jsonl"
    fresh_count = len([l for l in fresh_path.read_text(encoding="utf-8").splitlines() if l.strip()]) if fresh_path.exists() else 0

    return {
        "total_submitted": len(subs),
        "unique_reviewers": sorted({s.get("reviewer_id", "reviewer-default") for s in subs}),
        "agreed": agreed,
        "disagreed": len(disagreements),
        "agreement_rate": rate,
        "reviewer_answer_distribution": dict(ans_dist),
        "reviewed_by_mechanism": dict(by_mech),
        "disagreements_by_mechanism": dict(dis_mech),
        "audit_finding": finding,
        "classification_flags": classification_flags,
        "fresh_unseen_cohort_items": fresh_count,
        "statuses": {
            "review_procedure": "REVIEW_PROCEDURE_COMPLETED" if len(subs) >= 20 else "IN_PROGRESS",
            "default_selection_risk": "POTENTIALLY_COMPROMISED_BY_DEFAULT_SELECTION" if all_same_default else "NONE_DETECTED",
            "human_certificate_agreement": f"{agreed}/{len(subs)} ({rate*100:.1f}%)" if rate is not None else "N/A",
            "visual_validity": "VISUAL_VALIDITY_NOT_ESTABLISHED" if (rate is None or rate < 0.85 or all_same_default) else "VISUAL_VALIDITY_ESTABLISHED",
            "next_action": "FRESH_BLIND_REVIEW_REQUIRED" if (rate is None or rate < 0.85 or all_same_default) else "COMPLETE",
        },
        "disagreements": disagreements,
    }


@router.get("/v1/studio/evidence")
def studio_evidence_list() -> Dict[str, Any]:
    items = []
    for key, fp in ALLOWED_EVIDENCE.items():
        if fp.exists():
            items.append({"key": key, "filename": fp.name, "size_bytes": fp.stat().st_size, "kind": fp.suffix.lstrip(".")})
    return {"artifacts": items}


@router.get("/v1/studio/evidence/{artifact_key}")
def studio_evidence_read(artifact_key: str) -> Dict[str, Any]:
    key = _safe_name(artifact_key)
    if key not in ALLOWED_EVIDENCE:
        raise HTTPException(status_code=404, detail="Artifact not found in authorized index")
    fp = ALLOWED_EVIDENCE[key]
    if not fp.exists():
        raise HTTPException(status_code=404, detail="Artifact file missing")
    return {"key": key, "filename": fp.name, "kind": fp.suffix.lstrip("."), "content": fp.read_text(encoding="utf-8")}


@router.post("/v1/causal-matrix")
def run_causal_matrix(req: CausalMatrixRequest) -> Dict[str, Any]:
    specs, status = build_factorial_family(
        template=req.template,
        seed=req.seed,
        margin_magnitude_mm=req.margin_magnitude_mm,
    )
    if specs is None:
        raise HTTPException(status_code=400, detail=status)
    cells = []
    with tempfile.TemporaryDirectory() as td:
        for spec in specs:
            p = Path(td) / f"{spec.cell_label}.png"
            sha = render_public_png(spec.world, spec.question, p)
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            cells.append(
                {
                    "cell_label": spec.cell_label,
                    "world_id": spec.world.world_id,
                    "geometry_hash": spec.world.geometry_hash()[:16],
                    "image_sha256": sha[:16],
                    "signed_margin_mm": spec.signed_margin_mm,
                    "reference_answer": spec.reference_answer,
                    "question": spec.question.prompt_text,
                    "options": [to_jsonable(o) for o in spec.question.options],
                    "image_data_url": f"data:image/png;base64,{b64}",
                    "mutation": spec.mutation.operator.value if spec.mutation else "base",
                    "verified_relation": spec.mutation.verified_relation.value if spec.mutation else "base",
                }
            )
    return {"template": req.template, "seed": req.seed, "status": status, "cells": cells}


@router.post("/v1/action-replay")
def run_action_replay_endpoint(req: ActionReplayRequest) -> Dict[str, Any]:
    world, question = generate_service_assembly(seed=req.seed, bracket_blocks=req.bracket_blocks)
    rep = replay_plan(world, req.plan_action_ids, motion_checker=verify_action)
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "replay.png"
        render_public_png(world, question, p)
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return {
        "seed": req.seed,
        "bracket_blocks": req.bracket_blocks,
        "allowed_actions": [{"id": a.id, "label": a.label, "type": a.type.value} for a in world.allowed_actions],
        "plan_action_ids": req.plan_action_ids,
        "valid": rep.valid,
        "status": rep.status.value,
        "failure_reason": rep.failure_reason,
        "step_logs": [to_jsonable(s) for s in rep.step_logs] if hasattr(rep, "step_logs") else [],
        "image_data_url": f"data:image/png;base64,{b64}",
    }


@router.post("/v1/composed-necessity")
def run_composed_necessity_endpoint(req: ComposedRequest) -> Dict[str, Any]:
    world, question = generate_composed_wrench_and_extract(seed=req.seed, wrench_blocked=req.wrench_blocked)
    nec = verify_composed_mechanism_necessity(seed=req.seed)
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "comp.png"
        render_public_png(world, question, p)
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return {
        "seed": req.seed,
        "wrench_blocked": req.wrench_blocked,
        "question": question.prompt_text,
        "options": [to_jsonable(o) for o in question.options],
        "image_data_url": f"data:image/png;base64,{b64}",
        "necessity_ablation": {
            "original_decision": nec.original_decision,
            "ablation_a_name": nec.ablation_a_name,
            "ablation_a_decision": nec.ablation_a_decision,
            "ablation_b_name": nec.ablation_b_name,
            "ablation_b_decision": nec.ablation_b_decision,
            "both_mechanisms_necessary": nec.both_mechanisms_necessary,
            "classification": nec.classification,
        },
    }
