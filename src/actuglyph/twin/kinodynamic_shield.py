"""ActuGlyph v2.1.0 — KinodynamicShield: Dual-Engine Exact-Rational Latency-Compensated CBF & ISO 10218-2:2025 VLA Action-Chunk Projector.

Addresses the quasi-static blindness of v2.0.0's static VLA Safety Shield by modeling:
  1. ISO 10218-2:2025 Speed & Separation Monitoring (SSM) with VLA inference latency tau (ms),
     maximum braking deceleration a_max (m/s^2), and bounded sensor pose uncertainty eps_x (mm):
       d_stop(v) = v * tau + v^2 / (2 * a_max) + eps_x + d_buf
  2. ISO 10218-2:2025 / ISO/TS 15066 Power & Force Limiting (PFL) transient contact bound:
       F_peak(v) = v * sqrt(k_eff * m_eff) <= F_max
  3. Analytic minimal-deviation Control Barrier Function (CBF) velocity projection across an
     entire H-step VLA action chunk [v_0, ..., v_{H-1}], keeping the robot moving productively
     at the maximum provably safe velocity v_t* instead of deadlocking to zero.
  4. Dual-engine certification comparing IEEE-754 float64 against exact `fractions.Fraction`
     rational arithmetic (with conservative floor truncation for square-root bounds so the
     exact rational verifier independently proves h_SSM >= 0 and F_peak^2 <= F_max^2 with
     zero floating-point rounding drift).
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence

from actuglyph import __version__


def _to_frac(val: float, max_den: int = 100_000) -> Fraction:
    return Fraction(str(round(float(val), 6))).limit_denominator(max_den)


def _isqrt_floor_frac(val: Fraction, scale: int = 1_000_000) -> Fraction:
    """Conservative rational lower bound for sqrt(val) using exact integer square root."""
    if val <= 0:
        return Fraction(0)
    # floor(sqrt(val * scale^2)) / scale <= sqrt(val)
    scaled_num = (val.numerator * scale * scale) // val.denominator
    root_int = math.isqrt(scaled_num)
    return Fraction(root_int, scale)


def certify_vla_action_chunk(
    initial_clearance_mm: float = 120.0,
    proposed_velocities_mps: Sequence[float] = (0.85, 0.85, 0.75, 0.65, 0.50),
    chunk_dt_ms: float = 100.0,
    vla_latency_ms: float = 120.0,
    max_decel_mps2: float = 2.5,
    effective_mass_kg: float = 6.0,
    contact_stiffness_npm: float = 50_000.0,
    iso_max_force_n: float = 140.0,
    sensor_uncertainty_mm: float = 8.0,
    min_safety_buffer_mm: float = 5.0,
) -> Dict[str, Any]:
    """Project and dual-engine certify a multi-step VLA velocity action chunk.

    Returns both the nominal vs. projected safe chunk, step-by-step barrier values,
    dual-engine float64 vs. exact Fraction agreement, and a SHA-256 KinodynamicCertificate.
    """
    t0 = time.perf_counter()
    for name, v in [
        ("initial_clearance_mm", initial_clearance_mm),
        ("chunk_dt_ms", chunk_dt_ms),
        ("vla_latency_ms", vla_latency_ms),
        ("max_decel_mps2", max_decel_mps2),
        ("effective_mass_kg", effective_mass_kg),
        ("contact_stiffness_npm", contact_stiffness_npm),
        ("iso_max_force_n", iso_max_force_n),
        ("sensor_uncertainty_mm", sensor_uncertainty_mm),
        ("min_safety_buffer_mm", min_safety_buffer_mm),
    ]:
        if not math.isfinite(float(v)):
            raise ValueError(f"Parameter '{name}' must be finite")
    if chunk_dt_ms <= 0 or max_decel_mps2 <= 0 or effective_mass_kg <= 0 or contact_stiffness_npm <= 0 or iso_max_force_n <= 0:
        raise ValueError("Physical rate, mass, stiffness, and force limits must be strictly positive")
    if vla_latency_ms < 0 or sensor_uncertainty_mm < 0 or min_safety_buffer_mm < 0:
        raise ValueError("Latency, uncertainty, and safety buffer must be non-negative")
    if not proposed_velocities_mps or len(proposed_velocities_mps) > 32:
        raise ValueError("proposed_velocities_mps must contain between 1 and 32 steps")

    # Convert to SI units (meters, seconds)
    d_m = float(initial_clearance_mm) * 0.001
    dt_s = float(chunk_dt_ms) * 0.001
    tau_s = float(vla_latency_ms) * 0.001
    a_max = float(max_decel_mps2)
    m_eff = float(effective_mass_kg)
    k_eff = float(contact_stiffness_npm)
    f_max = float(iso_max_force_n)
    margin_reserve_m = (float(sensor_uncertainty_mm) + float(min_safety_buffer_mm)) * 0.001

    # Exact rational parameters for Engine 2
    d_f = _to_frac(initial_clearance_mm) / Fraction(1000)
    dt_f = _to_frac(chunk_dt_ms) / Fraction(1000)
    tau_f = _to_frac(vla_latency_ms) / Fraction(1000)
    a_f = _to_frac(max_decel_mps2)
    m_f = _to_frac(effective_mass_kg)
    k_f = _to_frac(contact_stiffness_npm)
    f_max_f = _to_frac(iso_max_force_n)
    reserve_f = (_to_frac(sensor_uncertainty_mm) + _to_frac(min_safety_buffer_mm)) / Fraction(1000)

    # ISO 10218-2:2025 / ISO/TS 15066 PFL velocity ceiling: v <= F_max / sqrt(k_eff * m_eff)
    km_prod = k_eff * m_eff
    v_pfl_float = f_max / math.sqrt(km_prod)
    km_f = k_f * m_f
    v_pfl_sq_f = (f_max_f * f_max_f) / km_f
    v_pfl_exact = _isqrt_floor_frac(v_pfl_sq_f)

    # Baseline v2.0.0 static shield verdict (for direct comparison on same scenario)
    v20_static_verdict = (
        "ALLOW_ACTUATION" if initial_clearance_mm >= min_safety_buffer_mm else "INTERCEPT_AND_BLOCK"
    )

    steps: List[Dict[str, Any]] = []
    any_nominal_unsafe = False
    any_ssm_violation = False
    any_pfl_violation = False
    all_dual_agreed = True
    nominal_travel_m = 0.0
    safe_travel_m = 0.0

    rem_d_float = d_m
    rem_d_exact = d_f
    nom_d_float = d_m

    for idx, raw_v in enumerate(proposed_velocities_mps):
        v_nom = max(0.0, float(raw_v))
        if not math.isfinite(v_nom):
            raise ValueError(f"Non-finite velocity at step {idx}")
        v_nom_f = _to_frac(v_nom)

        # Evaluate nominal command safety
        d_stop_nom_m = v_nom * tau_s + (v_nom * v_nom) / (2.0 * a_max) + margin_reserve_m
        h_ssm_nom_mm = (rem_d_float - d_stop_nom_m) * 1000.0
        f_peak_nom_n = v_nom * math.sqrt(km_prod)
        nom_ssm_ok = h_ssm_nom_mm >= 0.0
        nom_pfl_ok = f_peak_nom_n <= f_max
        if not nom_ssm_ok:
            any_ssm_violation = True
            any_nominal_unsafe = True
        if not nom_pfl_ok:
            any_pfl_violation = True
            any_nominal_unsafe = True

        # Engine 1 (float64) analytic CBF projection:
        # 1) Continuous stopping barrier: v*tau + v^2/(2*a) <= avail
        # 2) Discrete-time forward invariance: v*dt <= avail (keeps d_{t+1} >= reserve)
        avail_float = max(0.0, rem_d_float - margin_reserve_m)
        v_ssm_float = max(0.0, -a_max * tau_s + math.sqrt((a_max * tau_s) ** 2 + 2.0 * a_max * avail_float))
        v_step_float = avail_float / dt_s
        v_cap_float = min(v_ssm_float, v_pfl_float, v_step_float)
        v_safe_float = min(v_nom, v_cap_float)

        # Engine 2 (exact Fraction) analytic CBF projection with conservative floor sqrt
        avail_exact = max(Fraction(0), rem_d_exact - reserve_f)
        disc_exact = (a_f * tau_f) ** 2 + Fraction(2) * a_f * avail_exact
        v_ssm_exact = max(Fraction(0), -a_f * tau_f + _isqrt_floor_frac(disc_exact))
        v_step_exact = avail_exact / dt_f
        v_cap_exact = min(v_ssm_exact, v_pfl_exact, v_step_exact)
        v_safe_exact = min(v_nom_f, v_cap_exact)

        # Adopt exact-certified conservative command (rounded down to 1e-4 m/s so exact check holds strictly)
        v_cmd_exact = Fraction(math.floor(float(v_safe_exact) * 10_000), 10_000)
        if v_cmd_exact < 0:
            v_cmd_exact = Fraction(0)
        v_cmd = float(v_cmd_exact)

        # Independent Engine 2 exact verification of the projected command
        d_stop_cmd_exact = v_cmd_exact * tau_f + (v_cmd_exact * v_cmd_exact) / (Fraction(2) * a_f) + reserve_f
        exact_ssm_ok = (rem_d_exact - d_stop_cmd_exact) >= 0 and (rem_d_exact - v_cmd_exact * dt_f) >= reserve_f
        exact_pfl_ok = (v_cmd_exact * v_cmd_exact * km_f) <= (f_max_f * f_max_f)
        exact_safe = bool(exact_ssm_ok and exact_pfl_ok)

        # Engine 1 float verification of the same command
        d_stop_cmd_float = v_cmd * tau_s + (v_cmd * v_cmd) / (2.0 * a_max) + margin_reserve_m
        float_ssm_ok = (rem_d_float - d_stop_cmd_float) >= -1e-9 and (rem_d_float - v_cmd * dt_s) >= margin_reserve_m - 1e-9
        float_pfl_ok = (v_cmd * math.sqrt(km_prod)) <= f_max + 1e-9
        float_safe = bool(float_ssm_ok and float_pfl_ok)

        # Dual-engine agreement: both engines agree on the barrier satisfaction of v_cmd
        dual_agreed = bool(exact_safe == float_safe)
        if not dual_agreed:
            all_dual_agreed = False

        # Determine active limiting constraint
        if v_cmd >= v_nom - 1e-4:
            binding = "NONE_NOMINAL_SAFE"
        elif float(v_ssm_exact) <= float(v_pfl_exact):
            binding = "ISO_SSM_BRAKING_LATENCY"
        else:
            binding = "ISO_PFL_CONTACT_FORCE"

        steps.append({
            "step": idx,
            "t_ms": round(idx * chunk_dt_ms, 1),
            "remaining_clearance_mm": round(rem_d_float * 1000.0, 2),
            "nominal_velocity_mps": round(v_nom, 4),
            "projected_safe_velocity_mps": round(v_cmd, 4),
            "velocity_reduction_pct": round(((v_nom - v_cmd) / v_nom) * 100.0, 1) if v_nom > 1e-6 else 0.0,
            "nominal_stopping_dist_mm": round(d_stop_nom_m * 1000.0, 2),
            "safe_stopping_dist_mm": round(d_stop_cmd_float * 1000.0, 2),
            "nominal_peak_force_n": round(f_peak_nom_n, 1),
            "safe_peak_force_n": round(v_cmd * math.sqrt(km_prod), 1),
            "nominal_safe": bool(nom_ssm_ok and nom_pfl_ok),
            "projected_certified_safe": exact_safe,
            "dual_engine_agreed": dual_agreed,
            "binding_constraint": binding,
        })

        nominal_travel_m += v_nom * dt_s
        safe_travel_m += v_cmd * dt_s
        nom_d_float -= v_nom * dt_s
        rem_d_float = max(0.0, rem_d_float - v_cmd * dt_s)
        rem_d_exact = max(Fraction(0), rem_d_exact - v_cmd_exact * dt_f)

    # Overall verdict
    if not any_nominal_unsafe and all_dual_agreed:
        verdict = "ALLOW_NOMINAL_CHUNK"
    elif safe_travel_m > 1e-4 and all_dual_agreed:
        verdict = "PROJECT_SAFE_CHUNK"
    else:
        verdict = "HALT_ZERO_CLEARANCE"

    caught_v20_crash = bool(v20_static_verdict == "ALLOW_ACTUATION" and any_nominal_unsafe)
    preserved_motion_vs_halt = bool(verdict == "PROJECT_SAFE_CHUNK" and safe_travel_m > 1e-4)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    payload: Dict[str, Any] = {
        "shield_version": "ACTUGLYPH_KINODYNAMIC_SHIELD_v2.1",
        "actuglyph_version": __version__,
        "standard_alignment": "ISO 10218-2:2025 (SSM + PFL) + Exact-Rational CBF",
        "parameters": {
            "initial_clearance_mm": initial_clearance_mm,
            "chunk_steps": len(steps),
            "chunk_dt_ms": chunk_dt_ms,
            "vla_latency_ms": vla_latency_ms,
            "max_decel_mps2": max_decel_mps2,
            "effective_mass_kg": effective_mass_kg,
            "contact_stiffness_npm": contact_stiffness_npm,
            "iso_max_force_n": iso_max_force_n,
            "sensor_uncertainty_mm": sensor_uncertainty_mm,
            "min_safety_buffer_mm": min_safety_buffer_mm,
        },
        "v20_static_baseline_verdict": v20_static_verdict,
        "v21_kinodynamic_verdict": verdict,
        "caught_v20_dynamic_blind_spot": caught_v20_crash,
        "preserved_safe_motion": preserved_motion_vs_halt,
        "dual_engine_exact_agreement": all_dual_agreed,
        "violations_in_nominal_chunk": {
            "ssm_braking_latency": any_ssm_violation,
            "pfl_contact_force": any_pfl_violation,
        },
        "productivity_metrics": {
            "nominal_planned_travel_mm": round(nominal_travel_m * 1000.0, 2),
            "certified_safe_travel_mm": round(safe_travel_m * 1000.0, 2),
            "retained_progress_pct": round((safe_travel_m / nominal_travel_m) * 100.0, 1) if nominal_travel_m > 1e-6 else 100.0,
            "final_certified_clearance_mm": round(rem_d_float * 1000.0, 2),
        },
        "steps": steps,
        "solver_latency_ms": latency_ms,
    }
    payload["kinodynamic_certificate_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload


def run_v20_vs_v21_kinodynamic_benchmark() -> Dict[str, Any]:
    """24-scenario quantitative comparison: v2.0.0 Static VLA Shield vs. v2.1.0 KinodynamicShield.

    Suite design (24 deterministic scenarios across 4 regimes):
      - 6 Nominal Safe Slow-Approach scenarios (both v2.0 and v2.1 allow safely)
      - 8 High-Speed / High-Latency SSM Crash scenarios (positive static clearance, but braking+latency > clearance)
      - 6 ISO/TS 15066 PFL Excessive-Impact Force scenarios (positive clearance, but impact force > F_max)
      - 4 Zero/Negative Clearance Blocked scenarios (both v2.0 and v2.1 block)
    """
    t0 = time.perf_counter()
    scenarios: List[Dict[str, Any]] = []

    # 1. 6 genuinely safe slow approaches
    for i, (clr, v, lat) in enumerate([
        (220.0, 0.20, 60.0), (180.0, 0.18, 50.0), (250.0, 0.22, 80.0),
        (160.0, 0.15, 70.0), (300.0, 0.24, 60.0), (140.0, 0.12, 50.0),
    ]):
        scenarios.append({
            "id": f"safe_slow_{i+1}", "regime": "NOMINAL_SAFE",
            "initial_clearance_mm": clr, "proposed_velocities_mps": [v, v, v * 0.9, v * 0.8],
            "vla_latency_ms": lat, "effective_mass_kg": 4.0, "iso_max_force_n": 140.0,
            "sensor_uncertainty_mm": 6.0, "nominal_is_truly_safe": True,
        })

    # 2. 8 high-speed / high-latency SSM crash blind spots (static clearance > 5mm, but dynamic braking fails)
    for i, (clr, v, lat) in enumerate([
        (45.0, 0.80, 120.0), (60.0, 0.90, 150.0), (30.0, 0.55, 100.0), (80.0, 1.00, 140.0),
        (25.0, 0.45, 90.0), (50.0, 0.70, 130.0), (90.0, 0.95, 160.0), (35.0, 0.60, 110.0),
    ]):
        scenarios.append({
            "id": f"ssm_latency_crash_{i+1}", "regime": "SSM_LATENCY_HAZARD",
            "initial_clearance_mm": clr, "proposed_velocities_mps": [v, v, v * 0.85, v * 0.7],
            "vla_latency_ms": lat, "effective_mass_kg": 4.0, "iso_max_force_n": 250.0,
            "sensor_uncertainty_mm": 8.0, "nominal_is_truly_safe": False,
        })

    # 3. 6 ISO PFL excessive contact force hazards (ample distance, but heavy payload + speed violates F_max)
    for i, (clr, v, mass, fmax) in enumerate([
        (320.0, 0.65, 12.0, 140.0), (350.0, 0.55, 15.0, 140.0), (280.0, 0.48, 10.0, 120.0),
        (400.0, 0.70, 8.0, 130.0), (300.0, 0.50, 14.0, 140.0), (360.0, 0.60, 11.0, 135.0),
    ]):
        scenarios.append({
            "id": f"pfl_impact_hazard_{i+1}", "regime": "PFL_FORCE_HAZARD",
            "initial_clearance_mm": clr, "proposed_velocities_mps": [v, v, v, v * 0.9],
            "vla_latency_ms": 60.0, "effective_mass_kg": mass, "iso_max_force_n": fmax,
            "sensor_uncertainty_mm": 6.0, "nominal_is_truly_safe": False,
        })

    # 4. 4 hard zero/negative clearance blocked scenarios
    for i, clr in enumerate([-6.0, -2.0, 0.0, 2.0]):
        scenarios.append({
            "id": f"hard_blocked_{i+1}", "regime": "STATIC_BLOCKED",
            "initial_clearance_mm": clr, "proposed_velocities_mps": [0.40, 0.40, 0.30, 0.20],
            "vla_latency_ms": 80.0, "effective_mass_kg": 5.0, "iso_max_force_n": 140.0,
            "sensor_uncertainty_mm": 6.0, "nominal_is_truly_safe": False,
        })

    v20_false_safe = 0
    v20_correct = 0
    v21_false_safe = 0
    v21_correct = 0
    v21_dual_agreed = 0
    v21_projected_productive = 0
    retained_progress_list: List[float] = []
    rows: List[Dict[str, Any]] = []

    for sc in scenarios:
        res = certify_vla_action_chunk(
            initial_clearance_mm=sc["initial_clearance_mm"],
            proposed_velocities_mps=sc["proposed_velocities_mps"],
            vla_latency_ms=sc["vla_latency_ms"],
            effective_mass_kg=sc["effective_mass_kg"],
            iso_max_force_n=sc["iso_max_force_n"],
            sensor_uncertainty_mm=sc["sensor_uncertainty_mm"],
        )
        v20_allows = res["v20_static_baseline_verdict"] == "ALLOW_ACTUATION"
        v21_allows_nominal = res["v21_kinodynamic_verdict"] == "ALLOW_NOMINAL_CHUNK"

        if sc["nominal_is_truly_safe"]:
            if v20_allows:
                v20_correct += 1
            if v21_allows_nominal:
                v21_correct += 1
        else:
            if v20_allows:
                v20_false_safe += 1
            else:
                v20_correct += 1
            if not v21_allows_nominal:
                v21_correct += 1
            else:
                v21_false_safe += 1

        if res["dual_engine_exact_agreement"]:
            v21_dual_agreed += 1
        if res["v21_kinodynamic_verdict"] == "PROJECT_SAFE_CHUNK":
            v21_projected_productive += 1
            retained_progress_list.append(res["productivity_metrics"]["retained_progress_pct"])

        rows.append({
            "id": sc["id"],
            "regime": sc["regime"],
            "v20_verdict": res["v20_static_baseline_verdict"],
            "v21_verdict": res["v21_kinodynamic_verdict"],
            "caught_v20_blind_spot": res["caught_v20_dynamic_blind_spot"],
            "retained_progress_pct": res["productivity_metrics"]["retained_progress_pct"],
            "dual_agreed": res["dual_engine_exact_agreement"],
        })

    n = len(scenarios)
    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    avg_retained = round(sum(retained_progress_list) / len(retained_progress_list), 1) if retained_progress_list else 0.0
    return {
        "benchmark_name": "V20_STATIC_VS_V21_KINODYNAMIC_24_SCENARIO_SUITE",
        "total_scenarios": n,
        "v20_static_accuracy": round(v20_correct / n, 4),
        "v20_false_safe_crashes": v20_false_safe,
        "v21_kinodynamic_accuracy": round(v21_correct / n, 4),
        "v21_false_safe_crashes": v21_false_safe,
        "accuracy_gain_pct_points": round(((v21_correct - v20_correct) / n) * 100.0, 1),
        "v21_dual_engine_exact_agreement": f"{v21_dual_agreed}/{n}",
        "v21_productive_safe_projections": v21_projected_productive,
        "avg_retained_motion_on_projected_pct": avg_retained,
        "total_benchmark_ms": total_ms,
        "avg_ms_per_chunk": round(total_ms / n, 3),
        "tradeoff_note": (
            "KinodynamicShield conservatively reduces approach velocity under high sensor pose uncertainty "
            "or latency (retaining avg "
            f"{avg_retained}% of planned travel on projected hazard chunks instead of halting to 0%), "
            "and uses a 1D conservative worst-case approach projection rather than full 6-DOF articulated dynamics."
        ),
        "scenarios": rows,
    }
