"""VisionGuard (EvidenceLock): Visual answerability, perceptual margin, and leakage gate."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
from PIL import Image

from actuglyph.domain import QuestionContract, VisualValidationResult, World
from actuglyph.render.projection import component_bbox_px
from actuglyph.render.renderer import render_id_mask

_LEAKY_FILENAME_TOKENS = ("feasible", "blocked", "yes", "no", "true", "false", "answer", "solution", "proof")


def _hex_luminance(hex_color: str) -> float:
    s = hex_color.lstrip("#")
    if len(s) != 6:
        return 0.5
    rgb = [int(s[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_ratio(hex_a: str, hex_b: str) -> float:
    la, lb = _hex_luminance(hex_a), _hex_luminance(hex_b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def validate_visual_evidence(
    world: World,
    question: QuestionContract,
    public_image_path: Path,
    signed_margin_mm: Optional[float] = None,
    min_area_px: int = 80,
    min_perceptual_margin_px: float = 2.0,
) -> VisualValidationResult:
    reasons: List[str] = []
    cam = world.camera

    # Duplicate answer option check
    opt_texts = [o.text.strip().lower() for o in question.options]
    if len(opt_texts) != len(set(opt_texts)):
        reasons.append("Question contains duplicate answer option text")

    # Component-ID mask visibility & occlusion
    mask_img, id_to_idx = render_id_mask(world)
    mask_arr = np.array(mask_img)
    pixel_counts: Dict[str, int] = {cid: int(np.sum(mask_arr == idx)) for cid, idx in id_to_idx.items()}

    required_ids = question.required_evidence_ids or tuple(c.id for c in world.components if not c.is_distractor)
    min_seen_area = 10**9
    max_occlusion = 0.0
    cropping_ok = True
    contrast_ok = True
    labels_valid = True
    comp_map = world.component_map()

    for cid in required_ids:
        if cid not in comp_map:
            reasons.append(f"Required evidence component '{cid}' missing from world")
            continue
        comp = comp_map[cid]
        if not comp.label.strip():
            labels_valid = False
            reasons.append(f"Component '{cid}' has empty unreadable label")

        visible_px = pixel_counts.get(cid, 0)
        min_seen_area = min(min_seen_area, visible_px)
        if visible_px < min_area_px:
            reasons.append(f"Component '{cid}' visible area {visible_px}px < minimum {min_area_px}px")

        bx0, by0, bx1, by1 = component_bbox_px(comp, cam)
        if bx0 < 0 or by0 < 0 or bx1 > cam.width_px or by1 > cam.height_px:
            cropping_ok = False
            reasons.append(f"Component '{cid}' is cropped outside camera frame")

        expected_bbox_area = max(1.0, (bx1 - bx0) * (by1 - by0))
        occ_est = max(0.0, 1.0 - (visible_px / (expected_bbox_area * 0.78)))
        max_occlusion = max(max_occlusion, occ_est)
        if visible_px == 0:
            reasons.append(f"Component '{cid}' is completely occluded")

        cr = _contrast_ratio(comp.style.fill_hex, cam.background_hex)
        if cr < 1.35:
            contrast_ok = False
            reasons.append(f"Component '{cid}' contrast ratio {cr:.2f} too low against background")

    if min_seen_area == 10**9:
        min_seen_area = 0

    raster_unc_mm = 1.0 / cam.pixels_per_mm
    crit_sep_px: Optional[float] = None
    perceptual_ok = True
    if signed_margin_mm is not None:
        crit_sep_px = round(abs(signed_margin_mm) * cam.pixels_per_mm, 3)
        if crit_sep_px < min_perceptual_margin_px:
            perceptual_ok = False
            reasons.append(
                f"Perceptual margin {crit_sep_px:.2f}px < minimum {min_perceptual_margin_px:.2f}px "
                f"(signed_margin={signed_margin_mm:.3f}mm)"
            )

    leakage_free = True
    fname_lower = public_image_path.name.lower()
    for token in _LEAKY_FILENAME_TOKENS:
        if f"_{token}" in fname_lower or f"-{token}" in fname_lower or fname_lower.startswith(token):
            leakage_free = False
            reasons.append(f"Filename '{public_image_path.name}' contains forbidden semantic token '{token}'")

    if public_image_path.exists():
        with Image.open(public_image_path) as im:
            text_chunks = getattr(im, "text", {}) or {}
            if text_chunks:
                leakage_free = False
                reasons.append(f"Public PNG contains unstripped text metadata chunks: {list(text_chunks.keys())}")
    else:
        reasons.append(f"Public image file does not exist: {public_image_path}")

    return VisualValidationResult(
        passed=len(reasons) == 0,
        pixels_per_mm=cam.pixels_per_mm,
        critical_edge_separation_px=crit_sep_px,
        min_component_area_px=min_seen_area,
        occlusion_fraction=round(max_occlusion, 4),
        rasterization_uncertainty_mm=round(raster_unc_mm, 4),
        perceptual_margin_ok=perceptual_ok,
        labels_valid=labels_valid,
        contrast_ok=contrast_ok,
        cropping_ok=cropping_ok,
        leakage_free=leakage_free,
        rejection_reasons=tuple(reasons),
        component_pixel_counts=pixel_counts,
    )
