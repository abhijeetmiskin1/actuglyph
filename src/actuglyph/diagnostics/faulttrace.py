"""FaultTrace: Controlled behavioral diagnostic evidence interventions with matched controls."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from actuglyph.domain import DiagnosticRecord, PublicTaskRecord, World
from actuglyph.evaluation.adapters import ModelAdapter


def run_faulttrace_probes(
    world: World,
    public_task: PublicTaskRecord,
    image_path: Path,
    reference_answer: str,
    adapter: ModelAdapter,
    max_requests: int = 8,
) -> DiagnosticRecord:
    comp_list = ", ".join(f"{c.label} ({c.role})" for c in world.components)
    dim_list = ", ".join(f"{c.label} at ({c.pose.x:.1f}, {c.pose.y:.1f}) mm" for c in world.components[:4])
    constraint_txt = (
        f"Required clearance >= {world.constraints.clearance_mm:g} mm; "
        f"rotation_allowed={world.constraints.rotation_allowed}; "
        f"contact_policy={world.constraints.contact_policy.value}."
    )

    probes = [
        ("matched_control", "control", "Standard diagram inspection. Follow the exact rules stated in the question."),
        ("object_identification", "clarification", f"Verified components in scene: {comp_list}."),
        ("measurement_evidence", "added_evidence", f"Verified component center coordinates: {dim_list}."),
        ("constraint_clarification", "clarification", f"Explicit motion constraints: {constraint_txt}"),
    ]

    results: List[Dict[str, Any]] = []
    requests_used = 0
    control_correct = False

    for name, category, ctx in probes:
        if requests_used >= max_requests:
            break
        resp = adapter.evaluate(public_task, image_path=image_path, extra_context=ctx)
        requests_used += 1
        correct = (not resp.transport_error) and (not resp.parse_error) and (resp.parsed_answer == reference_answer)
        if name == "matched_control":
            control_correct = correct
        results.append(
            {
                "intervention": name,
                "evidence_class": category,
                "parsed_answer": resp.parsed_answer,
                "is_correct": correct,
                "transport_error": resp.transport_error,
            }
        )

    profile: List[str] = []
    for item in results:
        if item["intervention"] == "matched_control":
            continue
        if item["is_correct"] and not control_correct:
            if item["intervention"] == "object_identification":
                profile.append("Behavioral sensitivity to object identity clarification")
            elif item["intervention"] == "measurement_evidence":
                profile.append("Behavioral sensitivity to added explicit coordinate measurements")
            elif item["intervention"] == "constraint_clarification":
                profile.append("Behavioral sensitivity to motion/clearance constraint clarification")
    if not profile:
        profile.append("No measured behavioral change under tested interventions")

    return DiagnosticRecord(
        diagnostic_id=f"ft-{public_task.task_id}",
        kind="faulttrace_probe",
        source_task_id=public_task.task_id,
        model_id=adapter.model_id,
        is_mock=adapter.is_mock,
        timestamp_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        interventions=tuple(results),
        behavioral_profile=tuple(profile),
        termination_reason="completed_probes",
        requests_consumed=requests_used,
    )
