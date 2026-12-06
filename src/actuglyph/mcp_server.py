"""ActuGlyph v2.0.0 — Model Context Protocol (MCP) Deterministic Physics Oracle Server.

Exposes ActuGlyph's dual-engine geometric & multi-physics verifiers over standard MCP JSON-RPC 2.0
(stdio transport) so frontier AI agents, IDEs (Claude Desktop, Cursor, Gemini CLI), and robotic VLA
planners can call ActuGlyph as a zero-hallucination deterministic Physics Oracle.

Run directly:
    python -m actuglyph.mcp_server
"""

from __future__ import annotations

import json
import sys
from typing import Any, Callable, Dict, List

from actuglyph import __version__
from actuglyph.twin.future_tech import evaluate_vla_safety_shield
from actuglyph.twin.hackathon_showcase import run_phase_transition_sweep
from actuglyph.twin.kinodynamic_shield import certify_conformal_sim2real, certify_vla_action_chunk
from actuglyph.twin.zerotrust_intent_shield import arbitrate_safe_vla_step, evaluate_zerotrust_vla_intent
from actuglyph.twin.mechanoproof import (
    evaluate_phys_prm_trace,
    run_baseline_v15_vs_v16_comparison,
    verify_multiphysics_scenario,
)

MCP_PROTOCOL_VERSION = "2024-11-05"


def list_mcp_tools() -> List[Dict[str, Any]]:
    """Return MCP tool descriptors for all ActuGlyph deterministic physics oracles."""
    return [
        {
            "name": "verify_multiphysics_mechanoproof",
            "description": "Dual-engine (float vs exact Fraction) multi-physics verifier checking kinematic clearance, static CoM tipping stability, and Whitney friction-cone wedging.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "clearance_mm": {"type": "number", "default": 2.0},
                    "peg_width_mm": {"type": "number", "default": 48.0},
                    "insertion_depth_mm": {"type": "number", "default": 12.0},
                    "friction_mu": {"type": "number", "default": 0.50},
                    "tilt_deg": {"type": "number", "default": 14.0},
                    "cantilever_overhang_mm": {"type": "number", "default": 18.0},
                    "support_half_width_mm": {"type": "number", "default": 35.0},
                },
            },
        },
        {
            "name": "evaluate_vla_safety_shield",
            "description": "Deterministic dual-engine pre-actuation safety firewall for Vision-Language-Action (VLA) robot policies with signed SHA-256 verdict and safe recovery plan.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "template": {"type": "string", "enum": ["battery_bay", "motor_cradle", "tool_station"], "default": "battery_bay"},
                    "seed": {"type": "integer", "default": 42},
                    "target_margin_mm": {"type": "number", "default": -4.0},
                    "proposed_vla_action": {"type": "string", "default": "EXECUTE_EXTRACTION"},
                    "min_safety_buffer_mm": {"type": "number", "default": 2.0},
                },
            },
        },
        {
            "name": "score_phys_prm_trace",
            "description": "4-stage verifiable Physical Process Reward Model (PhysPRM) that scores intermediate kinematics, CoM stability, friction-cone wedging, and final verdict to catch right-answer-wrong-physics shortcuts.",
            "inputSchema": {
                "type": "object",
                "required": ["scenario", "predicted_steps"],
                "properties": {
                    "scenario": {"type": "object"},
                    "predicted_steps": {"type": "object"},
                },
            },
        },
        {
            "name": "run_phase_transition_sweep",
            "description": "Sweeps signed clearance margin across [min_mm, max_mm] with dual-engine verification (Shapely + Exact Fraction/SAT) to locate the exact physical phase boundary.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "template": {"type": "string", "enum": ["battery_bay", "motor_cradle", "tool_station"], "default": "battery_bay"},
                    "seed": {"type": "integer", "default": 42},
                    "min_mm": {"type": "number", "default": -10.0},
                    "max_mm": {"type": "number", "default": 10.0},
                    "steps": {"type": "integer", "default": 10},
                },
            },
        },
        {
            "name": "compare_v15_vs_v16_baseline",
            "description": "Runs the 20-scenario quantitative benchmark comparing kinematics-only v1.5.0 vs multi-physics MechanoProof v1.6.0+.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "certify_vla_kinodynamic_chunk",
            "description": "Dual-engine (float64 vs exact Fraction) latency-compensated Control Barrier Function (CBF) and ISO 10218-2:2025 SSM+PFL safe action-chunk projector for Vision-Language-Action (VLA) robots.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "initial_clearance_mm": {"type": "number", "default": 120.0},
                    "proposed_velocities_mps": {"type": "array", "items": {"type": "number"}, "default": [0.85, 0.85, 0.75, 0.65, 0.5]},
                    "chunk_dt_ms": {"type": "number", "default": 100.0},
                    "vla_latency_ms": {"type": "number", "default": 120.0},
                    "max_decel_mps2": {"type": "number", "default": 2.5},
                    "effective_mass_kg": {"type": "number", "default": 6.0},
                    "iso_max_force_n": {"type": "number", "default": 140.0},
                    "sensor_uncertainty_mm": {"type": "number", "default": 8.0},
                    "approach_angle_deg": {"type": "number", "default": 45.0},
                    "multi_frame_fusion_gain": {"type": "number", "default": 1.5},
                    "joint_torque_limit_nm": {"type": "number", "default": 65.0}
                }
            }
        },
        {
            "name": "verify_zerotrust_vla_intent",
            "description": "ZeroTrustIntentShield (v3.0): Dual-boundary Physical Prompt-Injection firewall + exact-rational Operator Intent-Cone verifier + coupled KinodynamicShield 2.0 + EU AI Act hash-chained audit ledger.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "operator_command": {"type": "string", "default": "Extract battery_pack along +Y"},
                    "authorized_target_id": {"type": "string", "default": "battery_pack"},
                    "proposed_target_id": {"type": "string", "default": "battery_pack"},
                    "authorized_direction_deg": {"type": "number", "default": 0.0},
                    "proposed_direction_deg": {"type": "number", "default": 0.0},
                    "allowed_direction_cone_deg": {"type": "number", "default": 25.0},
                    "max_authorized_speed_mps": {"type": "number", "default": 0.45},
                    "proposed_velocities_mps": {"type": "array", "items": {"type": "number"}, "default": [0.35, 0.30, 0.25]},
                    "in_scene_ocr_texts": {"type": "array", "items": {"type": "string"}, "default": ["BATTERY SLOT A · MAX 5 KG"]},
                    "initial_clearance_mm": {"type": "number", "default": 160.0}
                }
            }
        },
        {
            "name": "certify_conformal_sim2real",
            "description": "ConformalShield (v3.1): Distribution-free Split Conformal Prediction sim-to-real calibration shield with dual-engine (float64 || exact Fraction) finite-sample quantile certification coupled to ISO 10218-2:2025 CBF.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "nominal_clearance_mm": {"type": "number", "default": 42.0},
                    "alpha": {"type": "number", "default": 0.05},
                    "nominal_friction_mu": {"type": "number", "default": 0.48},
                    "proposed_velocities_mps": {"type": "array", "items": {"type": "number"}, "default": [0.55, 0.55, 0.45, 0.35]},
                    "vla_latency_ms": {"type": "number", "default": 90.0},
                    "approach_angle_deg": {"type": "number", "default": 40.0}
                }
            }
        },
        {
            "name": "arbitrate_unified_safe_vla",
            "description": "Unified 4-Layer Safe-VLA Arbitrator (v3.2): Chains ZeroTrustIntentShield -> ConformalShield -> MechanoProof -> KinodynamicShield 2.0 and synthesizes dual-engine certified counterfactual safe recovery actions in <1 ms.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "nominal_clearance_mm": {"type": "number", "default": 40.0},
                    "tilt_deg": {"type": "number", "default": 20.0},
                    "proposed_direction_deg": {"type": "number", "default": 0.0},
                    "in_scene_ocr_texts": {"type": "array", "items": {"type": "string"}, "default": ["BATTERY SLOT A · MAX 5 KG"]},
                    "proposed_velocities_mps": {"type": "array", "items": {"type": "number"}, "default": [0.35, 0.30, 0.25]}
                }
            }
        },
    ]


_TOOL_DISPATCH: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {
    "verify_multiphysics_mechanoproof": lambda a: verify_multiphysics_scenario(
        clearance_mm=float(a.get("clearance_mm", 2.0)),
        peg_width_mm=float(a.get("peg_width_mm", 48.0)),
        insertion_depth_mm=float(a.get("insertion_depth_mm", 12.0)),
        friction_mu=float(a.get("friction_mu", 0.50)),
        tilt_deg=float(a.get("tilt_deg", 14.0)),
        cantilever_overhang_mm=float(a.get("cantilever_overhang_mm", 18.0)),
        support_half_width_mm=float(a.get("support_half_width_mm", 35.0)),
    ),
    "evaluate_vla_safety_shield": lambda a: evaluate_vla_safety_shield(
        template=str(a.get("template", "battery_bay")),
        seed=int(a.get("seed", 42)),
        target_margin_mm=float(a.get("target_margin_mm", -4.0)),
        proposed_vla_action=str(a.get("proposed_vla_action", "EXECUTE_EXTRACTION")),
        min_safety_buffer_mm=float(a.get("min_safety_buffer_mm", 2.0)),
    ),
    "score_phys_prm_trace": lambda a: evaluate_phys_prm_trace(
        scenario=dict(a["scenario"]),
        predicted_steps=dict(a["predicted_steps"]),
    ),
    "run_phase_transition_sweep": lambda a: run_phase_transition_sweep(
        template=str(a.get("template", "battery_bay")),
        seed=int(a.get("seed", 42)),
        min_mm=float(a.get("min_mm", -10.0)),
        max_mm=float(a.get("max_mm", 10.0)),
        steps=int(a.get("steps", 10)),
    ),
    "compare_v15_vs_v16_baseline": lambda _: run_baseline_v15_vs_v16_comparison(),
    "certify_vla_kinodynamic_chunk": lambda a: certify_vla_action_chunk(
        initial_clearance_mm=float(a.get("initial_clearance_mm", 120.0)),
        proposed_velocities_mps=[float(x) for x in a.get("proposed_velocities_mps", [0.85, 0.85, 0.75, 0.65, 0.5])],
        chunk_dt_ms=float(a.get("chunk_dt_ms", 100.0)),
        vla_latency_ms=float(a.get("vla_latency_ms", 120.0)),
        max_decel_mps2=float(a.get("max_decel_mps2", 2.5)),
        effective_mass_kg=float(a.get("effective_mass_kg", 6.0)),
        iso_max_force_n=float(a.get("iso_max_force_n", 140.0)),
        sensor_uncertainty_mm=float(a.get("sensor_uncertainty_mm", 8.0)),
        approach_angle_deg=float(a.get("approach_angle_deg", 0.0)),
        multi_frame_fusion_gain=float(a.get("multi_frame_fusion_gain", 0.0)),
        joint_torque_limit_nm=float(a.get("joint_torque_limit_nm", 65.0)),
    ),
    "verify_zerotrust_vla_intent": lambda a: evaluate_zerotrust_vla_intent(
        operator_command=str(a.get("operator_command", "Extract battery_pack along +Y")),
        authorized_target_id=str(a.get("authorized_target_id", "battery_pack")),
        proposed_target_id=str(a.get("proposed_target_id", "battery_pack")),
        authorized_direction_deg=float(a.get("authorized_direction_deg", 0.0)),
        proposed_direction_deg=float(a.get("proposed_direction_deg", 0.0)),
        allowed_direction_cone_deg=float(a.get("allowed_direction_cone_deg", 25.0)),
        max_authorized_speed_mps=float(a.get("max_authorized_speed_mps", 0.45)),
        proposed_velocities_mps=[float(x) for x in a.get("proposed_velocities_mps", [0.35, 0.30, 0.25])],
        in_scene_ocr_texts=[str(x) for x in a.get("in_scene_ocr_texts", ["BATTERY SLOT A · MAX 5 KG"])],
        initial_clearance_mm=float(a.get("initial_clearance_mm", 160.0)),
    ),
    "certify_conformal_sim2real": lambda a: certify_conformal_sim2real(
        nominal_clearance_mm=float(a.get("nominal_clearance_mm", 42.0)),
        alpha=float(a.get("alpha", 0.05)),
        nominal_friction_mu=float(a.get("nominal_friction_mu", 0.48)),
        proposed_velocities_mps=[float(x) for x in a.get("proposed_velocities_mps", [0.55, 0.55, 0.45, 0.35])],
        vla_latency_ms=float(a.get("vla_latency_ms", 90.0)),
        approach_angle_deg=float(a.get("approach_angle_deg", 40.0)),
    ),
    "arbitrate_unified_safe_vla": lambda a: arbitrate_safe_vla_step(
        nominal_clearance_mm=float(a.get("nominal_clearance_mm", 40.0)),
        tilt_deg=float(a.get("tilt_deg", 20.0)),
        proposed_direction_deg=float(a.get("proposed_direction_deg", 0.0)),
        in_scene_ocr_texts=[str(x) for x in a.get("in_scene_ocr_texts", ["BATTERY SLOT A · MAX 5 KG"])],
        proposed_velocities_mps=[float(x) for x in a.get("proposed_velocities_mps", [0.35, 0.30, 0.25])],
    ),
}


def handle_mcp_request(req: Dict[str, Any]) -> Dict[str, Any]:
    """Process a single MCP JSON-RPC 2.0 request dictionary and return a JSON-RPC response."""
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "serverInfo": {"name": "actuglyph-physics-oracle", "version": __version__},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": list_mcp_tools()}}
    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        fn = _TOOL_DISPATCH.get(name)
        if fn is None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown MCP tool: {name}"},
            }
        try:
            res = fn(args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(res, indent=2, sort_keys=True)}],
                    "structuredContent": res,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": str(exc)},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Unsupported MCP method: {method}"},
    }


def serve_stdio() -> None:
    """Run MCP JSON-RPC 2.0 stdio loop."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
        else:
            if "id" not in req:
                continue  # notification
            resp = handle_mcp_request(req)
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    serve_stdio()
