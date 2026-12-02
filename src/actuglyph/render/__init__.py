"""Deterministic rendering package for ActuGlyph."""

from actuglyph.render.projection import component_bbox_px, component_polygon_px, world_to_px
from actuglyph.render.renderer import (
    render_id_mask,
    render_masked_critical_png,
    render_proof_overlay_png,
    render_public_png,
    render_public_svg,
)

__all__ = [
    "component_bbox_px",
    "component_polygon_px",
    "render_id_mask",
    "render_masked_critical_png",
    "render_proof_overlay_png",
    "render_public_png",
    "render_public_svg",
    "world_to_px",
]
