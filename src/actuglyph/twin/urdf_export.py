"""ActuGlyph v2.0.0 — Certified URDF Exporter for ROS 2, Gazebo, MuJoCo & NVIDIA Isaac Sim.

Converts any verified ActuGlyph TwinScene into a standards-compliant URDF XML file with exact
millimeter-to-meter unit conversion (1 mm = 0.001 m), visual/collision box primitives, inertial
properties, and prismatic/fixed joints so certified benchmark scenes load directly into robotics
simulators.
"""

from __future__ import annotations

import hashlib
import math
import xml.etree.ElementTree as ET
from typing import Any, Dict

from actuglyph import __version__


def _rgba_for_role(role: str) -> str:
    r = (role or "").lower()
    if r == "target":
        return "0.145 0.388 0.922 1.0"
    if r in ("blocker", "obstacle"):
        return "0.882 0.114 0.282 1.0"
    if r == "rail":
        return "0.490 0.525 0.580 1.0"
    return "0.220 0.255 0.318 1.0"


def export_twin_to_urdf(twin: Any) -> Dict[str, Any]:
    """Export a TwinScene dataclass or dict to a standards-compliant URDF XML string + provenance."""
    viewer_role = getattr(twin, "viewer_role", None) or (twin.get("viewer_role") if isinstance(twin, dict) else "evaluator")
    if viewer_role != "evaluator":
        raise PermissionError("URDF export is restricted to authorized evaluator scenes")

    scene_id = getattr(twin, "scene_id", None) or twin.get("scene_id", "actuglyph_scene")
    world_hash = getattr(twin, "world_hash", None) or twin.get("world_hash", "")
    geometry_hash = getattr(twin, "geometry_hash", None) or twin.get("geometry_hash", "")
    components = getattr(twin, "components", None) or twin.get("components", [])

    robot = ET.Element("robot", {"name": f"actuglyph_{scene_id.replace('-', '_')}"})
    ET.SubElement(robot, "link", {"name": "world_base"})

    link_count = 0
    for idx, comp in enumerate(components):
        cid = (getattr(comp, "component_id", None) or comp.get("component_id", f"part_{idx}")).replace("-", "_")
        role = getattr(comp, "role", None) or comp.get("role", "housing")
        movable = bool(getattr(comp, "movable", False) if not isinstance(comp, dict) else comp.get("movable", False))
        pos = getattr(comp, "position_mm", None) or comp.get("position_mm", [0.0, 0.0, 0.0])
        params = getattr(comp, "geometry_parameters", None) or comp.get("geometry_parameters", {})
        z_int = getattr(comp, "height_interval_mm", None) or comp.get("height_interval_mm", [0.0, 20.0])
        yaw_deg = float(getattr(comp, "orientation_deg", 0.0) if not isinstance(comp, dict) else comp.get("orientation_deg", 0.0))

        wx_m = max(0.004, float(params.get("width_mm", params.get("length_mm", 40.0))) * 0.001)
        wy_m = max(0.004, float(params.get("height_mm", params.get("thickness_mm", 20.0))) * 0.001)
        wz_m = max(0.004, abs(float(z_int[1]) - float(z_int[0])) * 0.001)
        cx_m = float(pos[0]) * 0.001
        cy_m = float(pos[1]) * 0.001
        cz_m = (float(z_int[0]) + float(z_int[1])) * 0.5 * 0.001
        yaw_rad = math.radians(yaw_deg)

        link = ET.SubElement(robot, "link", {"name": cid})
        mass_kg = round(max(0.05, wx_m * wy_m * wz_m * 2700.0), 4)
        inertial = ET.SubElement(link, "inertial")
        ET.SubElement(inertial, "mass", {"value": f"{mass_kg:.4f}"})
        ixx = round(mass_kg * (wy_m**2 + wz_m**2) / 12.0, 7)
        iyy = round(mass_kg * (wx_m**2 + wz_m**2) / 12.0, 7)
        izz = round(mass_kg * (wx_m**2 + wy_m**2) / 12.0, 7)
        ET.SubElement(inertial, "inertia", {"ixx": str(ixx), "ixy": "0", "ixz": "0", "iyy": str(iyy), "iyz": "0", "izz": str(izz)})

        for tag in ("visual", "collision"):
            node = ET.SubElement(link, tag)
            geom = ET.SubElement(node, "geometry")
            ET.SubElement(geom, "box", {"size": f"{wx_m:.5f} {wy_m:.5f} {wz_m:.5f}"})
            if tag == "visual":
                mat = ET.SubElement(node, "material", {"name": f"mat_{cid}"})
                ET.SubElement(mat, "color", {"rgba": _rgba_for_role(role)})

        jtype = "prismatic" if movable else "fixed"
        joint = ET.SubElement(robot, "joint", {"name": f"joint_{cid}", "type": jtype})
        ET.SubElement(joint, "parent", {"link": "world_base"})
        ET.SubElement(joint, "child", {"link": cid})
        ET.SubElement(joint, "origin", {"xyz": f"{cx_m:.5f} {cy_m:.5f} {cz_m:.5f}", "rpy": f"0 0 {yaw_rad:.5f}"})
        if movable:
            ET.SubElement(joint, "axis", {"xyz": "0 1 0"})
            ET.SubElement(joint, "limit", {"lower": "-0.25", "upper": "0.25", "effort": "50.0", "velocity": "0.5"})
        link_count += 1

    ET.indent(robot, space="  ")
    urdf_xml = '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(robot, encoding="unicode") + "\n"
    urdf_sha = hashlib.sha256(urdf_xml.encode("utf-8")).hexdigest()
    return {
        "export_format": "URDF_XML_ROS2_SIM_v1",
        "actuglyph_version": __version__,
        "scene_id": scene_id,
        "units": "meters",
        "link_count": link_count,
        "world_hash": world_hash,
        "geometry_hash": geometry_hash,
        "urdf_sha256": urdf_sha,
        "urdf_xml": urdf_xml,
    }
