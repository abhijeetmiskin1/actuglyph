"""TwinLab 3D FastAPI routes: revision-safe editing, undo/redo, measurement, TwinCompare, glTF export, experiments, certified 3D."""

from __future__ import annotations

import base64
import json
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from actuglyph import __version__
from actuglyph.domain import MutationOperator, SolverDecision, to_jsonable
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.render import render_public_png
from actuglyph.twin import (
    Cuboid3D,
    build_motion_trace,
    export_twin_to_gltf,
    measure_canonical_components,
    solve_3d_cuboid_translation,
    verify_3d_cuboid_translation_cspace,
    world_to_twin_scene,
)
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY

router = APIRouter(prefix="/v1/twin", tags=["TwinLab 3D"])

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_DIR = REPO_ROOT / "runs" / "experiments"

# Revision-managed session store: scene_id -> {history: [entry...], cursor: int}
_TWIN_SESSIONS: Dict[str, Dict[str, Any]] = {}


class TwinCreateRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    target_margin_mm: Optional[float] = 6.0
    viewer_role: str = "evaluator"


class TwinEditRequest(BaseModel):
    expected_revision: int
    operator: str
    parameters: Dict[str, Any] = {}


class TwinMeasureRequest(BaseModel):
    component_a: str
    component_b: Optional[str] = None


class TwinCompareRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    margin_a_mm: float = 6.0
    margin_b_mm: float = -6.0


class ExperimentSaveRequest(BaseModel):
    name: str
    scene_id: str
    notes: str = ""


class Certified3DRequest(BaseModel):
    target_cx: float = 0.0
    target_cy: float = 0.0
    target_cz: float = 0.0
    target_wx: float = 40.0
    target_wy: float = 30.0
    target_wz: float = 20.0
    obs_cx: float = 0.0
    obs_cy: float = 80.0
    obs_cz: float = 0.0
    obs_wx: float = 30.0
    obs_wy: float = 20.0
    obs_wz: float = 20.0
    dx: float = 0.0
    dy: float = 120.0
    dz: float = 0.0
    clearance_mm: float = 2.0


def _safe_id(val: str) -> str:
    if not val or "/" in val or "\\" in val or ".." in val:
        raise HTTPException(status_code=400, detail="Invalid identifier")
    return val


def _evaluate_entry(world, question, revision: int, viewer_role: str = "evaluator") -> Dict[str, Any]:
    aid = world.goal_action_id or world.allowed_actions[0].id
    p_res = solve_action(world, aid)
    i_res = verify_action(world, aid)
    agreed, agree_msg, _ = check_agreement(p_res, i_res, world=world, action_id=aid)
    is_feas = p_res.decision == SolverDecision.FEASIBLE
    ref_ans = next((o.id for o in question.options if o.text.lower() == ("yes" if is_feas else "no")), "A")

    twin = world_to_twin_scene(
        world,
        scene_revision=revision,
        primary_result=p_res,
        independent_result=i_res,
        agreed=agreed,
        reference_answer=ref_ans,
        viewer_role=viewer_role,
    )
    trace = build_motion_trace(world, aid, i_res) if viewer_role == "evaluator" else None
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "fallback2d.png"
        render_public_png(world, question, p)
        png_b64 = base64.b64encode(p.read_bytes()).decode("ascii")

    return {
        "world": world,
        "question": question,
        "revision": revision,
        "viewer_role": viewer_role,
        "agreed": agreed,
        "agree_msg": agree_msg,
        "twin": twin,
        "motion_trace": trace,
        "fallback_2d_data_url": f"data:image/png;base64,{png_b64}",
    }


def _serialize_session(session_id: str, sess: Dict[str, Any]) -> Dict[str, Any]:
    cur = sess["history"][sess["cursor"]]
    return {
        "session_id": session_id,
        "scene_revision": cur["revision"],
        "can_undo": sess["cursor"] > 0,
        "can_redo": sess["cursor"] < len(sess["history"]) - 1,
        "history_length": len(sess["history"]),
        "twin_scene": to_jsonable(cur["twin"]),
        "motion_trace": to_jsonable(cur["motion_trace"]) if cur["motion_trace"] else None,
        "fallback_2d_data_url": cur["fallback_2d_data_url"],
    }


@router.post("/scenes")
def create_twin_scene(req: TwinCreateRequest) -> Dict[str, Any]:
    if req.template not in TEMPLATE_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unknown template '{req.template}'")
    if req.viewer_role not in ("evaluator", "public_blind"):
        raise HTTPException(status_code=400, detail="viewer_role must be evaluator or public_blind")
    gen = TEMPLATE_REGISTRY[req.template]
    world, question = gen(req.seed) if req.template == "service_assembly" else gen(req.seed, target_margin_mm=req.target_margin_mm)
    entry = _evaluate_entry(world, question, revision=1, viewer_role=req.viewer_role)
    sid = f"twin-{world.world_id}-{uuid.uuid4().hex[:6]}"
    _TWIN_SESSIONS[sid] = {"history": [entry], "cursor": 0}
    return _serialize_session(sid, _TWIN_SESSIONS[sid])


@router.post("/scenes/{session_id}/edit")
def edit_twin_scene(session_id: str, req: TwinEditRequest) -> Dict[str, Any]:
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    sess = _TWIN_SESSIONS[sid]
    cur = sess["history"][sess["cursor"]]
    if req.expected_revision != cur["revision"]:
        raise HTTPException(
            status_code=409,
            detail=f"Stale revision: expected {req.expected_revision}, current is {cur['revision']}",
        )
    try:
        op = MutationOperator(req.operator)
        mut_world, _, _ = apply_mutation(cur["world"], op, req.parameters)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid edit rejected (previous world preserved): {exc}")

    new_entry = _evaluate_entry(mut_world, cur["question"], revision=cur["revision"] + 1, viewer_role=cur["viewer_role"])
    if not new_entry["agreed"]:
        raise HTTPException(
            status_code=422,
            detail=f"Independent verifier rejected edit ({new_entry['agree_msg']}); previous verified world preserved.",
        )

    # Truncate redo stack and push new verified revision
    sess["history"] = sess["history"][: sess["cursor"] + 1] + [new_entry]
    sess["cursor"] = len(sess["history"]) - 1
    return _serialize_session(sid, sess)


@router.post("/scenes/{session_id}/undo")
def undo_twin_scene(session_id: str) -> Dict[str, Any]:
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    sess = _TWIN_SESSIONS[sid]
    if sess["cursor"] > 0:
        sess["cursor"] -= 1
    return _serialize_session(sid, sess)


@router.post("/scenes/{session_id}/redo")
def redo_twin_scene(session_id: str) -> Dict[str, Any]:
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    sess = _TWIN_SESSIONS[sid]
    if sess["cursor"] < len(sess["history"]) - 1:
        sess["cursor"] += 1
    return _serialize_session(sid, sess)


@router.post("/scenes/{session_id}/measure")
def measure_twin_scene(session_id: str, req: TwinMeasureRequest) -> Dict[str, Any]:
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    cur = _TWIN_SESSIONS[sid]["history"][_TWIN_SESSIONS[sid]["cursor"]]
    try:
        m = measure_canonical_components(cur["world"], req.component_a, req.component_b)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return to_jsonable(m)


@router.post("/compare")
def compare_twin_scenes(req: TwinCompareRequest) -> Dict[str, Any]:
    if req.template not in TEMPLATE_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unknown template '{req.template}'")
    gen = TEMPLATE_REGISTRY[req.template]
    wa, qa = gen(req.seed) if req.template == "service_assembly" else gen(req.seed, target_margin_mm=req.margin_a_mm)
    wb, qb = gen(req.seed + 1) if req.template == "service_assembly" else gen(req.seed, target_margin_mm=req.margin_b_mm)
    ea = _evaluate_entry(wa, qa, revision=1, viewer_role="evaluator")
    eb = _evaluate_entry(wb, qb, revision=1, viewer_role="evaluator")

    # O(N + M) ID-based component correspondence diff
    map_a = {c.component_id: c for c in ea["twin"].components}
    map_b = {c.component_id: c for c in eb["twin"].components}
    changed_ids: List[str] = []
    unmatched_ids: List[str] = []
    for cid in sorted(set(map_a) | set(map_b)):
        if cid not in map_a or cid not in map_b:
            unmatched_ids.append(cid)
        elif map_a[cid].position_mm != map_b[cid].position_mm or map_a[cid].geometry_parameters != map_b[cid].geometry_parameters:
            changed_ids.append(cid)

    return {
        "scene_a": to_jsonable(ea["twin"]),
        "scene_b": to_jsonable(eb["twin"]),
        "trace_a": to_jsonable(ea["motion_trace"]) if ea["motion_trace"] else None,
        "trace_b": to_jsonable(eb["motion_trace"]) if eb["motion_trace"] else None,
        "changed_component_ids": changed_ids,
        "unmatched_component_ids": unmatched_ids,
    }


@router.get("/scenes/{session_id}/export/gltf")
def export_twin_gltf_route(session_id: str) -> Dict[str, Any]:
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    cur = _TWIN_SESSIONS[sid]["history"][_TWIN_SESSIONS[sid]["cursor"]]
    try:
        return export_twin_to_gltf(cur["twin"])
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/experiments")
def save_experiment(req: ExperimentSaveRequest) -> Dict[str, Any]:
    sid = _safe_id(req.scene_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    sess = _TWIN_SESSIONS[sid]
    cur = sess["history"][sess["cursor"]]
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    exp_id = f"exp-{uuid.uuid4().hex[:8]}"
    record = {
        "experiment_id": exp_id,
        "name": req.name[:120],
        "notes": req.notes[:500],
        "actuglyph_version": __version__,
        "session_id": sid,
        "scene_revision": cur["revision"],
        "world_hash": cur["twin"].world_hash,
        "geometry_hash": cur["twin"].geometry_hash,
        "template": cur["twin"].template,
        "verification_status": cur["twin"].verification_status,
        "verification_summary": cur["twin"].verification_summary,
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (EXP_DIR / f"{exp_id}.json").write_text(json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
    return record


@router.get("/experiments")
def list_experiments() -> Dict[str, Any]:
    if not EXP_DIR.exists():
        return {"experiments": []}
    items = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(EXP_DIR.glob("exp-*.json"), reverse=True)[:50]]
    return {"experiments": items}


@router.post("/certified-3d-check")
def run_certified_3d_check(req: Certified3DRequest) -> Dict[str, Any]:
    """ADV3D-01: Restricted certified 3D axis-aligned cuboid straight-line translation dual-engine check."""
    tgt = Cuboid3D("target_3d", req.target_cx, req.target_cy, req.target_cz, req.target_wx, req.target_wy, req.target_wz)
    obs = Cuboid3D("obstacle_3d", req.obs_cx, req.obs_cy, req.obs_cz, req.obs_wx, req.obs_wy, req.obs_wz)
    p = solve_3d_cuboid_translation(tgt, [obs], req.dx, req.dy, req.dz, clearance_mm=req.clearance_mm)
    i = verify_3d_cuboid_translation_cspace(tgt, [obs], req.dx, req.dy, req.dz, clearance_mm=req.clearance_mm)
    return {
        "scope": "RESTRICTED_AXIS_ALIGNED_CUBOID_3D_TRANSLATION",
        "agreed": p["decision"] == i["decision"],
        "primary": p,
        "independent": i,
    }
