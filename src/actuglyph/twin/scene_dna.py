"""SceneDNA 2.0 — Canonical Structural Scene Fingerprinting, Distance & Contamination Guard (Directive 16 & 17, Gate N02).

Computes appearance-invariant, camera-invariant, component-order-invariant, and ID-rename-invariant
structural fingerprints from canonical geometry, roles, attachments, and action constraints:
- Recolored / appearance-only copies produce the EXACT SAME SceneDNA
- Shuffled component order or renamed component/action IDs produce the EXACT SAME SceneDNA
- Exact canonical hash equivalence is kept strictly separate from geometric near-duplicate distance (`compute_scene_distance`)
- Cross-partition structural contamination (FIXED vs DISCOVERY vs CONFIRMATION) is caught even across disjoint seed ranges
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, List, Set, Tuple

from actuglyph.domain import World
from actuglyph.twin.certified_3d import Cuboid3D
from actuglyph.twin.pathforge import MovingBodyExtents


def _q(v: float, quant_mm: float = 0.5) -> float:
    """Quantize geometric coordinate/dimension to `quant_mm` grid."""
    return round(round(float(v) / quant_mm) * quant_mm, 4)


def _component_structural_sig(c: Any, quant_mm: float = 0.5) -> Dict[str, Any]:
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
    return {
        "role": str(c.role),
        "movable": bool(c.movable),
        "x": _q(c.pose.x, quant_mm),
        "y": _q(c.pose.y, quant_mm),
        "ang": _q(c.pose.angle_deg % 360.0, 1.0),
        "z": [_q(c.layer_z_min_mm, quant_mm), _q(c.layer_z_max_mm, quant_mm)],
        "shape": shape_sig,
    }


def compute_scene_dna(world: World, quant_mm: float = 0.5) -> Dict[str, Any]:
    """Compute canonical appearance-, order-, and ID-rename-invariant SceneDNA 2.0 for a World.

    Deliberately excludes component colors/material hints, arbitrary component/action ID strings,
    random world_id/seed strings, and camera view metadata. Preserves question-relevant mechanism,
    geometry, poses, actions, and attachment topology.
    """
    comp_map_hash: Dict[str, str] = {}
    comp_sigs: List[Dict[str, Any]] = []
    for c in world.components:
        sig = _component_structural_sig(c, quant_mm)
        comp_sigs.append(sig)
        comp_map_hash[c.id] = hashlib.sha256(json.dumps(sig, sort_keys=True).encode("utf-8")).hexdigest()[:12]

    # Sort canonically by structural signature JSON — strictly invariant to component ordering & ID renaming
    comp_sigs.sort(key=lambda s: json.dumps(s, sort_keys=True))

    act_sigs = [
        {
            "type": getattr(a.type, "value", str(a.type)),
            "target_sig": comp_map_hash.get(getattr(a, "component_id", ""), "none"),
            "dx": _q(a.dx_mm, quant_mm),
            "dy": _q(a.dy_mm, quant_mm),
            "sweep": _q(a.sweep_angle_deg, 1.0),
        }
        for a in world.allowed_actions
    ]
    act_sigs.sort(key=lambda s: json.dumps(s, sort_keys=True))

    att_sigs = sorted(
        (comp_map_hash.get(a.parent_id, "none"), comp_map_hash.get(a.child_id, "none"), bool(a.active))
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
        "order_invariant": True,
        "id_rename_invariant": True,
    }


def compute_scene_distance(world_a: World, world_b: World, near_dup_threshold_mm: float = 5.0) -> Dict[str, Any]:
    """Compute geometric near-duplicate distance separately from exact canonical SceneDNA hash (Directive 17 Sec 10)."""
    dna_a = compute_scene_dna(world_a)
    dna_b = compute_scene_dna(world_b)
    exact_match = dna_a["scene_dna"] == dna_b["scene_dna"]
    same_topo = dna_a["topology_signature"] == dna_b["topology_signature"]
    count_diff = abs(len(world_a.components) - len(world_b.components))

    if not same_topo or count_diff != 0:
        return {
            "exact_dna_match": exact_match,
            "same_topology": same_topo,
            "component_count_diff": count_diff,
            "max_pose_delta_mm": None,
            "mean_pose_delta_mm": None,
            "near_duplicate": False,
        }

    # Align components by (role, shape kind, canonical pose order) for deterministic geometric distance
    def _sort_key(c: Any) -> Tuple[str, str, float, float]:
        return (str(c.role), getattr(c.shape.kind, "value", str(c.shape.kind)), float(c.pose.x), float(c.pose.y))

    ca_sorted = sorted(world_a.components, key=_sort_key)
    cb_sorted = sorted(world_b.components, key=_sort_key)
    deltas = [
        math.hypot(float(a.pose.x) - float(b.pose.x), float(a.pose.y) - float(b.pose.y))
        for a, b in zip(ca_sorted, cb_sorted)
    ]
    max_d = round(max(deltas), 4) if deltas else 0.0
    mean_d = round(sum(deltas) / len(deltas), 4) if deltas else 0.0
    return {
        "exact_dna_match": exact_match,
        "same_topology": True,
        "component_count_diff": 0,
        "max_pose_delta_mm": max_d,
        "mean_pose_delta_mm": mean_d,
        "near_duplicate": bool(max_d <= near_dup_threshold_mm),
    }


def compute_3d_scene_dna(
    moving_extents: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    start: Tuple[float, float, float],
    goal: Tuple[float, float, float],
    quant_mm: float = 0.5,
) -> Dict[str, Any]:
    """Compute canonical structural SceneDNA for a 3D cuboid spatial planning scene (order & ID invariant)."""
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
        "order_invariant": True,
        "id_rename_invariant": True,
    }


def check_cross_partition_contamination(
    partition_records: Dict[str, List[Dict[str, Any]]],
) -> Dict[str, Any]:
    """Detect exact SceneDNA or family_id contamination across evaluation partitions (N02)."""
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
