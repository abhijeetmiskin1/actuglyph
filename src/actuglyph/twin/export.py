"""Standard-compliant glTF 2.0 exporter with sidecar provenance manifest (Directive 09 Section 23).

Uses only Python standard library (`struct`, `base64`, `json`) so 3D exports work 100% offline
and produce valid glTF 2.0 JSON with embedded binary vertex/index buffers.
"""

from __future__ import annotations

import base64
import math
import struct
from typing import Any, Dict, List, Tuple

from actuglyph import __version__
from actuglyph.twin.contracts import TwinComponent, TwinScene


def _box_mesh(wx: float, hy: float, dz: float) -> Tuple[List[float], List[int]]:
    hx, hh, hd = wx / 2.0, hy / 2.0, dz / 2.0
    verts = [
        -hx, -hh, -hd,  hx, -hh, -hd,  hx,  hh, -hd, -hx,  hh, -hd,
        -hx, -hh,  hd,  hx, -hh,  hd,  hx,  hh,  hd, -hx,  hh,  hd,
    ]
    indices = [
        0, 2, 1, 0, 3, 2,  4, 5, 6, 4, 6, 7,
        0, 1, 5, 0, 5, 4,  2, 3, 7, 2, 7, 6,
        0, 4, 7, 0, 7, 3,  1, 2, 6, 1, 6, 5,
    ]
    return verts, indices


def _component_box_dims(c: TwinComponent) -> Tuple[float, float, float]:
    hy = max(2.0, c.height_interval_mm[1] - c.height_interval_mm[0])
    gp = c.geometry_parameters
    if c.geometry_type == "rect":
        return (float(gp.get("width_mm", 20.0)), hy, float(gp.get("height_mm", 20.0)))
    if c.geometry_type == "circle":
        d = 2.0 * float(gp.get("radius_mm", 10.0))
        return (d, hy, d)
    if c.geometry_type == "capsule":
        return (float(gp.get("length_mm", 40.0)) + 2.0 * float(gp.get("radius_mm", 5.0)), hy, 2.0 * float(gp.get("radius_mm", 5.0)))
    return (30.0, hy, 30.0)


def export_twin_to_gltf(scene: TwinScene) -> Dict[str, Any]:
    """Export an authorized evaluator TwinScene to a valid self-contained glTF 2.0 JSON document + sidecar manifest."""
    if scene.viewer_role != "evaluator":
        raise PermissionError("3D glTF export is restricted to authorized evaluator scenes (not public/blind tasks)")

    bin_chunks = bytearray()
    buffer_views: List[Dict[str, Any]] = []
    accessors: List[Dict[str, Any]] = []
    meshes: List[Dict[str, Any]] = []
    nodes: List[Dict[str, Any]] = []

    for idx, comp in enumerate(scene.components):
        wx, hy, dz = _component_box_dims(comp)
        verts, inds = _box_mesh(wx, hy, dz)

        # Align to 4 bytes
        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        v_offset = len(bin_chunks)
        v_bytes = struct.pack(f"<{len(verts)}f", *verts)
        bin_chunks.extend(v_bytes)

        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        i_offset = len(bin_chunks)
        i_bytes = struct.pack(f"<{len(inds)}H", *inds)
        bin_chunks.extend(i_bytes)

        bv_v = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": v_offset, "byteLength": len(v_bytes), "target": 34962})
        bv_i = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": i_offset, "byteLength": len(i_bytes), "target": 34963})

        acc_v = len(accessors)
        accessors.append(
            {
                "bufferView": bv_v,
                "componentType": 5126,
                "count": 8,
                "type": "VEC3",
                "min": [-wx / 2.0, -hy / 2.0, -dz / 2.0],
                "max": [wx / 2.0, hy / 2.0, dz / 2.0],
            }
        )
        acc_i = len(accessors)
        accessors.append({"bufferView": bv_i, "componentType": 5123, "count": len(inds), "type": "SCALAR"})

        meshes.append({"name": comp.component_id, "primitives": [{"attributes": {"POSITION": acc_v}, "indices": acc_i}]})
        rad = math.radians(comp.orientation_deg)
        qy = math.sin(rad / 2.0)
        qw = math.cos(rad / 2.0)
        nodes.append(
            {
                "name": comp.component_id,
                "mesh": idx,
                "translation": list(comp.position_mm),
                "rotation": [0.0, round(qy, 6), 0.0, round(qw, 6)],
                "extras": {"role": comp.role, "certification_class": comp.certification_class.value},
            }
        )

    b64 = base64.b64encode(bytes(bin_chunks)).decode("ascii")
    gltf = {
        "asset": {"version": "2.0", "generator": f"ActuGlyph TwinLab {__version__}"},
        "scene": 0,
        "scenes": [{"name": scene.scene_id, "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_chunks), "uri": f"data:application/octet-stream;base64,{b64}"}],
    }
    sidecar = {
        "scene_id": scene.scene_id,
        "canonical_world_hash": scene.world_hash,
        "geometry_hash": scene.geometry_hash,
        "scene_revision": scene.scene_revision,
        "units": scene.coordinate_system.unit,
        "coordinate_convention": scene.coordinate_system.backend_to_viewer_rule,
        "export_classification": "EVALUATOR_3D_MESH_EXPORT_NOT_A_MATHEMATICAL_PROOF",
        "actuglyph_version": __version__,
        "verification_status": scene.verification_status,
    }
    return {"gltf": gltf, "sidecar_manifest": sidecar}
