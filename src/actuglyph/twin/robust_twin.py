"""Robust Twin — Uncertainty-Aware Conservative Spatial Planning & Verification (Directive 11 Part D).

Supported domain:
- Axis-aligned cuboids with fixed orientation
- Bounded INDEPENDENT interval uncertainties on moving-body dimensions and obstacle positions/dimensions
- Declared workspace bounds and L-infinity clearance policy
- Exact rational (`fractions.Fraction`) conservative union enclosures
- Concrete admissible counterexample realization search when nominal path collides with the enclosure
- Independent robust certificate verification that re-derives the conservative enclosure from scratch
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple

from actuglyph.twin.certified_3d import (
    Cuboid3D,
    POLICY_PENETRATION_FORBIDDEN,
    validate_cuboid,
    verify_3d_cuboid_translation_cspace,
)
from actuglyph.twin.pathforge import (
    MovingBodyExtents,
    body_in_workspace_bounds,
    plan_certified_3d_path,
)

ROBUST_PATH_VERIFIED = "ROBUST_PATH_VERIFIED"
NOMINAL_PATH_VERIFIED = "NOMINAL_PATH_VERIFIED"
COUNTEREXAMPLE_REALIZATION_FOUND = "COUNTEREXAMPLE_REALIZATION_FOUND"
ROBUST_CERTIFICATION_INCONCLUSIVE = "ROBUST_CERTIFICATION_INCONCLUSIVE"
ROBUST_UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ObstacleUncertainty:
    """Bounded independent symmetric half-widths (±mm) for obstacle position and dimensions."""

    obstacle_id: str
    pos_tol_x_mm: float = 0.0
    pos_tol_y_mm: float = 0.0
    pos_tol_z_mm: float = 0.0
    dim_tol_x_mm: float = 0.0
    dim_tol_y_mm: float = 0.0
    dim_tol_z_mm: float = 0.0


@dataclass(frozen=True)
class UncertaintyContract:
    """Immutable contract declaring bounded independent tolerances."""

    moving_dim_tol_x_mm: float = 0.0
    moving_dim_tol_y_mm: float = 0.0
    moving_dim_tol_z_mm: float = 0.0
    obstacle_tolerances: Tuple[ObstacleUncertainty, ...] = ()
    independence_model: str = "independent_bounded_intervals"

    def validate(self) -> None:
        if self.independence_model != "independent_bounded_intervals":
            raise ValueError(f"Unsupported uncertainty correlation model '{self.independence_model}' (only independent_bounded_intervals supported)")
        for name in ("moving_dim_tol_x_mm", "moving_dim_tol_y_mm", "moving_dim_tol_z_mm"):
            v = float(getattr(self, name))
            if not math.isfinite(v) or v < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        for ot in self.obstacle_tolerances:
            for name in ("pos_tol_x_mm", "pos_tol_y_mm", "pos_tol_z_mm", "dim_tol_x_mm", "dim_tol_y_mm", "dim_tol_z_mm"):
                v = float(getattr(ot, name))
                if not math.isfinite(v) or v < 0:
                    raise ValueError(f"Obstacle '{ot.obstacle_id}' {name} must be finite and non-negative")

    def contract_hash(self) -> str:
        payload = {
            "independence_model": self.independence_model,
            "moving_dim_tol_mm": [self.moving_dim_tol_x_mm, self.moving_dim_tol_y_mm, self.moving_dim_tol_z_mm],
            "obstacles": [
                [o.obstacle_id, o.pos_tol_x_mm, o.pos_tol_y_mm, o.pos_tol_z_mm, o.dim_tol_x_mm, o.dim_tol_y_mm, o.dim_tol_z_mm]
                for o in sorted(self.obstacle_tolerances, key=lambda x: x.obstacle_id)
            ],
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _f(v: float) -> Fraction:
    return Fraction(str(round(float(v), 6)))


def compute_conservative_enclosure(
    moving_extents: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    contract: UncertaintyContract,
) -> Tuple[MovingBodyExtents, List[Cuboid3D]]:
    """Derive exact conservative union enclosures for moving body and obstacles in exact Fraction arithmetic.

    For an obstacle with center in [cx - px, cx + px] and width in [wx - dx, wx + dx]:
    Union occupied X-interval is [cx - px - (wx + dx)/2, cx + px + (wx + dx)/2],
    which has center cx and conservative width wx + dx + 2*px.
    """
    contract.validate()
    tol_map = {ot.obstacle_id: ot for ot in contract.obstacle_tolerances}

    # Conservative moving-body extents relative to declared reference point
    mx = float(_f(contract.moving_dim_tol_x_mm) / 2)
    my = float(_f(contract.moving_dim_tol_y_mm) / 2)
    mz = float(_f(contract.moving_dim_tol_z_mm) / 2)
    robust_ext = MovingBodyExtents(
        x_min=moving_extents.x_min - mx,
        x_max=moving_extents.x_max + mx,
        y_min=moving_extents.y_min - my,
        y_max=moving_extents.y_max + my,
        z_min=moving_extents.z_min - mz,
        z_max=moving_extents.z_max + mz,
    )

    robust_obs: List[Cuboid3D] = []
    for obs in obstacles:
        validate_cuboid(obs)
        ot = tol_map.get(obs.id)
        if ot is None:
            robust_obs.append(obs)
        else:
            wx_c = float(_f(obs.wx) + _f(ot.dim_tol_x_mm) + 2 * _f(ot.pos_tol_x_mm))
            wy_c = float(_f(obs.wy) + _f(ot.dim_tol_y_mm) + 2 * _f(ot.pos_tol_y_mm))
            wz_c = float(_f(obs.wz) + _f(ot.dim_tol_z_mm) + 2 * _f(ot.pos_tol_z_mm))
            robust_obs.append(Cuboid3D(obs.id, obs.cx, obs.cy, obs.cz, wx_c, wy_c, wz_c))

    return robust_ext, robust_obs


def _find_admissible_counterexample(
    moving_id: str,
    moving_extents: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    contract: UncertaintyContract,
    u: Tuple[float, float, float],
    v: Tuple[float, float, float],
    colliding_obs_id: str,
    clearance_mm: float,
    contact_policy: str,
) -> Optional[Dict[str, Any]]:
    """Construct and verify a concrete admissible realization (corner of the uncertainty box) that actually collides."""
    tol_map = {ot.obstacle_id: ot for ot in contract.obstacle_tolerances}
    obs_map = {o.id: o for o in obstacles}
    obs = obs_map.get(colliding_obs_id)
    if obs is None:
        return None
    ot = tol_map.get(colliding_obs_id, ObstacleUncertainty(colliding_obs_id))

    # Max admissible moving-body size
    max_ext = MovingBodyExtents(
        x_min=moving_extents.x_min - contract.moving_dim_tol_x_mm / 2.0,
        x_max=moving_extents.x_max + contract.moving_dim_tol_x_mm / 2.0,
        y_min=moving_extents.y_min - contract.moving_dim_tol_y_mm / 2.0,
        y_max=moving_extents.y_max + contract.moving_dim_tol_y_mm / 2.0,
        z_min=moving_extents.z_min - contract.moving_dim_tol_z_mm / 2.0,
        z_max=moving_extents.z_max + contract.moving_dim_tol_z_mm / 2.0,
    )

    # Shift obstacle toward segment midpoint within its admissible ±pos_tol box and expand by +dim_tol
    mid = ((u[0] + v[0]) / 2.0, (u[1] + v[1]) / 2.0, (u[2] + v[2]) / 2.0)
    sx = ot.pos_tol_x_mm if mid[0] > obs.cx else (-ot.pos_tol_x_mm if mid[0] < obs.cx else 0.0)
    sy = ot.pos_tol_y_mm if mid[1] > obs.cy else (-ot.pos_tol_y_mm if mid[1] < obs.cy else 0.0)
    sz = ot.pos_tol_z_mm if mid[2] > obs.cz else (-ot.pos_tol_z_mm if mid[2] < obs.cz else 0.0)

    realized_obs = Cuboid3D(
        id=obs.id,
        cx=round(obs.cx + sx, 6),
        cy=round(obs.cy + sy, 6),
        cz=round(obs.cz + sz, 6),
        wx=round(obs.wx + ot.dim_tol_x_mm, 6),
        wy=round(obs.wy + ot.dim_tol_y_mm, 6),
        wz=round(obs.wz + ot.dim_tol_z_mm, 6),
    )
    body_u = max_ext.to_cuboid(moving_id, u)
    chk = verify_3d_cuboid_translation_cspace(
        body_u, [realized_obs], v[0] - u[0], v[1] - u[1], v[2] - u[2],
        clearance_mm=clearance_mm, contact_policy=contact_policy,
    )
    if chk["decision"] == "BLOCKED":
        return {
            "obstacle_id": obs.id,
            "realized_obstacle": {
                "cx": realized_obs.cx, "cy": realized_obs.cy, "cz": realized_obs.cz,
                "wx": realized_obs.wx, "wy": realized_obs.wy, "wz": realized_obs.wz,
            },
            "realized_moving_dim_delta_mm": [contract.moving_dim_tol_x_mm, contract.moving_dim_tol_y_mm, contract.moving_dim_tol_z_mm],
            "collision_evidence": chk,
        }
    return None


def analyze_path_robustness(
    moving_id: str,
    moving_extents: MovingBodyExtents,
    path_positions: List[List[float]],
    obstacles: List[Cuboid3D],
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    contract: UncertaintyContract,
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
) -> Dict[str, Any]:
    """Analyze a candidate path under independent bounded interval uncertainty."""
    try:
        contract.validate()
    except ValueError as exc:
        return {
            "classification": ROBUST_UNKNOWN,
            "reason": str(exc),
            "supported_assumptions": "Only independent_bounded_intervals supported.",
        }

    robust_ext, robust_obs = compute_conservative_enclosure(moving_extents, obstacles, contract)
    pts = [tuple(p) for p in path_positions]
    if len(pts) < 2:
        return {"classification": ROBUST_UNKNOWN, "reason": "Path must contain at least 2 waypoints"}

    # Check nominal feasibility first
    nominal_ok = True
    for idx in range(len(pts) - 1):
        u, v = pts[idx], pts[idx + 1]
        if not body_in_workspace_bounds(u, moving_extents, workspace_bounds) or not body_in_workspace_bounds(v, moving_extents, workspace_bounds):
            nominal_ok = False
            break
        chk = verify_3d_cuboid_translation_cspace(
            moving_extents.to_cuboid(moving_id, u), obstacles,
            v[0] - u[0], v[1] - u[1], v[2] - u[2],
            clearance_mm=clearance_mm, contact_policy=contact_policy,
        )
        if chk["decision"] != "FEASIBLE":
            nominal_ok = False
            break

    # Check conservative robust enclosure
    robust_ok = True
    enclosure_failure: Optional[Dict[str, Any]] = None
    counterexample: Optional[Dict[str, Any]] = None

    for idx in range(len(pts) - 1):
        u, v = pts[idx], pts[idx + 1]
        if not body_in_workspace_bounds(u, robust_ext, workspace_bounds) or not body_in_workspace_bounds(v, robust_ext, workspace_bounds):
            robust_ok = False
            enclosure_failure = {"segment_index": idx, "reason": "Conservative moving body exits workspace bounds"}
            break
        chk = verify_3d_cuboid_translation_cspace(
            robust_ext.to_cuboid(moving_id, u), robust_obs,
            v[0] - u[0], v[1] - u[1], v[2] - u[2],
            clearance_mm=clearance_mm, contact_policy=contact_policy,
        )
        if chk["decision"] != "FEASIBLE":
            robust_ok = False
            enclosure_failure = {"segment_index": idx, "obstacle_id": chk.get("obstacle_id"), "enclosure_check": chk}
            if chk.get("obstacle_id"):
                counterexample = _find_admissible_counterexample(
                    moving_id, moving_extents, obstacles, contract, u, v, chk["obstacle_id"], clearance_mm, contact_policy
                )
            break

    if robust_ok:
        classification = ROBUST_PATH_VERIFIED
    elif counterexample is not None:
        classification = COUNTEREXAMPLE_REALIZATION_FOUND
    elif nominal_ok:
        classification = ROBUST_CERTIFICATION_INCONCLUSIVE
    else:
        classification = COUNTEREXAMPLE_REALIZATION_FOUND

    return {
        "classification": classification,
        "nominal_feasible": nominal_ok,
        "robust_enclosure_clear": robust_ok,
        "uncertainty_contract_hash": contract.contract_hash(),
        "conservative_envelopes": [
            {"id": o.id, "cx": o.cx, "cy": o.cy, "cz": o.cz, "wx": o.wx, "wy": o.wy, "wz": o.wz}
            for o in robust_obs
        ],
        "enclosure_failure": enclosure_failure,
        "counterexample_realization": counterexample,
        "assumptions": {
            "independence_model": contract.independence_model,
            "clearance_metric": "L_infinity_axis_aligned",
            "clearance_mm": clearance_mm,
            "contact_policy": contact_policy,
        },
    }


def plan_robust_3d_path(
    moving_id: str,
    moving_extents: MovingBodyExtents,
    start: Tuple[float, float, float],
    goal: Tuple[float, float, float],
    obstacles: List[Cuboid3D],
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    contract: UncertaintyContract,
    step_mm: float = 20.0,
    clearance_mm: float = 2.0,
    contact_policy: str = POLICY_PENETRATION_FORBIDDEN,
    max_expansions: int = 3000,
) -> Dict[str, Any]:
    """Discover a path verified clear against the exact conservative uncertainty enclosure."""
    contract.validate()
    robust_ext, robust_obs = compute_conservative_enclosure(moving_extents, obstacles, contract)
    nominal_hash = hashlib.sha256(
        json.dumps([[o.id, o.cx, o.cy, o.cz, o.wx, o.wy, o.wz] for o in sorted(obstacles, key=lambda x: x.id)], sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]

    cert = plan_certified_3d_path(
        moving_id=moving_id,
        moving_extents=robust_ext,
        start=start,
        goal=goal,
        obstacles=robust_obs,
        workspace_bounds=workspace_bounds,
        step_mm=step_mm,
        clearance_mm=clearance_mm,
        contact_policy=contact_policy,
        algorithm="astar",
        max_expansions=max_expansions,
        time_budget_s=2.0,
        simplify=False,
    )

    classification = ROBUST_PATH_VERIFIED if cert["path_positions"] else ROBUST_CERTIFICATION_INCONCLUSIVE
    robust_cert = {
        "nominal_world_hash": nominal_hash,
        "uncertainty_contract_hash": contract.contract_hash(),
        "moving_body_extents": [moving_extents.x_min, moving_extents.x_max, moving_extents.y_min, moving_extents.y_max, moving_extents.z_min, moving_extents.z_max],
        "conservative_moving_extents": [robust_ext.x_min, robust_ext.x_max, robust_ext.y_min, robust_ext.y_max, robust_ext.z_min, robust_ext.z_max],
        "conservative_envelopes": [
            {"id": o.id, "cx": o.cx, "cy": o.cy, "cz": o.cz, "wx": o.wx, "wy": o.wy, "wz": o.wz}
            for o in robust_obs
        ],
        "contact_policy": contact_policy,
        "clearance_mm": clearance_mm,
        "workspace_bounds": [list(b) for b in workspace_bounds],
        "path_positions": cert["path_positions"],
        "segment_certificates": cert["segment_certificates"],
        "total_declared_cost_mm": cert["total_declared_cost_mm"],
        "expanded_nodes": cert["expanded_nodes"],
        "supported_assumptions": "Fixed-orientation axis-aligned cuboids; independent bounded interval uncertainties; conservative union enclosure.",
        "verification_classification": classification,
        "planning_status": cert["optimality_classification"],
    }
    return robust_cert


def verify_robust_path_certificate(
    robust_cert: Dict[str, Any],
    moving_id: str,
    moving_extents: MovingBodyExtents,
    obstacles: List[Cuboid3D],
    workspace_bounds: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]],
    contract: UncertaintyContract,
) -> Dict[str, Any]:
    """Independent auditor: re-derives conservative enclosure from scratch and checks every segment."""
    errors: List[str] = []
    try:
        contract.validate()
    except ValueError as exc:
        return {"verified": False, "errors": [str(exc)]}

    if robust_cert.get("uncertainty_contract_hash") != contract.contract_hash():
        errors.append("Uncertainty contract hash mismatch")

    robust_ext, robust_obs = compute_conservative_enclosure(moving_extents, obstacles, contract)
    pts = [tuple(p) for p in robust_cert.get("path_positions", [])]
    if not pts:
        return {"verified": False, "errors": errors + ["No path_positions in robust certificate"]}

    clearance = float(robust_cert.get("clearance_mm", 2.0))
    policy = str(robust_cert.get("contact_policy", POLICY_PENETRATION_FORBIDDEN))

    for idx in range(len(pts) - 1):
        u, v = pts[idx], pts[idx + 1]
        if not body_in_workspace_bounds(u, robust_ext, workspace_bounds) or not body_in_workspace_bounds(v, robust_ext, workspace_bounds):
            errors.append(f"Segment {idx} violates robust whole-body workspace containment")
        chk = verify_3d_cuboid_translation_cspace(
            robust_ext.to_cuboid(moving_id, u), robust_obs,
            v[0] - u[0], v[1] - u[1], v[2] - u[2],
            clearance_mm=clearance, contact_policy=policy,
        )
        if chk["decision"] != "FEASIBLE":
            errors.append(f"Segment {idx} fails independent robust enclosure verification ({chk['decision']})")

    return {
        "verified": len(errors) == 0,
        "errors": errors,
        "checked_segments": max(0, len(pts) - 1),
    }
