"""SkillForge: Mechanism-aware verified targeted curriculum generation."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from actuglyph.datasets import generate_dataset
from actuglyph.domain import CurriculumRecord, DatasetSplit, ReasoningMechanism

MECHANISM_TO_TEMPLATES = {
    ReasoningMechanism.TRANSLATIONAL_FEASIBILITY: ("battery_bay", "motor_cradle"),
    ReasoningMechanism.ROTATIONAL_CLEARANCE: ("tool_station",),
    ReasoningMechanism.DEPENDENCY_PLANNING: ("service_assembly",),
}


def generate_targeted_curriculum(
    source_task_id: str,
    target_mechanism: ReasoningMechanism,
    observed_weakness: str,
    out_dir: Path,
    seed: int = 9001,
    num_families: int = 4,
) -> CurriculumRecord:
    templates = MECHANISM_TO_TEMPLATES.get(target_mechanism, ("battery_bay",))
    manifest = generate_dataset(
        out_dir=out_dir,
        master_seed=seed,
        num_families=num_families,
        templates=templates,
        split=DatasetSplit.TARGETED_CURRICULUM,
        dataset_id=f"skillforge-{target_mechanism.value}-s{seed}",
    )
    levels: List[Dict[str, object]] = [
        {"level": 1, "focus": "Clear margin single-constraint baseline", "templates": list(templates)},
        {"level": 2, "focus": "Appearance-invariant counterfactual twins", "templates": list(templates)},
        {"level": 3, "focus": "Tighter boundary clearance margins (BoundaryAtlas)", "templates": list(templates)},
        {"level": 4, "focus": "Held-out seed structural confirmation", "templates": list(templates)},
    ]
    return CurriculumRecord(
        curriculum_id=f"sf-{source_task_id}-{seed}",
        source_task_id=source_task_id,
        target_mechanism=target_mechanism,
        observed_weakness=observed_weakness,
        generated_task_ids=manifest.task_ids,
        accepted_count=manifest.accepted_tasks,
        rejected_count=manifest.rejected_tasks,
        levels=tuple(levels),
        created_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
