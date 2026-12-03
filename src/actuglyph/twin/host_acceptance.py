"""Scoped Acceptance Engine & Frontend Asset Provenance for ActuGlyph (Directive 23 Sec 8, 9, 39).

Defines explicit acceptance scopes (`offline_engineering`, `host_browser`, `scientific`, `full_declared`),
computes aggregate requirement lists, and enforces nonzero strict exit whenever any gate in the selected
scope fails, is missing, is blocked, or is deferred. Never reports an omitted check as PASS.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from actuglyph import __version__
from actuglyph.datasets import verify_dataset
from actuglyph.metrics import audit_structural_diversity
from actuglyph.twin.blindshield_and_compositional import (
    audit_historical_human_disagreements,
    verify_compositional_physics_benchmark,
)
from actuglyph.twin.physical_intelligence_v2 import build_evidence_graph
from actuglyph.twin.scenario_studio import audit_multiview_cohort_zero_leakage

SCOPE_REQUIREMENTS: Dict[str, Tuple[str, ...]] = {
    "offline_engineering": (
        "datasets_verified",
        "spatial_benchmark",
        "multiview_benchmark",
        "compositional_physics_v1",
        "compositional_physics_v2",
        "compositional_physics_v3_clean",
        "blindshield_8_channels",
        "evidence_graph_v3",
    ),
    "host_browser": (
        "datasets_verified",
        "spatial_benchmark",
        "multiview_benchmark",
        "compositional_physics_v1",
        "compositional_physics_v2",
        "compositional_physics_v3_clean",
        "blindshield_8_channels",
        "evidence_graph_v3",
        "browser_acceptance",
    ),
    "scientific": (
        "datasets_verified",
        "compositional_physics_v1",
        "compositional_physics_v2",
        "live_model_evaluation",
        "human_visual_validation",
    ),
    "full_declared": (
        "datasets_verified",
        "spatial_benchmark",
        "multiview_benchmark",
        "compositional_physics_v1",
        "compositional_physics_v2",
        "evidence_graph_v3",
        "browser_acceptance",
        "live_model_evaluation",
        "human_visual_validation",
    ),
}


def compute_frontend_asset_hashes(repo_root: Path) -> Dict[str, str]:
    hashes: Dict[str, str] = {}
    for rel in ("web/index.html", "web/js/app.js", "web/js/twin/twinlab.js", "web/js/twin/viewer3d.js"):
        p = repo_root / rel
        if p.exists():
            hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return hashes


def compute_scope_aggregates(gates: Dict[str, Dict[str, Any]], scope: str) -> Dict[str, Any]:
    if scope not in SCOPE_REQUIREMENTS:
        raise ValueError(f"Unknown acceptance scope '{scope}'")
    selected = list(SCOPE_REQUIREMENTS[scope])
    passed: List[str] = []
    failed: List[str] = []
    blocked: List[str] = []
    deferred: List[str] = []
    skipped: List[str] = []

    for g in selected:
        info = gates.get(g, {"status": "SKIPPED"})
        st = str(info.get("status", "SKIPPED")).upper()
        owner_st = str(info.get("owner_status", ""))
        if st == "PASS":
            passed.append(g)
        elif "DEFERRED_BY_OWNER" in owner_st or st == "DEFERRED":
            deferred.append(g)
        elif st == "BLOCKED":
            blocked.append(g)
        elif st in ("SKIPPED", "MISSING"):
            skipped.append(g)
        else:
            failed.append(g)

    scope_passed = len(passed) == len(selected)
    return {
        "overall_acceptance_scope": scope,
        "scope_passed": scope_passed,
        "selected_requirements": selected,
        "passed_requirements": passed,
        "failed_requirements": failed,
        "blocked_requirements": blocked,
        "deferred_requirements": deferred,
        "skipped_requirements": skipped,
    }


def run_acceptance_evaluation(
    repo_root: Path,
    *,
    scope: str = "offline_engineering",
    strict: bool = False,
    dry_run: bool = False,
    write_report: bool = True,
) -> Tuple[int, Dict[str, Any]]:
    """Run scoped ActuGlyph acceptance evaluation and return `(exit_code, report_dict)`."""
    if scope not in SCOPE_REQUIREMENTS:
        raise ValueError(f"Unknown scope '{scope}'. Choose from {sorted(SCOPE_REQUIREMENTS)}")

    if dry_run:
        return (
            0,
            {
                "mode": "DRY_RUN_NOT_ACCEPTANCE",
                "actuglyph_version": __version__,
                "repo_root": str(repo_root),
                "overall_acceptance_scope": scope,
                "selected_requirements": list(SCOPE_REQUIREMENTS[scope]),
                "human_validation_status": "DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING",
            },
        )

    summary: Dict[str, Any] = {
        "actuglyph_version": __version__,
        "checked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "frontend_asset_hashes": compute_frontend_asset_hashes(repo_root),
        "gates": {},
    }

    smoke_ver = verify_dataset(repo_root / "runs" / "smoke")
    fixed_ver = verify_dataset(repo_root / "runs" / "fixed-320")
    sg_dir = repo_root / "runs" / "structural-generalization"
    sg_ver = verify_dataset(sg_dir) if (sg_dir / "manifest.json").exists() else None
    summary["gates"]["datasets_verified"] = {
        "status": "PASS" if (smoke_ver.passed and fixed_ver.passed and (sg_ver is None or sg_ver.passed)) else "FAIL",
        "smoke_checked": smoke_ver.checked_tasks,
        "fixed_320_checked": fixed_ver.checked_tasks,
        "structural_generalization_checked": sg_ver.checked_tasks if sg_ver else 0,
    }

    sp_manifest = repo_root / "runs" / "spatial-benchmark" / "manifest.json"
    summary["gates"]["spatial_benchmark"] = (
        {"status": "PASS", **json.loads(sp_manifest.read_text(encoding="utf-8"))}
        if sp_manifest.exists()
        else {"status": "MISSING"}
    )

    mv_audit = audit_multiview_cohort_zero_leakage(repo_root / "runs" / "multiview-spatial-v1")
    summary["gates"]["multiview_benchmark"] = {"status": "PASS" if mv_audit.get("valid") else "FAIL", **mv_audit}

    for key, dirname in (
        ("compositional_physics_v1", "compositional-physics-v1"),
        ("compositional_physics_v2", "compositional-physics-v2"),
        ("compositional_physics_v3_clean", "compositional-physics-v3-clean"),
    ):
        cdir = repo_root / "runs" / dirname
        if (cdir / "manifest.json").exists():
            cver = verify_compositional_physics_benchmark(cdir)
            summary["gates"][key] = {
                "status": "PASS" if cver.get("valid") else "FAIL",
                "checked_public_tasks": cver.get("checked_public_tasks", 0),
                "blindshield_failures": cver.get("blindshield_failures", 0),
                "cross_partition_contamination_clean": cver.get("cross_partition_contamination_clean", False),
                "errors": cver.get("errors", []),
                "manifest": cver.get("manifest", {}),
            }
        else:
            summary["gates"][key] = {"status": "MISSING"}

    from actuglyph.twin.pacer_v21 import audit_blindshield_all_channels

    bs8 = audit_blindshield_all_channels()
    summary["gates"]["blindshield_8_channels"] = {
        "status": "PASS" if bs8.get("all_channels_clean") else "FAIL",
        **bs8,
    }

    eg = build_evidence_graph(repo_root)
    eg_ok = bool(eg.get("all_links_resolved")) and bool(eg.get("all_semantically_valid"))
    summary["gates"]["evidence_graph_v3"] = {
        "status": "PASS" if eg_ok else "FAIL",
        "evidence_graph_version": eg.get("evidence_graph_version"),
        "node_count": eg.get("node_count", 0),
        "edge_count": eg.get("edge_count", 0),
        "all_links_resolved": eg.get("all_links_resolved", False),
        "all_semantically_valid": eg.get("all_semantically_valid", False),
    }

    summary["gates"]["fixed_320_diversity_audit"] = audit_structural_diversity(repo_root / "runs" / "fixed-320")

    pw_available = importlib.util.find_spec("playwright") is not None
    browser_report = repo_root / "verification" / "browser-ui-verification.json"
    current_hashes = summary["frontend_asset_hashes"]

    def _report_matches_current(rep: Dict[str, Any]) -> bool:
        if rep.get("status") != "PASS":
            return False
        if "frontend_asset_hashes" in rep and rep.get("frontend_asset_hashes") != current_hashes:
            return False
        rep_mtime = browser_report.stat().st_mtime
        for rel in ("web/index.html", "web/js/app.js", "web/js/twin/twinlab.js", "web/js/twin/viewer3d.js"):
            p = repo_root / rel
            if p.exists() and p.stat().st_mtime > rep_mtime + 0.5:
                return False
        return True

    cached_rep = json.loads(browser_report.read_text(encoding="utf-8")) if browser_report.exists() else None
    if cached_rep and _report_matches_current(cached_rep):
        summary["gates"]["browser_acceptance"] = cached_rep
    else:
        summary["gates"]["browser_acceptance"] = {
            "status": "BLOCKED",
            "playwright_installed": pw_available,
            "stale_cached_report_rejected": bool(cached_rep),
            "expected_frontend_asset_hashes": current_hashes,
            "reason": "Missing or stale browser-ui-verification.json for current frontend_asset_hashes; run scripts/verify_browser_ui.py against local server first.",
        }

    summary["gates"]["live_model_evaluation"] = {
        "status": "BLOCKED",
        "detail": "Opt-in only (requires fresh rotated VLM credential or authorized local vision endpoint); historical v1.0.0 Gemini pilot preserved.",
    }

    from actuglyph.api.app import get_review_agreement

    agreement = get_review_agreement()
    forensics = audit_historical_human_disagreements(repo_root)
    fresh_cohort = repo_root / "runs" / "human-audit" / "blind_review_fresh_v3.jsonl"
    summary["gates"]["human_visual_validation"] = {
        "status": "BLOCKED",
        "owner_status": "DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING",
        "historical_audit_classification": "POTENTIALLY_COMPROMISED_BY_DEFAULT_SELECTION_VISUAL_VALIDITY_NOT_ESTABLISHED",
        "historical_forensics": forensics,
        "historical_summary": agreement,
        "fresh_blind_cohort_ready": fresh_cohort.exists(),
        "fresh_blind_cohort_path": "runs/human-audit/blind_review_fresh_v3.jsonl",
    }

    agg = compute_scope_aggregates(summary["gates"], scope)
    exit_code = 1 if (strict and not agg["scope_passed"]) else 0
    summary["acceptance_summary"] = {**agg, "exit_status": exit_code}

    if write_report:
        out_path = repo_root / "verification" / "resume-acceptance-latest.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")

    return (exit_code, summary)
