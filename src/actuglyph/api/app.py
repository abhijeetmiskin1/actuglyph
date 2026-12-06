"""ActuGlyph v1.0.0-rc.1 FastAPI service and Research Studio backend."""

from __future__ import annotations

import base64
import json
import os
import subprocess
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from actuglyph import __version__
from actuglyph.api.factory_routes import router as factory_router
from actuglyph.api.studio_routes import router as studio_router
from actuglyph.api.twin_routes import router as twin_router
from actuglyph.curriculum import generate_targeted_curriculum
from actuglyph.datasets import generate_dataset, verify_dataset
from actuglyph.domain import (
    DatasetSplit,
    MutationOperator,
    ReasoningMechanism,
    SolverDecision,
    to_jsonable,
)
from actuglyph.evidence import validate_visual_evidence
from actuglyph.geometry import solve_action
from actuglyph.mutations import (
    apply_mutation,
    build_intervention_iq_case,
    build_nonmonotonic_blocker_atlas,
    build_opening_width_atlas,
    build_tolerance_twin_suite,
)
from actuglyph.render import render_proof_overlay_png, render_public_png
from actuglyph.verifier import build_certificate, check_agreement, verify_action, verify_certificate
from actuglyph.worlds import TEMPLATE_REGISTRY, build_viewquest_case, list_templates

DATA_ROOT = Path(os.getenv("ACTUGLYPH_DATA_DIR", "runs")).resolve()
REPO_ROOT = Path(__file__).resolve().parents[3]
WEB_DIR = REPO_ROOT / "web"
if not WEB_DIR.exists():
    # Installed non-editable wheel: files land under sysconfig data dir.
    import sysconfig

    WEB_DIR = Path(sysconfig.get_path("data")) / "share" / "actuglyph" / "web"

app = FastAPI(title=f"ActuGlyph {__version__} Certified Physical Intelligence Lab & Coding Task Factory", version=__version__)
app.include_router(factory_router)
app.include_router(studio_router)
app.include_router(twin_router)
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

_SCENES: Dict[str, Dict[str, Any]] = {}
_MAX_SCENES = 64
_JOBS: Dict[str, Dict[str, Any]] = {}
_CACHED_GIT_HEAD: Optional[str] = None


def _store_scene(scene_id: str, bundle: Dict[str, Any]) -> None:
    _SCENES[scene_id] = bundle
    while len(_SCENES) > _MAX_SCENES:
        oldest = next(iter(_SCENES))
        _SCENES.pop(oldest, None)


class SceneCreateRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    target_margin_mm: Optional[float] = 6.0


class MutationRequest(BaseModel):
    operator: str
    parameters: Dict[str, Any] = {}


class DatasetCreateRequest(BaseModel):
    seed: int = 42
    families: int = 8
    split: str = DatasetSplit.FIXED_TEST.value


class BoundaryAtlasRequest(BaseModel):
    seed: int = 42
    include_nonmonotonic: bool = True


class InterventionIQRequest(BaseModel):
    seed: int = 42
    allow_tie: bool = False


class ToleranceTwinRequest(BaseModel):
    seed: int = 42


class ViewQuestRequest(BaseModel):
    seed: int = 701


class HumanReviewSubmission(BaseModel):
    reviewer_id: str = "reviewer-default"
    public_task_id: str
    reviewer_answer: str
    reviewer_confidence: str = "medium"
    ambiguity_flag: bool = False
    optional_comment: str = ""


class CurriculumRequest(BaseModel):
    source_task_id: str = "studio-target"
    mechanism: str = ReasoningMechanism.ROTATIONAL_CLEARANCE.value
    weakness: str = "Observed clearance misjudgment"
    seed: int = 9001
    families: int = 2


def _safe_id(value: str) -> str:
    if not value or "/" in value or "\\" in value or ".." in value:
        raise HTTPException(status_code=400, detail="Invalid identifier")
    return value


def _git_short_head() -> str:
    global _CACHED_GIT_HEAD
    if _CACHED_GIT_HEAD is not None:
        return _CACHED_GIT_HEAD
    try:
        _CACHED_GIT_HEAD = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=str(REPO_ROOT), text=True
        ).strip()
    except Exception:
        _CACHED_GIT_HEAD = "unknown"
    return _CACHED_GIT_HEAD


def _solve_render_scene(world, question) -> Dict[str, Any]:
    action_id = world.goal_action_id or world.allowed_actions[0].id
    p_res = solve_action(world, action_id)
    i_res = verify_action(world, action_id)
    agreed, agree_msg, _ = check_agreement(p_res, i_res, world=world, action_id=action_id)
    is_feas = p_res.decision == SolverDecision.FEASIBLE
    ref_ans = next((o.id for o in question.options if o.text.lower() == ("yes" if is_feas else "no")), "A")

    with tempfile.TemporaryDirectory() as td:
        pub_path = Path(td) / f"scene_{world.seed}.png"
        pub_sha = render_public_png(world, question, pub_path)
        pub_b64 = base64.b64encode(pub_path.read_bytes()).decode("ascii")
        margin = i_res.witness.signed_margin_mm if i_res.witness else None
        vis = validate_visual_evidence(world, question, pub_path, signed_margin_mm=margin)

        proof_b64 = ""
        witness = i_res.witness or p_res.witness
        if witness is not None:
            ovl_path = Path(td) / "proof.png"
            render_proof_overlay_png(world, witness, ovl_path)
            proof_b64 = base64.b64encode(ovl_path.read_bytes()).decode("ascii")

    cert = build_certificate(world, question, ref_ans, action_id, p_res, i_res)
    cert_check = verify_certificate(world, question, cert)

    return {
        "world": world,
        "question": question,
        "public_image_b64": pub_b64,
        "public_image_sha256": pub_sha,
        "proof_image_b64": proof_b64,
        "agreed": agreed,
        "agreement_message": agree_msg,
        "reference_answer": ref_ans,
        "primary": p_res,
        "independent": i_res,
        "certificate": cert,
        "certificate_valid": cert_check.passed,
        "visual_validation": vis,
    }


@app.get("/", response_class=HTMLResponse)
def studio_home() -> HTMLResponse:
    idx = WEB_DIR / "index.html"
    if idx.exists():
        return HTMLResponse(idx.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>ActuGlyph API Running</h1><p>Open /docs for OpenAPI schema.</p>")


@app.get("/factory", response_class=HTMLResponse)
def factory_home() -> HTMLResponse:
    f_idx = WEB_DIR / "factory.html"
    if f_idx.exists():
        return HTMLResponse(f_idx.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>ActuGlyph Coding Task Factory</h1><p>Open /docs for /v1/factory API.</p>")


@app.get("/health")
def health() -> Dict[str, Any]:
    from actuglyph.evaluation import load_dotenv_if_present

    load_dotenv_if_present()
    has_local = bool(os.getenv("LOCAL_VISION_MODEL") or os.getenv("OLLAMA_VISION_MODEL"))
    return {
        "service": "actuglyph",
        "version": __version__,
        "git_revision": _git_short_head(),
        "status": "ok",
        "providers": {
            "openai": bool(os.getenv("OPENAI_API_KEY")),
            "gemini": bool(os.getenv("GEMINI_API_KEY")),
            "local_vision": has_local,
        },
        "real_model_evaluation_configured": bool(os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY") or has_local),
    }


@app.get("/v1/templates")
def get_templates() -> Dict[str, Any]:
    return {"templates": list_templates()}


@app.post("/v1/scenes")
def create_scene(req: SceneCreateRequest) -> Dict[str, Any]:
    if req.template not in TEMPLATE_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unknown template '{req.template}'")
    gen_fn = TEMPLATE_REGISTRY[req.template]
    world, question = gen_fn(req.seed) if req.template == "service_assembly" else gen_fn(req.seed, target_margin_mm=req.target_margin_mm)
    bundle = _solve_render_scene(world, question)
    scene_id = world.world_id
    _store_scene(scene_id, bundle)
    return {
        "scene_id": scene_id,
        "template": req.template,
        "seed": req.seed,
        "public": {
            "question": question.prompt_text,
            "options": [to_jsonable(o) for o in question.options],
            "image_data_url": f"data:image/png;base64,{bundle['public_image_b64']}",
            "image_sha256": bundle["public_image_sha256"],
        },
        "validation_summary": {
            "agreed": bundle["agreed"],
            "visual_passed": bundle["visual_validation"].passed,
            "certificate_valid": bundle["certificate_valid"],
        },
    }


@app.get("/v1/tasks/{scene_id}/public")
def get_task_public(scene_id: str) -> Dict[str, Any]:
    sid = _safe_id(scene_id)
    if sid not in _SCENES:
        raise HTTPException(status_code=404, detail="Scene not found")
    b = _SCENES[sid]
    return {
        "task_id": sid,
        "question": b["question"].prompt_text,
        "options": [to_jsonable(o) for o in b["question"].options],
        "image_data_url": f"data:image/png;base64,{b['public_image_b64']}",
        "image_sha256": b["public_image_sha256"],
    }


@app.get("/v1/tasks/{scene_id}/witness")
def get_task_witness(scene_id: str) -> Dict[str, Any]:
    sid = _safe_id(scene_id)
    if sid not in _SCENES:
        raise HTTPException(status_code=404, detail="Scene not found")
    b = _SCENES[sid]
    return {
        "scene_id": sid,
        "reference_answer": b["reference_answer"],
        "agreed": b["agreed"],
        "agreement_message": b["agreement_message"],
        "primary": to_jsonable(b["primary"]),
        "independent": to_jsonable(b["independent"]),
        "certificate": to_jsonable(b["certificate"]),
        "certificate_valid": b["certificate_valid"],
        "visual_validation": to_jsonable(b["visual_validation"]),
        "proof_image_data_url": f"data:image/png;base64,{b['proof_image_b64']}" if b["proof_image_b64"] else "",
    }


@app.post("/v1/scenes/{scene_id}/mutations")
def mutate_scene(scene_id: str, req: MutationRequest) -> Dict[str, Any]:
    sid = _safe_id(scene_id)
    if sid not in _SCENES:
        raise HTTPException(status_code=404, detail="Scene not found")
    parent = _SCENES[sid]
    try:
        op = MutationOperator(req.operator)
        mut_world, changed, preserved = apply_mutation(parent["world"], op, req.parameters)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    bundle = _solve_render_scene(mut_world, parent["question"])
    child_id = f"{mut_world.world_id}-{uuid.uuid4().hex[:6]}"
    _SCENES[child_id] = bundle
    return {
        "parent_scene_id": sid,
        "child_scene_id": child_id,
        "operator": op.value,
        "changed_fields": list(changed),
        "preserved_fields": list(preserved),
        "geometry_hash_preserved": parent["world"].geometry_hash() == mut_world.geometry_hash(),
        "answer_flipped": bundle["reference_answer"] != parent["reference_answer"],
        "public": {
            "question": parent["question"].prompt_text,
            "options": [to_jsonable(o) for o in parent["question"].options],
            "image_data_url": f"data:image/png;base64,{bundle['public_image_b64']}",
        },
        "validation_summary": {
            "agreed": bundle["agreed"],
            "visual_passed": bundle["visual_validation"].passed,
            "certificate_valid": bundle["certificate_valid"],
        },
    }


@app.post("/v1/boundary-atlas")
def run_boundary_atlas_endpoint(req: BoundaryAtlasRequest) -> Dict[str, Any]:
    atlas = build_opening_width_atlas(seed=req.seed, out_dir=None)
    resp: Dict[str, Any] = {"opening_width_atlas": atlas}
    if req.include_nonmonotonic:
        resp["nonmonotonic_blocker_certificate"] = to_jsonable(build_nonmonotonic_blocker_atlas(seed=req.seed))
    return resp


@app.post("/v1/intervention-iq")
def run_intervention_iq_endpoint(req: InterventionIQRequest) -> Dict[str, Any]:
    return build_intervention_iq_case(seed=req.seed, out_dir=None, allow_tie=req.allow_tie)


@app.post("/v1/tolerance-twin")
def run_tolerance_twin_endpoint(req: ToleranceTwinRequest) -> Dict[str, Any]:
    return build_tolerance_twin_suite(seed=req.seed, out_dir=None)


@app.post("/v1/viewquest")
def run_viewquest_endpoint(req: ViewQuestRequest) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as td:
        b = build_viewquest_case(Path(td), seed=req.seed)
        return {
            "initial_image_identical": b.initial_image_identical,
            "initial_sha256": b.initial_sha256,
            "optimal_resolving_view": b.optimal_resolving_view,
            "optimal_view_cost": b.optimal_view_cost,
            "views": b.views,
        }


# --- Blind Human Review Endpoints (ZERO ground truth exposed!) ---


@app.get("/v1/review/next")
def get_next_blind_review_item(reviewer_id: str = "reviewer-default") -> Dict[str, Any]:
    rid = _safe_id(reviewer_id)
    blind_path = DATA_ROOT / "human-audit" / "blind_review.jsonl"
    sub_path = DATA_ROOT / "human-audit" / "submitted_reviews.jsonl"
    if not blind_path.exists():
        return {"status": "empty", "message": "No blind_review.jsonl exported yet."}

    reviewed: set[str] = set()
    if sub_path.exists():
        for line in sub_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                if rec.get("reviewer_id", "reviewer-default") == rid:
                    reviewed.add(rec["public_task_id"])

    items = [json.loads(l) for l in blind_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    for item in items:
        if item["public_task_id"] not in reviewed:
            img_file = DATA_ROOT / "smoke" / item["image"]
            img_url = ""
            if img_file.exists():
                img_url = "data:image/png;base64," + base64.b64encode(img_file.read_bytes()).decode("ascii")
            return {
                "status": "ready",
                "reviewer_id": rid,
                "reviewed_count": len(reviewed),
                "total_count": len(items),
                "item": {
                    "public_task_id": item["public_task_id"],
                    "question": item["question"],
                    "answer_options": item["answer_options"],
                    "mechanism": item["mechanism"],
                    "image_data_url": img_url,
                },
            }
    return {"status": "completed", "reviewer_id": rid, "reviewed_count": len(reviewed), "total_count": len(items)}


@app.post("/v1/review/submit")
def submit_blind_review(sub: HumanReviewSubmission) -> Dict[str, Any]:
    rid = _safe_id(sub.reviewer_id)
    tid = _safe_id(sub.public_task_id)
    if sub.reviewer_confidence not in ("low", "medium", "high"):
        raise HTTPException(status_code=400, detail="reviewer_confidence must be low, medium, or high")
    if not sub.reviewer_answer or len(sub.reviewer_answer.strip()) > 16:
        raise HTTPException(status_code=400, detail="Invalid reviewer_answer")

    sub_path = DATA_ROOT / "human-audit" / "submitted_reviews.jsonl"
    sub_path.parent.mkdir(parents=True, exist_ok=True)
    if sub_path.exists():
        for line in sub_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            prev = json.loads(line)
            if prev.get("reviewer_id", "reviewer-default") == rid and prev.get("public_task_id") == tid:
                raise HTTPException(status_code=409, detail=f"Duplicate review for ({rid}, {tid})")

    record = {
        "reviewer_id": rid,
        "public_task_id": tid,
        "reviewer_answer": sub.reviewer_answer.strip().upper(),
        "reviewer_confidence": sub.reviewer_confidence,
        "ambiguity_flag": sub.ambiguity_flag,
        "optional_comment": sub.optional_comment[:500],
        "submitted_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    with sub_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
    return {"status": "recorded", "record": record}


@app.get("/v1/review/agreement")
def get_review_agreement() -> Dict[str, Any]:
    """Evaluator-only endpoint comparing locked blind human submissions against private certificates."""
    sub_path = DATA_ROOT / "human-audit" / "submitted_reviews.jsonl"
    priv_path = DATA_ROOT / "smoke" / "private" / "tasks.jsonl"
    if not sub_path.exists():
        return {"status": "no_submissions", "submitted_reviews": 0, "unique_reviewers": 0}

    subs = [json.loads(l) for l in sub_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not subs:
        return {"status": "no_submissions", "submitted_reviews": 0, "unique_reviewers": 0}

    ref_map: Dict[str, str] = {}
    if priv_path.exists():
        for line in priv_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                ref_map[rec["task_id"]] = rec["reference_answer"]

    matched = agreed = flagged = 0
    by_task: Dict[str, list[str]] = {}
    reviewers: set[str] = set()
    for s in subs:
        reviewers.add(s.get("reviewer_id", "reviewer-default"))
        if s.get("ambiguity_flag"):
            flagged += 1
        tid = s["public_task_id"]
        by_task.setdefault(tid, []).append(s["reviewer_answer"])
        if tid in ref_map:
            matched += 1
            if s["reviewer_answer"] == ref_map[tid]:
                agreed += 1

    multi_tasks = [ans for ans in by_task.values() if len(ans) >= 2]
    inter_agreed = sum(1 for ans in multi_tasks if len(set(ans)) == 1)

    return {
        "status": "evaluated",
        "submitted_reviews": len(subs),
        "unique_reviewers": len(reviewers),
        "matched_against_certificates": matched,
        "human_certificate_agreement": round(agreed / matched, 4) if matched else None,
        "ambiguity_flag_rate": round(flagged / len(subs), 4),
        "multi_reviewer_tasks": len(multi_tasks),
        "inter_annotator_exact_agreement": round(inter_agreed / len(multi_tasks), 4) if multi_tasks else None,
    }


@app.get("/v1/datasets/{dataset_name}/diversity")
def get_dataset_diversity(dataset_name: str) -> Dict[str, Any]:
    from actuglyph.metrics import audit_structural_diversity

    dname = _safe_id(dataset_name)
    ds_dir = DATA_ROOT / dname
    if not (ds_dir / "private" / "tasks.jsonl").exists():
        raise HTTPException(status_code=404, detail="Dataset not found")
    return audit_structural_diversity(ds_dir)


@app.post("/v1/datasets")
def create_dataset_endpoint(req: DatasetCreateRequest) -> Dict[str, Any]:
    job_id = f"job-{uuid.uuid4().hex[:8]}"
    out_dir = DATA_ROOT / f"api_{job_id}"
    manifest = generate_dataset(out_dir=out_dir, master_seed=req.seed, num_families=min(req.families, 50), split=DatasetSplit(req.split))
    vrep = verify_dataset(out_dir)
    _JOBS[job_id] = {"job_id": job_id, "status": "succeeded" if vrep.passed else "failed", "dataset_dir": str(out_dir), "manifest": to_jsonable(manifest), "verified": vrep.passed}
    return _JOBS[job_id]


@app.get("/v1/jobs/{job_id}")
def get_job(job_id: str) -> Dict[str, Any]:
    jid = _safe_id(job_id)
    if jid not in _JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    return _JOBS[jid]


@app.post("/v1/jobs/{job_id}/cancel")
def cancel_job(job_id: str) -> Dict[str, Any]:
    jid = _safe_id(job_id)
    if jid not in _JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    _JOBS[jid]["status"] = "cancelled"
    return _JOBS[jid]


@app.post("/v1/curriculum")
def create_curriculum_endpoint(req: CurriculumRequest) -> Dict[str, Any]:
    out_dir = DATA_ROOT / f"curriculum_{uuid.uuid4().hex[:6]}"
    rec = generate_targeted_curriculum(req.source_task_id, ReasoningMechanism(req.mechanism), req.weakness, out_dir, seed=req.seed, num_families=min(req.families, 10))
    return to_jsonable(rec)


@app.get("/v1/datasets/{dataset_name}/export")
def export_dataset_manifest(dataset_name: str) -> Dict[str, Any]:
    dname = _safe_id(dataset_name)
    mpath = DATA_ROOT / dname / "manifest.json"
    if not mpath.exists():
        raise HTTPException(status_code=404, detail="Dataset manifest not found")
    return json.loads(mpath.read_text(encoding="utf-8"))
