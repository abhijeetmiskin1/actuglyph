"""Honest structural diversity auditor separating core physics from auxiliary/appearance variation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Set, Tuple

from actuglyph.domain import PrivateTaskRecord, sha256_canonical

AUXILIARY_ID_PREFIXES = ("struct_", "rail_", "cover_", "boss_", "tab_", "aux_")


def _is_auxiliary_component(comp_id: str, role: str) -> bool:
    return role in ("auxiliary", "distractor", "cosmetic", "rail", "cover") or comp_id.startswith(AUXILIARY_ID_PREFIXES)


def _core_physical_structure_signature(rec: PrivateTaskRecord) -> Tuple[str, bool]:
    """Compute signature of core functional geometry (excluding non-interfering auxiliary components)."""
    if rec.world is None:
        return (rec.structural_signature, False)
    has_aux = False
    core_roles = []
    for c in rec.world.components:
        if _is_auxiliary_component(c.id, c.role):
            has_aux = True
            continue
        core_roles.append((c.role, c.shape.kind.value, c.movable))
    core_payload = {
        "template": rec.world.template,
        "mechanism": rec.world.mechanism.value,
        "core_components": sorted(core_roles),
        "attachments": sorted((a.parent_id, a.child_id, a.fastener_id or "") for a in rec.world.attachments),
        "action_types": sorted((a.type.value, a.component_id or a.fastener_id or "") for a in rec.world.allowed_actions),
    }
    return (sha256_canonical(core_payload)[:16], has_aux)


def audit_structural_diversity(dataset_dir: Path) -> Dict[str, Any]:
    """Audit a dataset directory and report structural, dependency, action, parameter, and appearance diversity separately."""
    dataset_dir = Path(dataset_dir)
    priv_path = dataset_dir / "private" / "tasks.jsonl"
    if not priv_path.exists():
        raise FileNotFoundError(f"Missing private/tasks.jsonl in {dataset_dir}")

    records = [
        PrivateTaskRecord(**json.loads(line))
        for line in priv_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    core_structures: Set[str] = set()
    full_signatures: Set[str] = set()
    dep_graphs: Set[str] = set()
    action_spaces: Set[str] = set()
    geometry_hashes: Set[str] = set()
    geom_to_images: Dict[str, Set[str]] = {}
    templates: Dict[str, int] = {}
    mechanisms: Dict[str, int] = {}
    tasks_with_aux = 0
    composed_tasks = 0

    for rec in records:
        full_signatures.add(rec.structural_signature)
        geometry_hashes.add(rec.geometry_sha256)
        geom_to_images.setdefault(rec.geometry_sha256, set()).add(rec.image_sha256)

        core_sig, has_aux = _core_physical_structure_signature(rec)
        core_structures.add(core_sig)
        if has_aux:
            tasks_with_aux += 1

        if rec.world is not None:
            templates[rec.world.template] = templates.get(rec.world.template, 0) + 1
            mechanisms[rec.world.mechanism.value] = mechanisms.get(rec.world.mechanism.value, 0) + 1
            dep_sig = sha256_canonical(
                sorted((a.parent_id, a.child_id, a.fastener_id or "") for a in rec.world.attachments)
            )[:16]
            dep_graphs.add(dep_sig)
            act_sig = sha256_canonical(
                sorted((a.type.value, a.component_id or a.fastener_id or "", a.sweep_angle_deg is not None) for a in rec.world.allowed_actions)
            )[:16]
            action_spaces.add(act_sig)
            if "composed" in rec.world.template or "composed_mechanisms" in rec.world.metadata:
                composed_tasks += 1

    appearance_variant_pairs = sum(max(0, len(imgs) - 1) for imgs in geom_to_images.values())

    return {
        "dataset_dir": str(dataset_dir),
        "total_tasks": len(records),
        "unique_core_physical_structures": len(core_structures),
        "unique_full_structural_signatures": len(full_signatures),
        "signature_inflation_from_auxiliary_components": len(full_signatures) - len(core_structures),
        "unique_dependency_graphs": len(dep_graphs),
        "unique_action_space_structures": len(action_spaces),
        "unique_parameter_geometries": len(geometry_hashes),
        "appearance_only_variations": appearance_variant_pairs,
        "tasks_with_auxiliary_or_distractor_parts": tasks_with_aux,
        "composed_multi_mechanism_tasks": composed_tasks,
        "template_counts": dict(sorted(templates.items())),
        "mechanism_counts": dict(sorted(mechanisms.items())),
    }
