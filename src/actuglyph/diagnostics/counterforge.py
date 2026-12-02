"""CounterForge: Verified delta-debugging failure minimization with scene-hash deduplication and fresh confirmation."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from actuglyph.domain import (
    DiagnosticRecord,
    PolygonShape,
    PublicTaskRecord,
    QuestionContract,
    SolverDecision,
    World,
)
from actuglyph.evaluation.adapters import ModelAdapter
from actuglyph.evidence import validate_visual_evidence
from actuglyph.geometry import solve_action
from actuglyph.render import render_public_png
from actuglyph.verifier import check_agreement, verify_action


def world_complexity(world: World) -> Tuple[int, int, int, int]:
    comp_count = len(world.components)
    constraint_count = len(world.fasteners) + len(world.attachments) + len(world.constraints.allowed_contacts)
    vertices = sum(len(c.shape.vertices_mm) if isinstance(c.shape, PolygonShape) else 4 for c in world.components)
    visual_elements = comp_count + len(world.fasteners) + len(world.allowed_actions) + (1 if world.camera.grid_visible else 0)
    return (comp_count, constraint_count, vertices, visual_elements)


def _check_repeatable_failure(
    adapter: ModelAdapter,
    task: PublicTaskRecord,
    image_path: Path,
    reference_answer: str,
    repeats: int = 3,
    min_failures: int = 2,
) -> Tuple[bool, Tuple[bool, ...], int]:
    outcomes: List[bool] = []
    for _ in range(repeats):
        resp = adapter.evaluate(task, image_path=image_path)
        outcomes.append((not resp.transport_error) and (not resp.parse_error) and (resp.parsed_answer == reference_answer))
    return (sum(1 for ok in outcomes if not ok) >= min_failures, tuple(outcomes), repeats)


def reduce_counterexample(
    world: World,
    question: QuestionContract,
    public_task: PublicTaskRecord,
    reference_answer: str,
    adapter: ModelAdapter,
    work_dir: Path,
    max_requests: int = 18,
    repeats: int = 3,
) -> Tuple[World, DiagnosticRecord]:
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    orig_complexity = world_complexity(world)
    requests_used = 0
    steps: List[Dict[str, Any]] = []
    seen_hashes: set[str] = {world.canonical_hash()}

    base_img = work_dir / "cf_orig.png"
    render_public_png(world, question, base_img)
    rep_fail, init_outcomes, used = _check_repeatable_failure(
        adapter, public_task, base_img, reference_answer, repeats=min(repeats, max_requests)
    )
    requests_used += used

    if not rep_fail:
        rec = DiagnosticRecord(
            diagnostic_id=f"cf-{public_task.task_id}",
            kind="counterforge_reduction",
            source_task_id=public_task.task_id,
            model_id=adapter.model_id,
            is_mock=adapter.is_mock,
            timestamp_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            repeatable_failure_confirmed=False,
            repeat_outcomes=init_outcomes,
            original_complexity=orig_complexity,
            reduced_complexity=orig_complexity,
            reduction_steps=({"step": 0, "status": "unstable_or_correct", "outcomes": list(init_outcomes)},),
            termination_reason="initial_failure_not_repeatable",
            requests_consumed=requests_used,
        )
        return world, rec

    best_world = world
    best_complexity = orig_complexity
    best_img = base_img
    action_id = world.goal_action_id or world.allowed_actions[0].id
    required_set = set(question.required_evidence_ids)

    ops: List[str] = [
        f"remove_component:{c.id}" for c in best_world.components if c.id not in required_set and c.role != "target"
    ]
    if best_world.camera.grid_visible:
        ops.append("disable_grid")

    termination = "exhausted_candidates"
    step_idx = 0
    for op_name in ops:
        if requests_used + repeats > max_requests:
            termination = "request_budget_exhausted"
            break
        step_idx += 1
        if op_name.startswith("remove_component:"):
            cid = op_name.split(":", 1)[1]
            cand_world = best_world.with_updates(
                world_id=f"{best_world.world_id}-r{step_idx}",
                components=tuple(c for c in best_world.components if c.id != cid),
            )
        else:
            cand_world = best_world.with_updates(
                world_id=f"{best_world.world_id}-r{step_idx}",
                camera=best_world.camera.with_updates(grid_visible=False),
            )

        chash = cand_world.canonical_hash()
        if chash in seen_hashes:
            continue
        seen_hashes.add(chash)

        cand_comp = world_complexity(cand_world)
        if not (cand_comp < best_complexity):
            continue

        p_res = solve_action(cand_world, action_id)
        i_res = verify_action(cand_world, action_id)
        ok, msg, _ = check_agreement(p_res, i_res, world=cand_world, action_id=action_id)
        if not ok:
            steps.append({"step": step_idx, "op": op_name, "accepted": False, "reason": f"verifier:{msg}"})
            continue
        is_feas = p_res.decision == SolverDecision.FEASIBLE
        expected_text = "Yes" if is_feas else "No"
        cand_ref = next((o.id for o in question.options if o.text.lower() == expected_text.lower()), "")
        if cand_ref != reference_answer:
            steps.append({"step": step_idx, "op": op_name, "accepted": False, "reason": "reference_answer_changed"})
            continue

        cand_img = work_dir / f"cf_step_{step_idx}.png"
        cand_sha = render_public_png(cand_world, question, cand_img)
        margin = i_res.witness.signed_margin_mm if i_res.witness else None
        vis = validate_visual_evidence(cand_world, question, cand_img, signed_margin_mm=margin)
        if not vis.passed:
            steps.append({"step": step_idx, "op": op_name, "accepted": False, "reason": "vision_guard_rejected"})
            continue

        cand_pub = public_task.with_updates(image_sha256=cand_sha)
        still_fails, outs, used = _check_repeatable_failure(adapter, cand_pub, cand_img, reference_answer, repeats=repeats)
        requests_used += used
        if still_fails:
            best_world = cand_world
            best_complexity = cand_comp
            best_img = cand_img
            steps.append({"step": step_idx, "op": op_name, "accepted": True, "complexity": list(cand_comp), "outcomes": list(outs)})
        else:
            steps.append({"step": step_idx, "op": op_name, "accepted": False, "reason": "failure_disappeared", "outcomes": list(outs)})

    # Fresh confirmation trials on final reduced world if budget remains
    conf_outcomes: Tuple[bool, ...] = ()
    if best_world is not world and requests_used + 2 <= max_requests:
        _, conf_outcomes, used = _check_repeatable_failure(adapter, public_task, best_img, reference_answer, repeats=2, min_failures=1)
        requests_used += used

    rec = DiagnosticRecord(
        diagnostic_id=f"cf-{public_task.task_id}",
        kind="counterforge_reduction",
        source_task_id=public_task.task_id,
        model_id=adapter.model_id,
        is_mock=adapter.is_mock,
        timestamp_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        repeatable_failure_confirmed=True,
        repeat_outcomes=init_outcomes,
        confirmation_outcomes=conf_outcomes,
        original_complexity=orig_complexity,
        reduced_complexity=best_complexity,
        reduced_task_id=best_world.world_id,
        reduction_steps=tuple(steps),
        termination_reason=termination,
        requests_consumed=requests_used,
    )
    return best_world, rec
