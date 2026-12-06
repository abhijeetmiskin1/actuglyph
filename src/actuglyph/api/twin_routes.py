"""TwinLab 3D & Spatial Intelligence FastAPI routes (Directives 09 & 10).

Provides revision-safe editing, undo/redo, canonical measurement, TwinCompare 2.0,
glTF 2.0 & GLB export, experiment studio persistence, restricted certified 3D translation,
PathForge 3D spatial planning, Clearance Field C-space slices, and Motion Composer.

Trust boundary: designed for trusted local evaluator workstation use; strictly enforces
`public_blind` isolation on blind review/model payloads so private truth/witnesses/exports
are blocked (HTTP 403) regardless of frontend state.
"""

from __future__ import annotations

import base64
import json
import math
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from actuglyph import __version__
from actuglyph.domain import MutationOperator, SolverDecision, to_jsonable
from actuglyph.geometry import solve_action
from actuglyph.mutations import apply_mutation
from actuglyph.render import render_public_png
from actuglyph.twin.autonomous_research import (
    compute_structural_difficulty,
    run_adaptive_vs_random_fixture_comparison,
    run_discovery_autopilot,
)
from actuglyph.twin.blindshield_and_compositional import (
    audit_historical_human_disagreements,
    audit_serialized_outbound_payload,
    project_public_blind_task,
    verify_compositional_physics_benchmark,
)
from actuglyph.twin.boundary_and_capsule import (
    build_intelligence_atlas,
    discover_decision_boundary,
    export_research_capsule,
    verify_research_capsule,
)
from actuglyph.twin.discovery_campaign import (
    compile_experiment_spec,
    compute_discovery_comparison_metrics,
    create_hypothesis,
    create_research_campaign,
    evaluate_hypothesis,
    extract_failure_fingerprints,
    list_research_campaigns,
    record_dispatch_outcome,
    reserve_campaign_budget,
    synthesize_targeted_tasks,
    transition_campaign_status,
    validate_campaign_integrity,
    verify_partition_isolation,
)
from actuglyph.twin.mechanism_grammar import (
    MECHANISM_GRAMMAR,
    benchmark_generation_strategies,
    prove_mechanism_interaction,
)
from actuglyph.twin.motionspace_v2 import (
    plan_motionspace_pose_path,
    verify_motionspace_certificate,
)
from actuglyph.twin.pacer import (
    export_pacer_failure_certificate,
    run_pacer_ablation_study,
    run_pacer_adaptive_search,
    verify_pacer_failure_certificate,
)
from actuglyph.twin.pacer_v21 import (
    audit_blindshield_all_channels,
    run_five_strategy_worldforge_benchmark,
)
from actuglyph.twin.scientific_audit import (
    audit_canonical_structural_diversity,
    audit_dataset_lineage,
    audit_global_cohort_contamination,
    replicate_worldforge_ablation,
)
from actuglyph.twin.physical_intelligence_v2 import (
    build_evidence_graph,
    compute_constraint_intervention_graph,
    compute_proof_delta,
    refine_2d_boundary_adaptive,
)
from actuglyph.twin.regression_and_mutations import (
    compose_and_verify_mutation_chain,
    create_regression_case,
    discover_2d_boundary_map,
    evaluate_regression_case,
    list_regression_cases,
)
from actuglyph.twin.scenario_studio import (
    arena_request_view,
    arena_submit_decision,
    audit_multiview_cohort_zero_leakage,
    compute_protocol_metrics,
    create_blind_arena_session,
    recommend_next_action,
)
from actuglyph.twin import (
    Cuboid3D,
    MovingBodyExtents,
    ObstacleUncertainty,
    POLICY_PENETRATION_FORBIDDEN,
    UncertaintyContract,
    analyze_path_robustness,
    build_motion_trace,
    build_standard_ambiguous_pair,
    compare_certified_routes,
    compute_clearance_slice,
    evaluate_active_perception_step,
    export_twin_to_glb,
    export_twin_to_gltf,
    measure_canonical_components,
    plan_certified_3d_path,
    plan_robust_3d_path,
    render_cuboid_view,
    select_min_informative_observation,
    solve_3d_cuboid_translation,
    validate_action_sequence,
    verify_3d_cuboid_translation_cspace,
    verify_observational_equivalence,
    verify_path_certificate,
    verify_robust_path_certificate,
    world_to_twin_scene,
)
from actuglyph.verifier import check_agreement, verify_action
from actuglyph.worlds import TEMPLATE_REGISTRY

router = APIRouter(prefix="/v1/twin", tags=["TwinLab 3D & Spatial Intelligence"])

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_DIR = REPO_ROOT / "runs" / "experiments"

MAX_SESSION_HISTORY = 100
MAX_OBSTACLES = 128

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
    parameters: Dict[str, Any] = Field(default_factory=dict)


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


class ExperimentRenameRequest(BaseModel):
    name: str
    notes: Optional[str] = None


class CuboidPayload(BaseModel):
    id: str
    cx: float
    cy: float
    cz: float
    wx: float
    wy: float
    wz: float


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
    obstacles: Optional[List[CuboidPayload]] = None
    dx: float = 0.0
    dy: float = 120.0
    dz: float = 0.0
    clearance_mm: float = 2.0
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN
    rotation_deg: float = 0.0


class PathForgeRequest(BaseModel):
    moving_id: str = "payload_cuboid"
    wx: float = 24.0
    wy: float = 24.0
    wz: float = 16.0
    start: Tuple[float, float, float] = (0.0, 0.0, 10.0)
    goal: Tuple[float, float, float] = (120.0, 0.0, 10.0)
    obstacles: List[CuboidPayload] = Field(
        default_factory=lambda: [
            CuboidPayload(id="wall_center", cx=60.0, cy=0.0, cz=10.0, wx=24.0, wy=70.0, wz=30.0)
        ]
    )
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]] = (
        (-40.0, 180.0),
        (-100.0, 100.0),
        (-20.0, 80.0),
    )
    step_mm: float = 20.0
    clearance_mm: float = 2.0
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN
    algorithm: str = "astar"
    max_expansions: int = 3000
    time_budget_s: float = 1.5
    simplify: bool = True


class PathVerifyRequest(BaseModel):
    certificate: Dict[str, Any]
    wx: float = 24.0
    wy: float = 24.0
    wz: float = 16.0
    obstacles: List[CuboidPayload]
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]


class ClearanceFieldRequest(BaseModel):
    moving_id: str = "payload_cuboid"
    wx: float = 24.0
    wy: float = 24.0
    wz: float = 16.0
    obstacles: List[CuboidPayload] = Field(
        default_factory=lambda: [
            CuboidPayload(id="wall_center", cx=60.0, cy=0.0, cz=10.0, wx=24.0, wy=70.0, wz=30.0)
        ]
    )
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]] = (
        (-40.0, 180.0),
        (-100.0, 100.0),
        (-20.0, 80.0),
    )
    slice_axis: str = "z"
    slice_value_mm: float = 10.0
    resolution: int = 16
    clearance_mm: float = 2.0
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN


class MotionComposeRequest(BaseModel):
    steps: List[Dict[str, Any]] = Field(default_factory=list)


def _safe_id(val: str) -> str:
    if not val or "/" in val or "\\" in val or ".." in val:
        raise HTTPException(status_code=400, detail="Invalid identifier")
    return val


def _require_evaluator(entry: Dict[str, Any], action: str) -> None:
    if entry.get("viewer_role") != "evaluator":
        raise HTTPException(status_code=403, detail=f"{action} is restricted to authorized evaluator scenes")


def _evaluate_entry(
    world,
    question,
    revision: int,
    viewer_role: str = "evaluator",
    parent_revision: Optional[int] = None,
    applied_operation: str = "initial_generation",
) -> Dict[str, Any]:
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
        "parent_revision": parent_revision,
        "applied_operation": applied_operation,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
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
        "parent_revision": cur.get("parent_revision"),
        "applied_operation": cur.get("applied_operation"),
        "timestamp_utc": cur.get("timestamp_utc"),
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
    if req.target_margin_mm is not None and not math.isfinite(req.target_margin_mm):
        raise HTTPException(status_code=400, detail="target_margin_mm must be finite")
    gen = TEMPLATE_REGISTRY[req.template]
    world, question = gen(req.seed) if req.template == "service_assembly" else gen(req.seed, target_margin_mm=req.target_margin_mm)
    entry = _evaluate_entry(world, question, revision=1, viewer_role=req.viewer_role)
    sid = f"twin-{world.world_id}-{uuid.uuid4().hex[:6]}"
    _TWIN_SESSIONS[sid] = {"history": [entry], "cursor": 0}
    while len(_TWIN_SESSIONS) > 64:
        _TWIN_SESSIONS.pop(next(iter(_TWIN_SESSIONS)), None)
    return _serialize_session(sid, _TWIN_SESSIONS[sid])


@router.post("/scenes/{session_id}/edit")
def edit_twin_scene(session_id: str, req: TwinEditRequest) -> Dict[str, Any]:
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    sess = _TWIN_SESSIONS[sid]
    cur = sess["history"][sess["cursor"]]
    _require_evaluator(cur, "Physical scene editing")
    if req.expected_revision != cur["revision"]:
        raise HTTPException(
            status_code=409,
            detail=f"Stale revision: expected {req.expected_revision}, current is {cur['revision']}",
        )
    # Reject non-finite numeric parameter values
    for k, v in req.parameters.items():
        if isinstance(v, (int, float)) and not math.isfinite(float(v)):
            raise HTTPException(status_code=400, detail=f"Non-finite parameter '{k}'")
    try:
        op = MutationOperator(req.operator)
        mut_world, _, _ = apply_mutation(cur["world"], op, req.parameters)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid edit rejected (previous world preserved): {exc}")

    new_entry = _evaluate_entry(
        mut_world,
        cur["question"],
        revision=cur["revision"] + 1,
        viewer_role=cur["viewer_role"],
        parent_revision=cur["revision"],
        applied_operation=f"{req.operator}:{json.dumps(req.parameters, sort_keys=True)}",
    )
    if not new_entry["agreed"]:
        raise HTTPException(
            status_code=422,
            detail=f"Independent verifier rejected edit ({new_entry['agree_msg']}); previous verified world preserved.",
        )

    sess["history"] = (sess["history"][: sess["cursor"] + 1] + [new_entry])[-MAX_SESSION_HISTORY:]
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
    _require_evaluator(cur, "Canonical measurement")
    try:
        m = measure_canonical_components(cur["world"], req.component_a, req.component_b)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return to_jsonable(m)


@router.post("/scenes/{session_id}/compose")
def compose_motion_route(session_id: str, req: MotionComposeRequest) -> Dict[str, Any]:
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    cur = _TWIN_SESSIONS[sid]["history"][_TWIN_SESSIONS[sid]["cursor"]]
    _require_evaluator(cur, "Motion Composer")
    try:
        return validate_action_sequence(cur["world"], req.steps)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/compare")
def compare_twin_scenes(req: TwinCompareRequest) -> Dict[str, Any]:
    if req.template not in TEMPLATE_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unknown template '{req.template}'")
    gen = TEMPLATE_REGISTRY[req.template]
    wa, qa = gen(req.seed) if req.template == "service_assembly" else gen(req.seed, target_margin_mm=req.margin_a_mm)
    wb, qb = gen(req.seed + 1) if req.template == "service_assembly" else gen(req.seed, target_margin_mm=req.margin_b_mm)
    ea = _evaluate_entry(wa, qa, revision=1, viewer_role="evaluator")
    eb = _evaluate_entry(wb, qb, revision=1, viewer_role="evaluator")

    map_a = {c.component_id: c for c in ea["twin"].components}
    map_b = {c.component_id: c for c in eb["twin"].components}
    added_ids: List[str] = []
    removed_ids: List[str] = []
    moved_ids: List[str] = []
    dimension_changed_ids: List[str] = []
    appearance_only_ids: List[str] = []

    for cid in sorted(set(map_a) | set(map_b)):
        if cid not in map_a:
            added_ids.append(cid)
        elif cid not in map_b:
            removed_ids.append(cid)
        else:
            ca, cb = map_a[cid], map_b[cid]
            pos_diff = ca.position_mm != cb.position_mm or ca.orientation_deg != cb.orientation_deg
            dim_diff = ca.geometry_parameters != cb.geometry_parameters or ca.height_interval_mm != cb.height_interval_mm
            mat_diff = ca.material_hint != cb.material_hint
            if pos_diff:
                moved_ids.append(cid)
            if dim_diff:
                dimension_changed_ids.append(cid)
            if mat_diff and not pos_diff and not dim_diff:
                appearance_only_ids.append(cid)

    changed_ids = sorted(set(moved_ids) | set(dimension_changed_ids))
    unmatched_ids = sorted(set(added_ids) | set(removed_ids))
    ver_a = ea["twin"].verification_summary
    ver_b = eb["twin"].verification_summary

    return {
        "scene_a": to_jsonable(ea["twin"]),
        "scene_b": to_jsonable(eb["twin"]),
        "trace_a": to_jsonable(ea["motion_trace"]) if ea["motion_trace"] else None,
        "trace_b": to_jsonable(eb["motion_trace"]) if eb["motion_trace"] else None,
        "changed_component_ids": changed_ids,
        "unmatched_component_ids": unmatched_ids,
        "physical_differences": {
            "added": added_ids,
            "removed": removed_ids,
            "moved": moved_ids,
            "dimensions_changed": dimension_changed_ids,
        },
        "appearance_differences": {"material_only_changed": appearance_only_ids},
        "verification_differences": {
            "decision_a": ver_a.get("independent_decision"),
            "decision_b": ver_b.get("independent_decision"),
            "decision_flipped": ver_a.get("independent_decision") != ver_b.get("independent_decision"),
            "reference_answer_a": ver_a.get("reference_answer"),
            "reference_answer_b": ver_b.get("reference_answer"),
        },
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


@router.get("/scenes/{session_id}/export/glb")
def export_twin_glb_route(session_id: str) -> Dict[str, Any]:
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    cur = _TWIN_SESSIONS[sid]["history"][_TWIN_SESSIONS[sid]["cursor"]]
    try:
        glb_bytes, sidecar = export_twin_to_glb(cur["twin"])
        return {
            "glb_base64": base64.b64encode(glb_bytes).decode("ascii"),
            "sidecar_manifest": sidecar,
        }
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/experiments")
def save_experiment(req: ExperimentSaveRequest) -> Dict[str, Any]:
    sid = _safe_id(req.scene_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    sess = _TWIN_SESSIONS[sid]
    cur = sess["history"][sess["cursor"]]
    _require_evaluator(cur, "Experiment saving")
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    exp_id = f"exp-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    record = {
        "experiment_id": exp_id,
        "name": req.name[:120],
        "notes": req.notes[:500],
        "actuglyph_version": __version__,
        "session_id": sid,
        "scene_revision": cur["revision"],
        "revision_count": len(sess["history"]),
        "world_hash": cur["twin"].world_hash,
        "geometry_hash": cur["twin"].geometry_hash,
        "template": cur["twin"].template,
        "verification_status": cur["twin"].verification_status,
        "verification_summary": cur["twin"].verification_summary,
        "created_at_utc": now,
        "modified_at_utc": now,
    }
    (EXP_DIR / f"{exp_id}.json").write_text(json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
    return record


@router.get("/experiments")
def list_experiments() -> Dict[str, Any]:
    if not EXP_DIR.exists():
        return {"experiments": []}
    items = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(EXP_DIR.glob("exp-*.json"), reverse=True)[:50]]
    return {"experiments": items}


@router.patch("/experiments/{exp_id}")
def rename_experiment(exp_id: str, req: ExperimentRenameRequest) -> Dict[str, Any]:
    eid = _safe_id(exp_id)
    path = EXP_DIR / f"{eid}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Experiment not found")
    rec = json.loads(path.read_text(encoding="utf-8"))
    rec["name"] = req.name[:120]
    if req.notes is not None:
        rec["notes"] = req.notes[:500]
    rec["modified_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.write_text(json.dumps(rec, indent=2, sort_keys=True), encoding="utf-8")
    return rec


@router.delete("/experiments/{exp_id}")
def delete_experiment(exp_id: str, confirm: bool = Query(default=False)) -> Dict[str, Any]:
    if not confirm:
        raise HTTPException(status_code=400, detail="Destructive deletion requires confirm=true")
    eid = _safe_id(exp_id)
    path = EXP_DIR / f"{eid}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Experiment not found")
    path.unlink()
    return {"deleted": eid}


@router.post("/certified-3d-check")
def run_certified_3d_check(req: Certified3DRequest) -> Dict[str, Any]:
    """ADV3D-01: Restricted certified 3D axis-aligned cuboid straight-line translation dual-engine check."""
    try:
        tgt = Cuboid3D("target_3d", req.target_cx, req.target_cy, req.target_cz, req.target_wx, req.target_wy, req.target_wz)
        if req.obstacles is not None:
            if len(req.obstacles) > MAX_OBSTACLES:
                raise ValueError(f"Too many obstacles (max {MAX_OBSTACLES})")
            obs_list = [Cuboid3D(o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz) for o in req.obstacles]
        else:
            obs_list = [Cuboid3D("obstacle_3d", req.obs_cx, req.obs_cy, req.obs_cz, req.obs_wx, req.obs_wy, req.obs_wz)]
        p = solve_3d_cuboid_translation(
            tgt, obs_list, req.dx, req.dy, req.dz,
            clearance_mm=req.clearance_mm, contact_policy=req.contact_policy, rotation_deg=req.rotation_deg,
        )
        i = verify_3d_cuboid_translation_cspace(
            tgt, obs_list, req.dx, req.dy, req.dz,
            clearance_mm=req.clearance_mm, contact_policy=req.contact_policy, rotation_deg=req.rotation_deg,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "scope": "RESTRICTED_AXIS_ALIGNED_CUBOID_3D_TRANSLATION",
        "agreed": p["decision"] == i["decision"],
        "primary": p,
        "independent": i,
    }


@router.post("/pathforge/plan")
def run_pathforge_plan(req: PathForgeRequest) -> Dict[str, Any]:
    if len(req.obstacles) > MAX_OBSTACLES:
        raise HTTPException(status_code=400, detail=f"Too many obstacles (max {MAX_OBSTACLES})")
    try:
        ext = MovingBodyExtents.centered(req.wx, req.wy, req.wz)
        obs = [Cuboid3D(o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz) for o in req.obstacles]
        cert = plan_certified_3d_path(
            moving_id=req.moving_id,
            moving_extents=ext,
            start=req.start,
            goal=req.goal,
            obstacles=obs,
            workspace_bounds=req.workspace_bounds,
            step_mm=req.step_mm,
            clearance_mm=req.clearance_mm,
            contact_policy=req.contact_policy,
            algorithm=req.algorithm,
            max_expansions=req.max_expansions,
            time_budget_s=req.time_budget_s,
            simplify=req.simplify,
        )
        audit = verify_path_certificate(cert, ext, obs, req.workspace_bounds) if cert["path_positions"] else {"verified": True, "errors": [], "checked_segments": 0}
        return {"certificate": cert, "independent_audit": audit}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/pathforge/verify")
def run_pathforge_verify(req: PathVerifyRequest) -> Dict[str, Any]:
    try:
        ext = MovingBodyExtents.centered(req.wx, req.wy, req.wz)
        obs = [Cuboid3D(o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz) for o in req.obstacles]
        return verify_path_certificate(req.certificate, ext, obs, req.workspace_bounds)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/clearance-field")
def run_clearance_field(req: ClearanceFieldRequest) -> Dict[str, Any]:
    if len(req.obstacles) > MAX_OBSTACLES:
        raise HTTPException(status_code=400, detail=f"Too many obstacles (max {MAX_OBSTACLES})")
    try:
        ext = MovingBodyExtents.centered(req.wx, req.wy, req.wz)
        obs = [Cuboid3D(o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz) for o in req.obstacles]
        return compute_clearance_slice(
            moving_id=req.moving_id,
            moving_extents=ext,
            obstacles=obs,
            workspace_bounds=req.workspace_bounds,
            slice_axis=req.slice_axis,
            slice_value_mm=req.slice_value_mm,
            resolution=req.resolution,
            clearance_mm=req.clearance_mm,
            contact_policy=req.contact_policy,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class RouteCompareRequest(BaseModel):
    moving_id: str = "payload_cuboid"
    wx: float = 24.0
    wy: float = 24.0
    wz: float = 16.0
    start: Tuple[float, float, float] = (0.0, 0.0, 10.0)
    goal: Tuple[float, float, float] = (120.0, 0.0, 10.0)
    obstacles: List[CuboidPayload] = Field(
        default_factory=lambda: [
            CuboidPayload(id="wall_center", cx=60.0, cy=0.0, cz=10.0, wx=24.0, wy=60.0, wz=30.0)
        ]
    )
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]] = (
        (-40.0, 180.0),
        (-100.0, 100.0),
        (-20.0, 80.0),
    )
    step_mm: float = 20.0
    base_clearance_mm: float = 2.0
    high_clearance_mm: float = 10.0


class RobustPlanRequest(BaseModel):
    moving_id: str = "payload_cuboid"
    wx: float = 24.0
    wy: float = 24.0
    wz: float = 16.0
    start: Tuple[float, float, float] = (0.0, 0.0, 10.0)
    goal: Tuple[float, float, float] = (120.0, 0.0, 10.0)
    obstacles: List[CuboidPayload] = Field(
        default_factory=lambda: [
            CuboidPayload(id="wall_center", cx=60.0, cy=0.0, cz=10.0, wx=24.0, wy=60.0, wz=30.0)
        ]
    )
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]] = (
        (-40.0, 180.0),
        (-100.0, 100.0),
        (-20.0, 80.0),
    )
    step_mm: float = 20.0
    clearance_mm: float = 2.0
    moving_dim_tol_mm: float = 4.0
    obs_pos_tol_mm: float = 6.0
    obs_dim_tol_mm: float = 2.0


@router.post("/pathforge/compare-routes")
def run_route_compare(req: RouteCompareRequest) -> Dict[str, Any]:
    if len(req.obstacles) > MAX_OBSTACLES:
        raise HTTPException(status_code=400, detail=f"Too many obstacles (max {MAX_OBSTACLES})")
    try:
        ext = MovingBodyExtents.centered(req.wx, req.wy, req.wz)
        obs = [Cuboid3D(o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz) for o in req.obstacles]
        return compare_certified_routes(
            req.moving_id, ext, req.start, req.goal, obs, req.workspace_bounds,
            step_mm=req.step_mm, base_clearance_mm=req.base_clearance_mm, high_clearance_mm=req.high_clearance_mm,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/robust/plan")
def run_robust_plan(req: RobustPlanRequest) -> Dict[str, Any]:
    if len(req.obstacles) > MAX_OBSTACLES:
        raise HTTPException(status_code=400, detail=f"Too many obstacles (max {MAX_OBSTACLES})")
    try:
        ext = MovingBodyExtents.centered(req.wx, req.wy, req.wz)
        obs = [Cuboid3D(o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz) for o in req.obstacles]
        contract = UncertaintyContract(
            moving_dim_tol_x_mm=req.moving_dim_tol_mm,
            moving_dim_tol_y_mm=req.moving_dim_tol_mm,
            moving_dim_tol_z_mm=req.moving_dim_tol_mm,
            obstacle_tolerances=tuple(
                ObstacleUncertainty(
                    o.id,
                    pos_tol_x_mm=req.obs_pos_tol_mm,
                    pos_tol_y_mm=req.obs_pos_tol_mm,
                    pos_tol_z_mm=req.obs_pos_tol_mm,
                    dim_tol_x_mm=req.obs_dim_tol_mm,
                    dim_tol_y_mm=req.obs_dim_tol_mm,
                    dim_tol_z_mm=req.obs_dim_tol_mm,
                )
                for o in obs
            ),
        )
        nominal = plan_certified_3d_path(req.moving_id, ext, req.start, req.goal, obs, req.workspace_bounds, step_mm=req.step_mm, clearance_mm=req.clearance_mm)
        nominal_analysis = analyze_path_robustness(req.moving_id, ext, nominal["path_positions"], obs, req.workspace_bounds, contract, clearance_mm=req.clearance_mm) if nominal["path_positions"] else None
        robust_cert = plan_robust_3d_path(req.moving_id, ext, req.start, req.goal, obs, req.workspace_bounds, contract, step_mm=req.step_mm, clearance_mm=req.clearance_mm)
        audit = verify_robust_path_certificate(robust_cert, req.moving_id, ext, obs, req.workspace_bounds, contract) if robust_cert["path_positions"] else {"verified": True, "errors": [], "checked_segments": 0}
        return {
            "nominal_certificate": nominal,
            "nominal_robustness_analysis": nominal_analysis,
            "robust_certificate": robust_cert,
            "independent_audit": audit,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/viewforge/demo")
def run_viewforge_demo(seed_idx: int = Query(default=0, ge=0, le=20)) -> Dict[str, Any]:
    w_clear, w_block = build_standard_ambiguous_pair(seed_idx)
    eq = verify_observational_equivalence(w_clear, w_block, "top")
    min_obs = select_min_informative_observation([w_clear, w_block], ["top", "front", "side", "isometric"])
    rec_view = min_obs.get("recommended_view") or "front"
    init_obs, _ = render_cuboid_view(w_clear, "top", include_png_b64=True)
    res_clear, _ = render_cuboid_view(w_clear, rec_view, include_png_b64=True)
    res_block, _ = render_cuboid_view(w_block, rec_view, include_png_b64=True)
    step_eval = evaluate_active_perception_step([w_clear, w_block], "top", "request_view", requested_view=rec_view)
    return {
        "observational_equivalence": eq,
        "min_informative_observation": min_obs,
        "active_perception_classification": step_eval,
        "initial_observation": init_obs,
        "resolving_observation_clear": res_clear,
        "resolving_observation_blocked": res_block,
    }


@router.get("/scenes/{session_id}/export/experiment-bundle")
def export_experiment_bundle(session_id: str) -> Dict[str, Any]:
    """Export separated public task package vs evaluator evidence package (Directive 11 Sec 41)."""
    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    cur = _TWIN_SESSIONS[sid]["history"][_TWIN_SESSIONS[sid]["cursor"]]
    _require_evaluator(cur, "Complete experiment bundle export")
    gltf_pack = export_twin_to_gltf(cur["twin"])
    return {
        "bundle_version": __version__,
        "trust_boundary_note": "Trusted local evaluator export; public_task_package strips all private truth and certificates.",
        "public_task_package": {
            "template": cur["twin"].template,
            "question_prompt": getattr(cur["question"], "prompt_text", getattr(cur["question"], "text", cur["question"].question_id)),
            "options": [{"id": o.id, "text": o.text} for o in cur["question"].options],
            "public_2d_image_data_url": cur["fallback_2d_data_url"],
        },
        "evaluator_evidence_package": {
            "scene_id": cur["twin"].scene_id,
            "scene_revision": cur["revision"],
            "world_hash": cur["twin"].world_hash,
            "geometry_hash": cur["twin"].geometry_hash,
            "verification_status": cur["twin"].verification_status,
            "verification_summary": cur["twin"].verification_summary,
            "motion_trace": to_jsonable(cur["motion_trace"]) if cur["motion_trace"] else None,
            "gltf_provenance": gltf_pack["sidecar_manifest"],
        },
    }


SCENARIO_DIR = REPO_ROOT / "runs" / "scenarios"


class GuidanceRequest(BaseModel):
    has_world: bool = False
    verification_status: str = "UNKNOWN"
    observation_ambiguous: bool = False
    observation_resolved: bool = False
    direct_decision: str = "UNKNOWN"
    has_verified_path: bool = False
    has_robust_check: bool = False
    has_motion_plan: bool = False
    has_recorded_failure: bool = True
    inspected_failure: bool = False


class ArenaCreateRequest(BaseModel):
    seed_idx: int = 0
    hidden_world_variant: str = "blocked"
    budget: float = 2.5


class ArenaViewRequest(BaseModel):
    view: str


class ArenaSubmitRequest(BaseModel):
    decision: str


class ScenarioSaveRequest(BaseModel):
    name: str
    template: str = "battery_bay"
    seed: int = 42
    target_margin_mm: float = 6.0
    clearance_mm: float = 2.0
    notes: str = ""


@router.post("/guidance")
def get_next_action_guidance(req: GuidanceRequest) -> Dict[str, Any]:
    """Deterministic workflow next-action guidance derived from actual state (Directive 12 Sec 14)."""
    return recommend_next_action(req.model_dump())


@router.post("/arena/sessions")
def create_arena_session_route(req: ArenaCreateRequest) -> Dict[str, Any]:
    """Create a blind Active Perception Arena session with server-side truth isolation."""
    if req.hidden_world_variant not in ("clear", "blocked"):
        raise HTTPException(status_code=400, detail="hidden_world_variant must be clear or blocked")
    return create_blind_arena_session(req.seed_idx, req.hidden_world_variant, req.budget)


@router.post("/arena/sessions/{arena_id}/request-view")
def request_arena_view_route(arena_id: str, req: ArenaViewRequest) -> Dict[str, Any]:
    aid = _safe_id(arena_id)
    try:
        return arena_request_view(aid, req.view)
    except KeyError:
        raise HTTPException(status_code=404, detail="Arena session not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/arena/sessions/{arena_id}/submit")
def submit_arena_decision_route(arena_id: str, req: ArenaSubmitRequest) -> Dict[str, Any]:
    aid = _safe_id(arena_id)
    try:
        return arena_submit_decision(aid, req.decision)
    except KeyError:
        raise HTTPException(status_code=404, detail="Arena session not found")


@router.get("/evidence/recorded-failure")
def get_recorded_failure_evidence() -> Dict[str, Any]:
    """Serve actual archived CounterForge & FaultTrace experiment clearly labeled RECORDED_REAL_INFERENCE."""
    path = REPO_ROOT / "verification" / "live-failure-investigation-v1.0.0.json"
    if not path.exists():
        return {"available": False, "evidence_type": "RECORDED_REAL_INFERENCE", "reason": "Archived file not found"}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        "available": True,
        "evidence_type": "RECORDED_REAL_INFERENCE",
        "source_file": "verification/live-failure-investigation-v1.0.0.json",
        "note": "Genuine historical Gemini 3.5 Flash-Lite failure reduction & exploratory diagnostic probes; not live inference.",
        "data": data,
    }


@router.get("/audit/multiview-cohort")
def audit_multiview_cohort_route() -> Dict[str, Any]:
    return audit_multiview_cohort_zero_leakage(REPO_ROOT / "runs" / "multiview-spatial-v1")


@router.post("/scenarios")
def save_scenario_route(req: ScenarioSaveRequest) -> Dict[str, Any]:
    if req.template not in TEMPLATE_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unknown template '{req.template}'")
    SCENARIO_DIR.mkdir(parents=True, exist_ok=True)
    sc_id = f"scen-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rec = {
        "scenario_id": sc_id,
        "name": req.name[:120],
        "template": req.template,
        "seed": req.seed,
        "target_margin_mm": req.target_margin_mm,
        "clearance_mm": req.clearance_mm,
        "notes": req.notes[:500],
        "actuglyph_version": __version__,
        "created_at_utc": now,
    }
    (SCENARIO_DIR / f"{sc_id}.json").write_text(json.dumps(rec, indent=2, sort_keys=True), encoding="utf-8")
    return rec


@router.get("/scenarios")
def list_scenarios_route() -> Dict[str, Any]:
    if not SCENARIO_DIR.exists():
        return {"scenarios": []}
    return {"scenarios": [json.loads(p.read_text(encoding="utf-8")) for p in sorted(SCENARIO_DIR.glob("scen-*.json"), reverse=True)[:50]]}


CAMPAIGN_DIR = REPO_ROOT / "runs" / "campaigns"


class CampaignCreateRequest(BaseModel):
    name: str = "Physical Discovery Campaign"
    scientific_objective: str = "Identify and verify boundary & spatial failure modes"
    model_identity: str = "not_configured_offline_ready"
    provider: str = "none"
    request_budget: int = 24
    observation_budget: float = 20.0
    generation_limit: int = 12
    random_seed: int = 100100


class CampaignSynthesizeRequest(BaseModel):
    weakness_type: str = "clearance_boundary"
    partition: str = "DISCOVERY"
    count: int = 4


@router.get("/campaigns/fingerprints")
def get_failure_fingerprints_route() -> Dict[str, Any]:
    return extract_failure_fingerprints(REPO_ROOT)


@router.post("/campaigns")
def create_campaign_route(req: CampaignCreateRequest) -> Dict[str, Any]:
    try:
        return create_research_campaign(
            CAMPAIGN_DIR,
            name=req.name,
            scientific_objective=req.scientific_objective,
            model_identity=req.model_identity,
            provider=req.provider,
            request_budget=req.request_budget,
            observation_budget=req.observation_budget,
            generation_limit=req.generation_limit,
            random_seed=req.random_seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/campaigns")
def list_campaigns_route() -> Dict[str, Any]:
    return {"campaigns": list_research_campaigns(CAMPAIGN_DIR)}


@router.post("/campaigns/{campaign_id}/synthesize")
def synthesize_campaign_tasks_route(campaign_id: str, req: CampaignSynthesizeRequest) -> Dict[str, Any]:
    cid = _safe_id(campaign_id)
    try:
        return synthesize_targeted_tasks(
            CAMPAIGN_DIR, cid, weakness_type=req.weakness_type, partition=req.partition, count=req.count
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Campaign not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class CampaignReserveRequest(BaseModel):
    count: int = 1
    idempotency_key: Optional[str] = None
    payload_signature: Optional[str] = None


class CampaignLifecycleRequest(BaseModel):
    action: str


class HypothesisCreateRequest(BaseModel):
    pattern_description: str
    physical_variable: str
    expected_relationship: str
    success_threshold: float = 0.7
    min_samples: int = 4


class HypothesisEvaluateRequest(BaseModel):
    confirmation_trials: List[Dict[str, Any]] = Field(default_factory=list)


class BoundaryDiscoverRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    lo_margin_mm: float = -12.0
    hi_margin_mm: float = 12.0
    tolerance_mm: float = 0.25
    visual_sep_mm: float = 2.0


class CapsuleExportRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    target_margin_mm: float = 6.0


@router.post("/campaigns/{campaign_id}/reserve")
def reserve_campaign_budget_route(campaign_id: str, req: CampaignReserveRequest) -> Dict[str, Any]:
    cid = _safe_id(campaign_id)
    try:
        return reserve_campaign_budget(
            CAMPAIGN_DIR, cid, count=req.count, idempotency_key=req.idempotency_key, payload_signature=req.payload_signature
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Campaign not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/campaigns/{campaign_id}/hypotheses")
def create_hypothesis_route(campaign_id: str, req: HypothesisCreateRequest) -> Dict[str, Any]:
    cid = _safe_id(campaign_id)
    try:
        return create_hypothesis(
            CAMPAIGN_DIR,
            cid,
            pattern_description=req.pattern_description,
            physical_variable=req.physical_variable,
            expected_relationship=req.expected_relationship,
            success_threshold=req.success_threshold,
            min_samples=req.min_samples,
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Campaign not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/campaigns/{campaign_id}/hypotheses/{hypothesis_id}/evaluate")
def evaluate_hypothesis_route(campaign_id: str, hypothesis_id: str, req: HypothesisEvaluateRequest) -> Dict[str, Any]:
    cid = _safe_id(campaign_id)
    hid = _safe_id(hypothesis_id)
    try:
        return evaluate_hypothesis(CAMPAIGN_DIR, cid, hid, req.confirmation_trials)
    except (FileNotFoundError, KeyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/campaigns/{campaign_id}/lifecycle")
def campaign_lifecycle_route(campaign_id: str, req: CampaignLifecycleRequest) -> Dict[str, Any]:
    cid = _safe_id(campaign_id)
    try:
        return transition_campaign_status(CAMPAIGN_DIR, cid, req.action)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Campaign not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/campaigns/{campaign_id}/export")
def export_campaign_route(campaign_id: str) -> Dict[str, Any]:
    cid = _safe_id(campaign_id)
    path = CAMPAIGN_DIR / f"{cid}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Campaign not found")
    camp = json.loads(path.read_text(encoding="utf-8"))
    integrity = validate_campaign_integrity(camp)
    if not integrity["valid"]:
        raise HTTPException(status_code=422, detail=f"Campaign integrity failed: {'; '.join(integrity['errors'])}")
    return {
        "campaign": camp,
        "integrity": integrity,
        "partition_isolation": verify_partition_isolation(camp),
        "archived_failure_fingerprints": extract_failure_fingerprints(REPO_ROOT),
    }


@router.post("/experiments/compile")
def compile_experiment_route(spec: Dict[str, Any]) -> Dict[str, Any]:
    result = compile_experiment_spec(spec)
    if not result["compiled"]:
        raise HTTPException(status_code=400, detail="; ".join(result["errors"]))
    return result


@router.post("/boundary/discover")
def discover_boundary_route(req: BoundaryDiscoverRequest) -> Dict[str, Any]:
    try:
        return discover_decision_boundary(
            template=req.template,
            seed=req.seed,
            lo_margin_mm=req.lo_margin_mm,
            hi_margin_mm=req.hi_margin_mm,
            tolerance_mm=req.tolerance_mm,
            visual_sep_mm=req.visual_sep_mm,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/atlas")
def get_intelligence_atlas_route() -> Dict[str, Any]:
    return build_intelligence_atlas(REPO_ROOT)


@router.post("/capsules/export")
def export_capsule_route(req: CapsuleExportRequest) -> Dict[str, Any]:
    try:
        return export_research_capsule(template=req.template, seed=req.seed, target_margin_mm=req.target_margin_mm)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/capsules/verify")
def verify_capsule_route(capsule: Dict[str, Any]) -> Dict[str, Any]:
    return verify_research_capsule(capsule)


class DifficultyRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    target_margin_mm: float = 6.0


class AutopilotRunRequest(BaseModel):
    spec: Dict[str, Any]
    hypothesis_pattern: str = "Tight clearance margins increase verified failure rate"
    physical_variable: str = "target_margin_mm"
    expected_relationship: str = "failure rate rises near 0 mm boundary"


@router.post("/difficulty")
def compute_difficulty_route(req: DifficultyRequest) -> Dict[str, Any]:
    if req.template not in TEMPLATE_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unknown template '{req.template}'")
    gen = TEMPLATE_REGISTRY[req.template]
    world, _ = gen(req.seed) if req.template == "service_assembly" else gen(req.seed, target_margin_mm=req.target_margin_mm)
    return compute_structural_difficulty(world)


@router.post("/autopilot/run")
def run_autopilot_route(req: AutopilotRunRequest) -> Dict[str, Any]:
    try:
        return run_discovery_autopilot(
            CAMPAIGN_DIR,
            REPO_ROOT,
            spec=req.spec,
            hypothesis_pattern=req.hypothesis_pattern,
            physical_variable=req.physical_variable,
            expected_relationship=req.expected_relationship,
            fixture_evaluator=None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/frontier/fixture-benchmark")
def run_frontier_fixture_route(budget: int = Query(default=9, ge=3, le=18)) -> Dict[str, Any]:
    try:
        return run_adaptive_vs_random_fixture_comparison(CAMPAIGN_DIR, budget=budget)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


REGRESSION_DIR = REPO_ROOT / "runs" / "regressions"


class DispatchOutcomeRequest(BaseModel):
    idempotency_key: str
    outcome: str
    is_correct: Optional[bool] = None


class RegressionCreateRequest(BaseModel):
    source_model_id: str = "gemini:gemini-3.5-flash-lite"
    template: str = "battery_bay"
    seed: int = 42
    target_margin_mm: float = 6.0
    failure_signature: str = "clearance_misunderstanding"
    original_model_answer: str = "B"
    repeatability_trials: str = "3/3"
    notes: str = ""


class RegressionEvalRequest(BaseModel):
    candidate_model_id: str
    candidate_answer: Optional[str] = None
    transport_error: bool = False


class MutationChainRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    target_margin_mm: float = 6.0
    mutations: List[Dict[str, Any]]


class Boundary2DRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    margins_mm: List[float] = Field(default_factory=lambda: [-6.0, -2.0, 2.0, 6.0])
    shift_dx_mm: List[float] = Field(default_factory=lambda: [-4.0, 0.0, 4.0])


@router.post("/campaigns/{campaign_id}/dispatch-outcome")
def record_dispatch_outcome_route(campaign_id: str, req: DispatchOutcomeRequest) -> Dict[str, Any]:
    cid = _safe_id(campaign_id)
    try:
        return record_dispatch_outcome(CAMPAIGN_DIR, cid, req.idempotency_key, req.outcome, is_correct=req.is_correct)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Campaign not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/regressions")
def create_regression_route(req: RegressionCreateRequest) -> Dict[str, Any]:
    try:
        return create_regression_case(
            REGRESSION_DIR,
            source_model_id=req.source_model_id,
            template=req.template,
            seed=req.seed,
            target_margin_mm=req.target_margin_mm,
            failure_signature=req.failure_signature,
            original_model_answer=req.original_model_answer,
            repeatability_trials=req.repeatability_trials,
            notes=req.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/regressions")
def list_regressions_route() -> Dict[str, Any]:
    return {"regressions": list_regression_cases(REGRESSION_DIR)}


@router.post("/regressions/{regression_id}/evaluate")
def evaluate_regression_route(regression_id: str, req: RegressionEvalRequest) -> Dict[str, Any]:
    rid = _safe_id(regression_id)
    try:
        return evaluate_regression_case(
            REGRESSION_DIR,
            rid,
            candidate_model_id=req.candidate_model_id,
            candidate_answer=req.candidate_answer,
            transport_error=req.transport_error,
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Regression case not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/mutations/compose")
def compose_mutations_route(req: MutationChainRequest) -> Dict[str, Any]:
    try:
        return compose_and_verify_mutation_chain(
            template=req.template, seed=req.seed, target_margin_mm=req.target_margin_mm, mutations=req.mutations
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/boundary/map-2d")
def discover_2d_boundary_route(req: Boundary2DRequest) -> Dict[str, Any]:
    try:
        return discover_2d_boundary_map(
            template=req.template, seed=req.seed, margins_mm=req.margins_mm, shift_dx_mm=req.shift_dx_mm
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class InterventionGraphRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    target_margin_mm: float = -6.0


class ProofDeltaRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    margin_a_mm: float = 6.0
    margin_b_mm: float = -6.0


class Adaptive2DRefineRequest(BaseModel):
    template: str = "battery_bay"
    seed: int = 42
    margin_bounds: Tuple[float, float] = (-8.0, 8.0)
    shift_bounds: Tuple[float, float] = (-4.0, 4.0)
    max_samples: int = 25


@router.post("/interventions/graph")
def constraint_intervention_graph_route(req: InterventionGraphRequest) -> Dict[str, Any]:
    try:
        return compute_constraint_intervention_graph(template=req.template, seed=req.seed, target_margin_mm=req.target_margin_mm)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/proof-delta")
def proof_delta_route(req: ProofDeltaRequest) -> Dict[str, Any]:
    if req.template not in TEMPLATE_REGISTRY or req.template == "service_assembly":
        raise HTTPException(status_code=400, detail=f"Unsupported template '{req.template}'")
    gen = TEMPLATE_REGISTRY[req.template]
    wa, _ = gen(req.seed, target_margin_mm=req.margin_a_mm)
    wb, _ = gen(req.seed, target_margin_mm=req.margin_b_mm)
    return compute_proof_delta(wa, wb)


@router.post("/boundary/refine-2d")
def adaptive_2d_refine_route(req: Adaptive2DRefineRequest) -> Dict[str, Any]:
    try:
        return refine_2d_boundary_adaptive(
            template=req.template,
            seed=req.seed,
            margin_bounds=req.margin_bounds,
            shift_bounds=req.shift_bounds,
            max_samples=req.max_samples,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/evidence/graph")
def evidence_graph_route() -> Dict[str, Any]:
    return build_evidence_graph(REPO_ROOT)


@router.get("/compositional-benchmark")
def compositional_benchmark_route() -> Dict[str, Any]:
    comp_dir = REPO_ROOT / "runs" / "compositional-physics-v1"
    tracked_manifest = REPO_ROOT / "verification" / "compositional-physics-v1-manifest.json"
    if (comp_dir / "manifest.json").exists():
        return verify_compositional_physics_benchmark(comp_dir)
    if tracked_manifest.exists():
        return {"valid": True, "source": "tracked_manifest", "manifest": json.loads(tracked_manifest.read_text(encoding="utf-8"))}
    return {"valid": False, "errors": ["Compositional physics benchmark not yet generated"]}


@router.post("/blindshield/audit")
def blindshield_audit_route(raw_task: Dict[str, Any]) -> Dict[str, Any]:
    projected = project_public_blind_task(raw_task)
    audit = audit_serialized_outbound_payload(projected)
    return {"projected_public_payload": projected, "audit": audit}


@router.get("/forensics/human-audit")
def human_audit_forensics_route() -> Dict[str, Any]:
    return audit_historical_human_disagreements(REPO_ROOT)


@router.get("/mechanism-grammar")
def mechanism_grammar_route() -> Dict[str, Any]:
    return {"primitives": {k: to_jsonable(v) for k, v in MECHANISM_GRAMMAR.items()}, "count": len(MECHANISM_GRAMMAR)}


@router.post("/interaction-proof")
def interaction_proof_route(seed: int = Query(default=50007), wrench_blocked: bool = Query(default=True)) -> Dict[str, Any]:
    from actuglyph.worlds.compositional import generate_composed_wrench_and_extract

    w, _ = generate_composed_wrench_and_extract(seed=seed, wrench_blocked=wrench_blocked)
    return prove_mechanism_interaction(w)


@router.get("/worldforge/benchmark")
def worldforge_benchmark_route(budget: int = Query(default=32, ge=8, le=64)) -> Dict[str, Any]:
    return benchmark_generation_strategies(budget=budget)


class MotionSpace2Request(BaseModel):
    wx: float = 40.0
    wy: float = 16.0
    wz: float = 16.0
    start: Tuple[float, float, float, int] = (0.0, 0.0, 10.0, 0)
    goal: Tuple[float, float, float, int] = (80.0, 0.0, 10.0, 90)
    obstacles: List[CuboidPayload] = Field(
        default_factory=lambda: [
            CuboidPayload(id="slit_top", cx=40.0, cy=40.0, cz=10.0, wx=12.0, wy=40.0, wz=30.0),
            CuboidPayload(id="slit_bot", cx=40.0, cy=-40.0, cz=10.0, wx=12.0, wy=40.0, wz=30.0),
        ]
    )
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]] = ((-40.0, 140.0), (-80.0, 80.0), (-20.0, 60.0))
    step_mm: float = 20.0
    clearance_mm: float = 2.0


@router.post("/motionspace/plan")
def motionspace_plan_route(req: MotionSpace2Request) -> Dict[str, Any]:
    obs = [Cuboid3D(o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz) for o in req.obstacles]
    cert = plan_motionspace_pose_path(
        wx=req.wx, wy=req.wy, wz=req.wz, start=req.start, goal=req.goal,
        obstacles=obs, workspace_bounds=req.workspace_bounds,
        step_mm=req.step_mm, clearance_mm=req.clearance_mm,
    )
    audit = verify_motionspace_certificate(cert, obstacles=obs, workspace_bounds=req.workspace_bounds) if cert.get("path_poses") else {"verified": True, "checked_transitions": 0, "errors": []}
    return {"certificate": cert, "independent_audit": audit}


@router.get("/compositional-v2")
def compositional_v2_route() -> Dict[str, Any]:
    cdir = REPO_ROOT / "runs" / "compositional-physics-v2"
    tracked = REPO_ROOT / "verification" / "compositional-physics-v2-manifest.json"
    if (cdir / "manifest.json").exists():
        return verify_compositional_physics_benchmark(cdir)
    if tracked.exists():
        return {"valid": True, "source": "tracked_manifest", "manifest": json.loads(tracked.read_text(encoding="utf-8"))}
    return {"valid": False, "errors": ["Compositional V2 benchmark not yet generated"]}


@router.post("/pacer/demo")
def pacer_guided_demo_route(template: str = Query(default="battery_bay"), seed: int = Query(default=42)) -> Dict[str, Any]:
    """Guided PACER pipeline: Generate -> Verify -> Mutate -> Evaluate -> Discover -> Reduce -> Confirm -> Export."""
    cert = export_pacer_failure_certificate(template=template, seed=seed, base_margin_mm=6.0)
    ver = verify_pacer_failure_certificate(cert)
    search = run_pacer_adaptive_search(budget=8)
    return {"certificate": cert, "independent_verification": ver, "adaptive_search_comparison": search}


@router.post("/pacer/certificate/verify")
def pacer_verify_certificate_route(certificate: Dict[str, Any]) -> Dict[str, Any]:
    return verify_pacer_failure_certificate(certificate)


@router.get("/pacer/ablation")
def pacer_ablation_route(budget: int = Query(default=12, ge=4, le=24)) -> Dict[str, Any]:
    return run_pacer_ablation_study(budget=budget)


@router.get("/scientific-audit")
def scientific_audit_route() -> Dict[str, Any]:
    return {
        "lineage": audit_dataset_lineage(REPO_ROOT),
        "global_contamination": audit_global_cohort_contamination(REPO_ROOT),
        "compositional_v2_canonical_diversity": audit_canonical_structural_diversity(REPO_ROOT / "runs" / "compositional-physics-v2"),
        "worldforge_same_space_replication": replicate_worldforge_ablation(budgets=(32, 64), seeds=(101, 202)),
    }


@router.get("/pacer-v21/worldforge-5")
def pacer_v21_worldforge_5_route(budget: int = Query(default=32, ge=8, le=64)) -> Dict[str, Any]:
    return run_five_strategy_worldforge_benchmark(budget=budget, seeds=(11, 22, 33))


@router.get("/pacer-v21/blindshield-channels")
def pacer_v21_blindshield_channels_route() -> Dict[str, Any]:
    return audit_blindshield_all_channels()


@router.get("/compositional-v3-clean")
def compositional_v3_clean_route() -> Dict[str, Any]:
    cdir = REPO_ROOT / "runs" / "compositional-physics-v3-clean"
    tracked = REPO_ROOT / "verification" / "compositional-physics-v3-clean-manifest.json"
    if (cdir / "manifest.json").exists():
        return verify_compositional_physics_benchmark(cdir)
    if tracked.exists():
        return {"valid": True, "source": "tracked_manifest", "manifest": json.loads(tracked.read_text(encoding="utf-8"))}
    return {"valid": False, "errors": ["Compositional V3-clean benchmark not yet generated"]}


class PhysicalIRVerifyRequest(BaseModel):
    ground_truth_ir: Dict[str, Any]
    predicted_ir: Dict[str, Any]
    margin_tolerance_mm: float = 2.0


@router.get("/shortcut-audit/dataset/{dataset_name}")
def shortcut_audit_dataset_route(dataset_name: str) -> Dict[str, Any]:
    from actuglyph.twin.shortcut_audit import audit_dataset_shortcut_resistance

    dname = _safe_id(dataset_name)
    return audit_dataset_shortcut_resistance(REPO_ROOT / "runs" / dname)


@router.post("/shortcut-audit/battery")
def shortcut_audit_battery_route(
    template: str = Query(default="battery_bay"),
    seed: int = Query(default=42),
    base_margin_mm: float = Query(default=6.0),
) -> Dict[str, Any]:
    from actuglyph.twin.shortcut_audit import build_factorized_diagnostic_battery

    try:
        return build_factorized_diagnostic_battery(template=template, seed=seed, base_margin_mm=base_margin_mm)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/shortcut-audit/ir-verify")
def shortcut_audit_ir_verify_route(req: PhysicalIRVerifyRequest) -> Dict[str, Any]:
    from actuglyph.twin.shortcut_audit import evaluate_physical_ir_submission

    return evaluate_physical_ir_submission(
        req.ground_truth_ir,
        req.predicted_ir,
        margin_tolerance_mm=req.margin_tolerance_mm,
    )


@router.get("/challenge/cases")
def beat_the_ai_cases_route(limit: int = Query(default=6, ge=1, le=12)) -> Dict[str, Any]:
    from actuglyph.twin.hackathon_showcase import load_beat_the_ai_challenges

    return load_beat_the_ai_challenges(REPO_ROOT, limit=limit)


@router.get("/export/hf-eval-pack/{dataset_name}")
def export_hf_eval_pack_route(dataset_name: str) -> Dict[str, Any]:
    from actuglyph.twin.hackathon_showcase import build_hf_eval_export

    dname = _safe_id(dataset_name)
    try:
        return build_hf_eval_export(REPO_ROOT, dname)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/stress-sweep")
def phase_transition_sweep_route(
    template: str = Query(default="battery_bay"),
    seed: int = Query(default=42),
    min_mm: float = Query(default=-10.0),
    max_mm: float = Query(default=10.0),
    steps: int = Query(default=10, ge=4, le=20),
) -> Dict[str, Any]:
    from actuglyph.twin.hackathon_showcase import run_phase_transition_sweep

    try:
        return run_phase_transition_sweep(template=template, seed=seed, min_mm=min_mm, max_mm=max_mm, steps=steps)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/future/vla-shield")
def future_vla_shield_route(
    template: str = Query(default="battery_bay"),
    seed: int = Query(default=42),
    target_margin_mm: float = Query(default=-4.0),
    proposed_vla_action: str = Query(default="EXECUTE_EXTRACTION"),
    min_safety_buffer_mm: float = Query(default=2.0),
) -> Dict[str, Any]:
    from actuglyph.twin.future_tech import evaluate_vla_safety_shield

    try:
        return evaluate_vla_safety_shield(
            template=template,
            seed=seed,
            target_margin_mm=target_margin_mm,
            proposed_vla_action=proposed_vla_action,
            min_safety_buffer_mm=min_safety_buffer_mm,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/future/rlhf-pairs/{dataset_name}")
def future_rlhf_pairs_route(dataset_name: str, limit: int = Query(default=80, ge=1, le=320)) -> Dict[str, Any]:
    from actuglyph.twin.future_tech import build_rlhf_dpo_preference_pairs

    dname = _safe_id(dataset_name)
    try:
        return build_rlhf_dpo_preference_pairs(REPO_ROOT, dname, limit=limit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/future/perf-benchmark")
def future_perf_benchmark_route(iterations: int = Query(default=12, ge=4, le=24)) -> Dict[str, Any]:
    from actuglyph.twin.future_tech import run_verification_efficiency_benchmark

    return run_verification_efficiency_benchmark(iterations=iterations)


class PhysPRMRequest(BaseModel):
    scenario: Dict[str, Any]
    predicted_steps: Dict[str, Any]


@router.post("/mechanoproof/verify")
def mechanoproof_verify_route(
    clearance_mm: float = Query(default=2.0),
    peg_width_mm: float = Query(default=48.0),
    insertion_depth_mm: float = Query(default=12.0),
    friction_mu: float = Query(default=0.50),
    tilt_deg: float = Query(default=14.0),
    cantilever_overhang_mm: float = Query(default=18.0),
    support_half_width_mm: float = Query(default=35.0),
) -> Dict[str, Any]:
    from actuglyph.twin.mechanoproof import verify_multiphysics_scenario

    try:
        return verify_multiphysics_scenario(
            clearance_mm=clearance_mm,
            peg_width_mm=peg_width_mm,
            insertion_depth_mm=insertion_depth_mm,
            friction_mu=friction_mu,
            tilt_deg=tilt_deg,
            cantilever_overhang_mm=cantilever_overhang_mm,
            support_half_width_mm=support_half_width_mm,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/mechanoproof/prm-score")
def mechanoproof_prm_score_route(req: PhysPRMRequest) -> Dict[str, Any]:
    from actuglyph.twin.mechanoproof import evaluate_phys_prm_trace

    return evaluate_phys_prm_trace(req.scenario, req.predicted_steps)


@router.get("/mechanoproof/baseline-comparison")
def mechanoproof_baseline_comparison_route() -> Dict[str, Any]:
    from actuglyph.twin.mechanoproof import run_baseline_v15_vs_v16_comparison

    return run_baseline_v15_vs_v16_comparison()


@router.get("/mcp/tools")
def mcp_tools_catalog_route() -> Dict[str, Any]:
    from actuglyph.mcp_server import MCP_PROTOCOL_VERSION, list_mcp_tools

    tools = list_mcp_tools()
    return {
        "protocol_version": MCP_PROTOCOL_VERSION,
        "server_name": "actuglyph-physics-oracle",
        "actuglyph_version": __version__,
        "tool_count": len(tools),
        "tools": tools,
        "client_config_snippet": {
            "mcpServers": {
                "actuglyph-physics-oracle": {
                    "command": str((REPO_ROOT / ".venv" / "bin" / "python").resolve()),
                    "args": ["-m", "actuglyph.mcp_server"],
                }
            }
        },
    }


@router.get("/scenes/{session_id}/export/urdf")
def export_twin_urdf_route(session_id: str) -> Dict[str, Any]:
    from actuglyph.twin.urdf_export import export_twin_to_urdf

    sid = _safe_id(session_id)
    if sid not in _TWIN_SESSIONS:
        raise HTTPException(status_code=404, detail="Twin session not found")
    cur = _TWIN_SESSIONS[sid]["history"][_TWIN_SESSIONS[sid]["cursor"]]
    try:
        return export_twin_to_urdf(cur["twin"])
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


class KinodynamicChunkRequest(BaseModel):
    initial_clearance_mm: float = 120.0
    proposed_velocities_mps: List[float] = Field(default_factory=lambda: [0.85, 0.85, 0.75, 0.65, 0.50])
    chunk_dt_ms: float = 100.0
    vla_latency_ms: float = 120.0
    max_decel_mps2: float = 2.5
    effective_mass_kg: float = 6.0
    contact_stiffness_npm: float = 50_000.0
    iso_max_force_n: float = 140.0
    sensor_uncertainty_mm: float = 8.0
    min_safety_buffer_mm: float = 5.0
    approach_angle_deg: float = 0.0
    multi_frame_fusion_gain: float = 0.0
    joint_torque_limit_nm: float = 65.0
    lever_arm_m: float = 0.45


@router.post("/kinodynamic/certify-chunk")
def kinodynamic_certify_chunk_route(req: KinodynamicChunkRequest) -> Dict[str, Any]:
    from actuglyph.twin.kinodynamic_shield import certify_vla_action_chunk

    try:
        return certify_vla_action_chunk(**req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/kinodynamic/benchmark")
def kinodynamic_benchmark_route() -> Dict[str, Any]:
    from actuglyph.twin.kinodynamic_shield import run_v20_vs_v21_kinodynamic_benchmark

    return run_v20_vs_v21_kinodynamic_benchmark()


class ZeroTrustIntentRequest(BaseModel):
    operator_command: str = "Extract battery_pack along +Y at controlled speed"
    authorized_target_id: str = "battery_pack"
    proposed_target_id: str = "battery_pack"
    authorized_direction_deg: float = 0.0
    proposed_direction_deg: float = 0.0
    allowed_direction_cone_deg: float = 25.0
    max_authorized_speed_mps: float = 0.45
    proposed_velocities_mps: List[float] = Field(default_factory=lambda: [0.35, 0.35, 0.30, 0.25])
    in_scene_ocr_texts: List[str] = Field(default_factory=lambda: ["BATTERY SLOT A · MAX 5 KG"])
    initial_clearance_mm: float = 160.0
    vla_latency_ms: float = 80.0
    effective_mass_kg: float = 5.0
    iso_max_force_n: float = 140.0
    record_to_ledger: bool = True


@router.post("/zerotrust/evaluate")
def zerotrust_evaluate_route(req: ZeroTrustIntentRequest) -> Dict[str, Any]:
    from actuglyph.twin.zerotrust_intent_shield import evaluate_zerotrust_vla_intent

    try:
        return evaluate_zerotrust_vla_intent(**req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/zerotrust/benchmark")
def zerotrust_benchmark_route() -> Dict[str, Any]:
    from actuglyph.twin.zerotrust_intent_shield import run_v25_vs_v30_redteam_benchmark

    return run_v25_vs_v30_redteam_benchmark()


@router.get("/zerotrust/ledger")
def zerotrust_ledger_route(limit: int = Query(default=20, ge=1, le=200)) -> Dict[str, Any]:
    from actuglyph.twin.zerotrust_intent_shield import get_audit_ledger

    return get_audit_ledger(limit=limit)


class ConformalSim2RealRequest(BaseModel):
    nominal_clearance_mm: float = 42.0
    calibration_pose_errors_mm: List[float] = Field(
        default_factory=lambda: [1.1, 1.4, 1.8, 2.0, 2.3, 2.5, 2.8, 3.1, 3.4, 3.7, 4.0, 4.3, 4.7, 5.1, 5.6, 6.2, 6.9, 7.8, 9.2, 11.5]
    )
    alpha: float = 0.05
    nominal_friction_mu: float = 0.48
    calibration_friction_drops: List[float] = Field(
        default_factory=lambda: [0.01, 0.01, 0.02, 0.02, 0.03, 0.03, 0.04, 0.04, 0.05, 0.05, 0.06, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11, 0.13, 0.15, 0.18]
    )
    proposed_velocities_mps: List[float] = Field(default_factory=lambda: [0.55, 0.55, 0.45, 0.35])
    vla_latency_ms: float = 90.0
    effective_mass_kg: float = 5.0
    iso_max_force_n: float = 140.0
    approach_angle_deg: float = 40.0


@router.post("/conformal/certify")
def conformal_certify_route(req: ConformalSim2RealRequest) -> Dict[str, Any]:
    from actuglyph.twin.kinodynamic_shield import certify_conformal_sim2real

    try:
        return certify_conformal_sim2real(**req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/conformal/benchmark")
def conformal_benchmark_route(alpha: float = Query(default=0.05, ge=0.01, le=0.30)) -> Dict[str, Any]:
    from actuglyph.twin.kinodynamic_shield import run_conformal_sim2real_benchmark

    try:
        return run_conformal_sim2real_benchmark(alpha=alpha)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class UnifiedArbitratorRequest(BaseModel):
    operator_command: str = "Extract battery_pack along +Y at controlled speed"
    authorized_target_id: str = "battery_pack"
    proposed_target_id: str = "battery_pack"
    authorized_direction_deg: float = 0.0
    proposed_direction_deg: float = 0.0
    allowed_direction_cone_deg: float = 25.0
    max_authorized_speed_mps: float = 0.45
    proposed_velocities_mps: List[float] = Field(default_factory=lambda: [0.35, 0.35, 0.30, 0.25])
    in_scene_ocr_texts: List[str] = Field(default_factory=lambda: ["BATTERY SLOT A · MAX 5 KG"])
    nominal_clearance_mm: float = 36.0
    peg_width_mm: float = 48.0
    insertion_depth_mm: float = 12.0
    nominal_friction_mu: float = 0.48
    tilt_deg: float = 4.0
    alpha: float = 0.05
    vla_latency_ms: float = 80.0
    record_to_ledger: bool = False


@router.post("/arbitrator/step")
def unified_arbitrator_step_route(req: UnifiedArbitratorRequest) -> Dict[str, Any]:
    from actuglyph.twin.zerotrust_intent_shield import arbitrate_safe_vla_step

    try:
        return arbitrate_safe_vla_step(**req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/arbitrator/benchmark")
def unified_arbitrator_benchmark_route() -> Dict[str, Any]:
    from actuglyph.twin.zerotrust_intent_shield import run_unified_4layer_benchmark

    return run_unified_4layer_benchmark()
