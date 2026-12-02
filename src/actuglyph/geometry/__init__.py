"""CertiMotion primary geometry solver package."""

from actuglyph.geometry.rotation import solve_rotation
from actuglyph.geometry.shapes import (
    aabb_min_distance,
    bounding_radius_around_pivot,
    component_aabb,
    is_contact_allowed,
    shape_to_polygon,
    z_layers_overlap,
)
from actuglyph.geometry.solver import solve_action
from actuglyph.geometry.translation import solve_translation

__all__ = [
    "aabb_min_distance",
    "bounding_radius_around_pivot",
    "component_aabb",
    "is_contact_allowed",
    "shape_to_polygon",
    "solve_action",
    "solve_rotation",
    "solve_translation",
    "z_layers_overlap",
]
