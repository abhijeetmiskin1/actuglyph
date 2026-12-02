"""Standard-compliant glTF 2.0 & GLB exporter with independent structural validation (Directive 10 Sections 38-39).

Fixes millimeter-to-meter unit scaling (1 mm = 0.001 m per glTF 2.0 spec), adds outward CCW
face normals, declares PBR metallic-roughness materials, supports GLB binary containers (SP-ADV02),
and provides an independent structural validator that decodes and verifies the exported buffers.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import struct
from typing import Any, Dict, List, Tuple

from actuglyph import __version__
from actuglyph.twin.contracts import TwinComponent, TwinScene

MM_TO_M = 0.001

_PBR_MATERIALS: Dict[str, Tuple[float, float, float, float, float, float]] = {
    # name: (r, g, b, a, metallic, roughness)
    "anodized_blue": (0.145, 0.388, 0.922, 1.0, 0.35, 0.42),
    "champagne_gold": (0.843, 0.710, 0.427, 1.0, 0.75, 0.32),
    "brushed_steel": (0.580, 0.639, 0.722, 1.0, 0.72, 0.38),
    "graphite_slate": (0.278, 0.333, 0.412, 1.0, 0.40, 0.55),
    "dark_titanium": (0.200, 0.255, 0.333, 1.0, 0.55, 0.45),
    "neutral_matte": (0.580, 0.639, 0.722, 1.0, 0.15, 0.75),
    "neutral_silver": (0.627, 0.682, 0.753, 1.0, 0.65, 0.35),
}


def _box_mesh_with_normals(wx: float, hy: float, dz: float) -> Tuple[List[float], List[float], List[int]]:
    """Return 24-vertex box (positions in meters, outward unit normals, CCW triangle indices)."""
    hx, hh, hd = wx / 2.0, hy / 2.0, dz / 2.0
    faces = [
        # (normal, 4 CCW corners when viewed from outside along +normal)
        ((0.0, 0.0, 1.0), [(-hx, -hh, hd), (hx, -hh, hd), (hx, hh, hd), (-hx, hh, hd)]),
        ((0.0, 0.0, -1.0), [(hx, -hh, -hd), (-hx, -hh, -hd), (-hx, hh, -hd), (hx, hh, -hd)]),
        ((0.0, 1.0, 0.0), [(-hx, hh, hd), (hx, hh, hd), (hx, hh, -hd), (-hx, hh, -hd)]),
        ((0.0, -1.0, 0.0), [(-hx, -hh, -hd), (hx, -hh, -hd), (hx, -hh, hd), (-hx, -hh, hd)]),
        ((1.0, 0.0, 0.0), [(hx, -hh, hd), (hx, -hh, -hd), (hx, hh, -hd), (hx, hh, hd)]),
        ((-1.0, 0.0, 0.0), [(-hx, -hh, -hd), (-hx, -hh, hd), (-hx, hh, hd), (-hx, hh, -hd)]),
    ]
    positions: List[float] = []
    normals: List[float] = []
    indices: List[int] = []
    for f_idx, (n, corners) in enumerate(faces):
        base = f_idx * 4
        for cx, cy, cz in corners:
            positions.extend([cx, cy, cz])
            normals.extend([n[0], n[1], n[2]])
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    return positions, normals, indices


def _component_box_dims_m(c: TwinComponent) -> Tuple[float, float, float]:
    hy_mm = max(2.0, c.height_interval_mm[1] - c.height_interval_mm[0])
    gp = c.geometry_parameters
    if c.geometry_type == "rect":
        wx_mm, dz_mm = float(gp.get("width_mm", 20.0)), float(gp.get("height_mm", 20.0))
    elif c.geometry_type == "circle":
        d = 2.0 * float(gp.get("radius_mm", 10.0))
        wx_mm, dz_mm = d, d
    elif c.geometry_type == "capsule":
        wx_mm = float(gp.get("length_mm", 40.0)) + 2.0 * float(gp.get("radius_mm", 5.0))
        dz_mm = 2.0 * float(gp.get("radius_mm", 5.0))
    else:
        wx_mm, dz_mm = 30.0, 30.0
    return (wx_mm * MM_TO_M, hy_mm * MM_TO_M, dz_mm * MM_TO_M)


def _build_gltf_and_buffer(scene: TwinScene) -> Tuple[Dict[str, Any], bytes, Dict[str, Any]]:
    if scene.viewer_role != "evaluator":
        raise PermissionError("3D glTF/GLB export is restricted to authorized evaluator scenes (not public/blind tasks)")

    bin_chunks = bytearray()
    buffer_views: List[Dict[str, Any]] = []
    accessors: List[Dict[str, Any]] = []
    meshes: List[Dict[str, Any]] = []
    nodes: List[Dict[str, Any]] = []

    mat_names = sorted(_PBR_MATERIALS.keys())
    mat_index = {name: i for i, name in enumerate(mat_names)}
    materials = [
        {
            "name": name,
            "pbrMetallicRoughness": {
                "baseColorFactor": list(_PBR_MATERIALS[name][:4]),
                "metallicFactor": _PBR_MATERIALS[name][4],
                "roughnessFactor": _PBR_MATERIALS[name][5],
            },
        }
        for name in mat_names
    ]

    for idx, comp in enumerate(scene.components):
        wx, hy, dz = _component_box_dims_m(comp)
        verts, norms, inds = _box_mesh_with_normals(wx, hy, dz)

        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        v_offset = len(bin_chunks)
        v_bytes = struct.pack(f"<{len(verts)}f", *verts)
        bin_chunks.extend(v_bytes)

        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        n_offset = len(bin_chunks)
        n_bytes = struct.pack(f"<{len(norms)}f", *norms)
        bin_chunks.extend(n_bytes)

        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        i_offset = len(bin_chunks)
        i_bytes = struct.pack(f"<{len(inds)}H", *inds)
        bin_chunks.extend(i_bytes)

        bv_v = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": v_offset, "byteLength": len(v_bytes), "target": 34962})
        bv_n = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": n_offset, "byteLength": len(n_bytes), "target": 34962})
        bv_i = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": i_offset, "byteLength": len(i_bytes), "target": 34963})

        acc_v = len(accessors)
        accessors.append({
            "bufferView": bv_v,
            "componentType": 5126,
            "count": 24,
            "type": "VEC3",
            "min": [round(-wx / 2.0, 6), round(-hy / 2.0, 6), round(-dz / 2.0, 6)],
            "max": [round(wx / 2.0, 6), round(hy / 2.0, 6), round(dz / 2.0, 6)],
        })
        acc_n = len(accessors)
        accessors.append({
            "bufferView": bv_n,
            "componentType": 5126,
            "count": 24,
            "type": "VEC3",
            "min": [-1.0, -1.0, -1.0],
            "max": [1.0, 1.0, 1.0],
        })
        acc_i = len(accessors)
        accessors.append({
            "bufferView": bv_i,
            "componentType": 5123,
            "count": len(inds),
            "type": "SCALAR",
            "min": [0],
            "max": [23],
        })

        m_idx = mat_index.get(comp.material_hint, mat_index["neutral_silver"])
        meshes.append({
            "name": comp.component_id,
            "primitives": [{
                "attributes": {"POSITION": acc_v, "NORMAL": acc_n},
                "indices": acc_i,
                "material": m_idx,
            }],
        })
        rad = math.radians(comp.orientation_deg)
        qy = math.sin(rad / 2.0)
        qw = math.cos(rad / 2.0)
        tx, ty, tz = (
            round(comp.position_mm[0] * MM_TO_M, 6),
            round(comp.position_mm[1] * MM_TO_M, 6),
            round(comp.position_mm[2] * MM_TO_M, 6),
        )
        nodes.append({
            "name": comp.component_id,
            "mesh": idx,
            "translation": [tx, ty, tz],
            "rotation": [0.0, round(qy, 6), 0.0, round(qw, 6)],
            "extras": {
                "component_id": comp.component_id,
                "role": comp.role,
                "certification_class": comp.certification_class.value,
                "source_unit": "mm",
                "export_unit": "m",
            },
        })

    while len(bin_chunks) % 4 != 0:
        bin_chunks.append(0)
    raw_bin = bytes(bin_chunks)
    artifact_sha = hashlib.sha256(raw_bin).hexdigest()

    gltf_base = {
        "asset": {"version": "2.0", "generator": f"ActuGlyph Spatial Intelligence Workstation {__version__}"},
        "scene": 0,
        "scenes": [{"name": scene.scene_id, "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
    }
    sidecar = {
        "scene_id": scene.scene_id,
        "canonical_world_hash": scene.world_hash,
        "geometry_hash": scene.geometry_hash,
        "scene_revision": scene.scene_revision,
        "source_unit": scene.coordinate_system.unit,
        "export_unit": "m",
        "scale_factor_mm_to_m": MM_TO_M,
        "coordinate_convention": scene.coordinate_system.backend_to_viewer_rule,
        "right_handed_y_up": True,
        "export_classification": "EVALUATOR_3D_MESH_EXPORT_NOT_A_MATHEMATICAL_PROOF",
        "illustrative_extrusion_note": "2D/layered certified components are extruded to height_interval_mm for visualization; mesh file is not a physical certificate.",
        "actuglyph_version": __version__,
        "verification_status": scene.verification_status,
        "binary_buffer_sha256": artifact_sha,
    }
    return gltf_base, raw_bin, sidecar


def export_twin_to_gltf(scene: TwinScene) -> Dict[str, Any]:
    """Export an authorized evaluator TwinScene to a self-contained glTF 2.0 JSON document + sidecar manifest."""
    gltf, raw_bin, sidecar = _build_gltf_and_buffer(scene)
    b64 = base64.b64encode(raw_bin).decode("ascii")
    gltf["buffers"] = [{"byteLength": len(raw_bin), "uri": f"data:application/octet-stream;base64,{b64}"}]
    validation = validate_gltf_export(gltf)
    sidecar["structural_validation"] = validation
    return {"gltf": gltf, "sidecar_manifest": sidecar}


def export_twin_to_glb(scene: TwinScene) -> Tuple[bytes, Dict[str, Any]]:
    """Export an authorized evaluator TwinScene to a binary GLB 2.0 container (SP-ADV02) + sidecar manifest."""
    gltf, raw_bin, sidecar = _build_gltf_and_buffer(scene)
    gltf["buffers"] = [{"byteLength": len(raw_bin)}]
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_length = 12 + 8 + len(json_bytes) + 8 + len(raw_bin)
    header = struct.pack("<III", 0x46546C67, 2, total_length)
    json_chunk = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    bin_chunk = struct.pack("<II", len(raw_bin), 0x004E4942) + raw_bin
    glb = header + json_chunk + bin_chunk
    sidecar["glb_sha256"] = hashlib.sha256(glb).hexdigest()
    sidecar["glb_byte_length"] = len(glb)
    sidecar["structural_validation"] = validate_glb_bytes(glb)
    return glb, sidecar


def validate_gltf_export(gltf: Dict[str, Any], raw_bin_override: bytes | None = None) -> Dict[str, Any]:
    """Independent structural validator for exported glTF 2.0 assets (checks buffers, bounds, alignment, refs)."""
    errors: List[str] = []
    if gltf.get("asset", {}).get("version") != "2.0":
        errors.append("asset.version must be '2.0'")
    buffers = gltf.get("buffers", [])
    if not buffers:
        return {"valid": False, "errors": ["No buffers found"]}

    if raw_bin_override is not None:
        raw_bin = raw_bin_override
    else:
        uri = buffers[0].get("uri", "")
        prefix = "data:application/octet-stream;base64,"
        if not uri.startswith(prefix):
            return {"valid": False, "errors": ["Buffer 0 missing base64 data URI"]}
        raw_bin = base64.b64decode(uri[len(prefix):])

    if len(raw_bin) != buffers[0].get("byteLength"):
        errors.append("Buffer byteLength mismatch")

    bvs = gltf.get("bufferViews", [])
    accs = gltf.get("accessors", [])
    mats = gltf.get("materials", [])
    meshes = gltf.get("meshes", [])
    nodes = gltf.get("nodes", [])

    for i, bv in enumerate(bvs):
        if bv["byteOffset"] % 4 != 0:
            errors.append(f"bufferView[{i}] not 4-byte aligned")
        if bv["byteOffset"] + bv["byteLength"] > len(raw_bin):
            errors.append(f"bufferView[{i}] exceeds buffer length")

    reopened_bounds_m = {"min": [math.inf, math.inf, math.inf], "max": [-math.inf, -math.inf, -math.inf]}
    for m_idx, mesh in enumerate(meshes):
        for prim in mesh.get("primitives", []):
            pos_idx = prim["attributes"].get("POSITION")
            idx_idx = prim.get("indices")
            mat_idx = prim.get("material")
            if mat_idx is not None and not (0 <= mat_idx < len(mats)):
                errors.append(f"mesh[{m_idx}] invalid material ref {mat_idx}")
            acc_p = accs[pos_idx]
            bv_p = bvs[acc_p["bufferView"]]
            floats = struct.unpack_from(f"<{acc_p['count'] * 3}f", raw_bin, bv_p["byteOffset"])
            if any(not math.isfinite(v) for v in floats):
                errors.append(f"mesh[{m_idx}] non-finite vertex position")
            xs, ys, zs = floats[0::3], floats[1::3], floats[2::3]
            eps = 1e-4
            if abs(min(xs) - acc_p["min"][0]) > eps or abs(max(xs) - acc_p["max"][0]) > eps:
                errors.append(f"mesh[{m_idx}] X accessor bounds mismatch")
            if abs(min(ys) - acc_p["min"][1]) > eps or abs(max(ys) - acc_p["max"][1]) > eps:
                errors.append(f"mesh[{m_idx}] Y accessor bounds mismatch")
            if abs(min(zs) - acc_p["min"][2]) > eps or abs(max(zs) - acc_p["max"][2]) > eps:
                errors.append(f"mesh[{m_idx}] Z accessor bounds mismatch")
            acc_i = accs[idx_idx]
            bv_i = bvs[acc_i["bufferView"]]
            inds = struct.unpack_from(f"<{acc_i['count']}H", raw_bin, bv_i["byteOffset"])
            if any(ind >= acc_p["count"] for ind in inds):
                errors.append(f"mesh[{m_idx}] index out of bounds")

    for node in nodes:
        t = node.get("translation", [0.0, 0.0, 0.0])
        if any(not math.isfinite(v) for v in t):
            errors.append(f"node '{node.get('name')}' non-finite translation")
        if "mesh" in node:
            pos_acc = accs[meshes[node["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
            for k in range(3):
                reopened_bounds_m["min"][k] = min(reopened_bounds_m["min"][k], t[k] + pos_acc["min"][k])
                reopened_bounds_m["max"][k] = max(reopened_bounds_m["max"][k], t[k] + pos_acc["max"][k])

    if not nodes:
        reopened_bounds_m = {"min": [0.0, 0.0, 0.0], "max": [0.0, 0.0, 0.0]}
    else:
        reopened_bounds_m = {
            "min": [round(v, 6) for v in reopened_bounds_m["min"]],
            "max": [round(v, 6) for v in reopened_bounds_m["max"]],
        }

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "node_count": len(nodes),
        "mesh_count": len(meshes),
        "material_count": len(mats),
        "buffer_byte_length": len(raw_bin),
        "reopened_scene_bounds_m": reopened_bounds_m,
    }


def validate_glb_bytes(glb: bytes) -> Dict[str, Any]:
    """Parse and validate a GLB 2.0 binary container independently."""
    if len(glb) < 20:
        return {"valid": False, "errors": ["GLB too short"]}
    magic, version, total_len = struct.unpack_from("<III", glb, 0)
    if magic != 0x46546C67 or version != 2 or total_len != len(glb):
        return {"valid": False, "errors": [f"Invalid GLB header (magic={hex(magic)}, v={version}, len={total_len}/{len(glb)})"]}
    j_len, j_type = struct.unpack_from("<II", glb, 12)
    if j_type != 0x4E4F534A:
        return {"valid": False, "errors": ["First GLB chunk is not JSON"]}
    gltf = json.loads(glb[20 : 20 + j_len].decode("utf-8"))
    b_off = 20 + j_len
    b_len, b_type = struct.unpack_from("<II", glb, b_off)
    if b_type != 0x004E4942:
        return {"valid": False, "errors": ["Second GLB chunk is not BIN"]}
    raw_bin = glb[b_off + 8 : b_off + 8 + b_len]
    res = validate_gltf_export(gltf, raw_bin_override=raw_bin)
    res["container"] = "GLB_2_0"
    return res
