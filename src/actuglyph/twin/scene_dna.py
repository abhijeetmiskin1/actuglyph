"""SceneDNA — Canonical Structural Scene Fingerprinting & Contamination Guard (Directive 16 Sec 9, Gate N02).

Computes appearance-invariant, camera-invariant structural fingerprints from canonical geometry,
component roles, attachments, and action constraints so that:
- Recolored / appearance-only copies produce the EXACT SAME SceneDNA
- Exact duplicates and near-duplicate geometries are detected deterministically
- Cross-partition structural contamination (FIXED vs DISCOVERY vs CONFIRMATION) is caught
  even when tasks come from disjoint numeric random seeds
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Set, Tuple

from actuglyph.domain import World
from actuglyph.twin.certified_3d import Cuboid3D
from actuglyph.twin.pathforge import MovingBodyExtents


def _q(v: float, quant_mm: float = 0.5) -> float:
    """Quantize geometric coordinate/dimension to `quant_mm` grid for near-duplicate detection."""
    return round(round(float(v) / quant_mm) * quant_mm, 4)


def compute_scene_dna(world: World, quant_mm: float = 0.5) -> Dict[str, Any]:
    """Compute canonical appearance-invariant structural SceneDNA for a 2D/layered World.

    Deliberately excludes:
    - Component colors / material hints / palette styling
    - Random world_id / seed strings
    - Camera view metadata
    """
    comp_sigs = []
    for c in sorted(world.components, key=lambda x: (str(x.role), x.id)):
        kind = getattr(c.shape.kind, "value", str(c.shape.kind))
        shape_sig: Dict[str, Any] = {"kind": kind}
        if hasattr(c.shape, "width_mm") and c.shape.width_mm is not None:
            shape_sig["w"] = _q(c.shape.width_mm, quant_mm)
        if hasattr(c.shape, "height_mm") and c.shape.height_mm is not None:
            shape_sig["h"] = _q(c.shape.height_mm, quant_mm)
        if hasattr(c.shape, "radius_mm") and c.shape.radius_mm is not None:
            shape_sig["r"] = _q(c.shape.radius_mm, quant_mm)
        if hasattr(c.shape, "length_mm") and c.shape.length_mm is not None:
            shape_sig["l"] = _q(c.shape.length_mm, quant_mm)
        comp_sigs.append({
            "role": str(c.role),
            "movable": bool(c.movable),
            "x": _q(c.pose.x, quant_mm),
            "y": _q(c.pose.y, quant_mm),
            "ang": _q(c.pose.angle_deg % 360.0, 1.0),
            "z": [_q(c.layer_z_min_mm, quant_mm), _q(c.layer_z_max_mm, quant_mm)],
            "shape": shape_sig,
        })

    act_sigs = [
        {
            "type": getattr(a.type, "value", str(a.type)),
            "dx": _q(a.dx_mm, quant_mm),
            "dy": _q(a.dy_mm, quant_mm),
            "sweep": _q(a.sweep_angle_deg, 1.0),
        }
        for a in sorted(world.allowed_actions, key=lambda x: x.id)
    ]

    att_sigs = sorted(
        (a.parent_id, a.child_id, bool(a.active))
        for a in world.attachments
    )

    mech_str = getattr(world.mechanism, "value", str(world.mechanism))
    canonical_payload = {
        "mechanism": mech_str,
        "components": comp_sigs,
        "actions": act_sigs,
        "attachments": att_sigs,
    }
    dna_hash = hashlib.sha256(json.dumps(canonical_payload, sort_keys=True).encode("utf-8")).hexdigest()[:20]

    # Coarse structural topology signature (ignores absolute translation offset, keeps counts & mechanism)
    topo_payload = {
        "mechanism": mech_str,
        "role_counts": {r: sum(1 for c in comp_sigs if c["role"] == r) for r in sorted({c["role"] for c in comp_sigs})},
        "action_types": sorted(a["type"] for a in act_sigs),
        "attachment_count": len(att_sigs),
    }
    topo_hash = hashlib.sha256(json.dumps(topo_payload, sort_keys=True).encode("utf-8")).hexdigest()[:12]

    return {
        "scene_dna": f"dna-{dna_hash}",
        "topology_signature": f"topo-{topo_hash}",
        "quant_mm": quant_mm,
        "component_count": len(comp_sigs),
        "appearance_invariant": True,
    }


def compute_3d_scene_dna(
    moving_extents: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    start: Tuple[float, float, float],
    goal: Tuple[float, float, float],
    quant_mm: float = 0.5,
) -> Dict[str, Any]:
    """Compute canonical structural SceneDNA for a 3D cuboid spatial planning scene."""
    obs_sigs = sorted(
        (
            _q(o.cx, quant_mm), _q(o.cy, quant_mm), _q(o.cz, quant_mm),
            _q(o.wx, quant_mm), _q(o.wy, quant_mm), _q(o.wz, quant_mm),
        )
        for o in obstacles
    )
    payload = {
        "ext": [_q(moving_extents.x_min, quant_mm), _q(moving_extents.x_max, quant_mm),
                _q(moving_extents.y_min, quant_mm), _q(moving_extents.y_max, quant_mm),
                _q(moving_extents.z_min, quant_mm), _q(moving_extents.z_max, quant_mm)],
        "start": [_q(s, quant_mm) for s in start],
        "goal": [_q(g, quant_mm) for g in goal],
        "obstacles": obs_sigs,
    }
    dna_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:20]
    return {
        "scene_dna": f"dna3d-{dna_hash}",
        "obstacle_count": len(obs_sigs),
        "quant_mm": quant_mm,
        "appearance_invariant": True,
    }


def check_cross_partition_contamination(
    partition_records: Dict[str, List[Dict[str, Any]]],
) -> Dict[str, Any]:
    """Detect exact SceneDNA or family_id contamination across evaluation partitions (N02).

    `partition_records` maps partition name (e.g. FIXED, DISCOVERY, CONFIRMATION) to lists
    of task dicts containing `scene_dna` and/or `family_id`.
    """
    dna_by_part: Dict[str, Set[str]] = {}
    fam_by_part: Dict[str, Set[str]] = {}
    duplicates_within: Dict[str, List[str]] = {}

    for part, items in partition_records.items():
        seen_dna: Set[str] = set()
        dups: List[str] = []
        fams: Set[str] = set()
        for item in items:
            dna = item.get("scene_dna")
            if dna:
                if dna in seen_dna:
                    dups.append(dna)
                seen_dna.add(dna)
            if item.get("family_id"):
                fams.add(str(item["family_id"]))
        dna_by_part[part] = seen_dna
        fam_by_part[part] = fams
        if dups:
            duplicates_within[part] = sorted(set(dups))

    parts = sorted(partition_records.keys())
    dna_overlaps: Dict[str, List[str]] = {}
    fam_overlaps: Dict[str, List[str]] = {}
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            p1, p2 = parts[i], parts[j]
            ov_d = sorted(dna_by_part[p1] & dna_by_part[p2])
            ov_f = sorted(fam_by_part[p1] & fam_by_part[p2])
            if ov_d:
                dna_overlaps[f"{p1}__vs__{p2}"] = ov_d
            if ov_f:
                fam_overlaps[f"{p1}__vs__{p2}"] = ov_f

    clean = not dna_overlaps and not fam_overlaps and not duplicates_within
    return {
        "clean": clean,
        "cross_partition_dna_overlaps": dna_overlaps,
        "cross_partition_family_overlaps": fam_overlaps,
        "within_partition_dna_duplicates": duplicates_within,
    }
