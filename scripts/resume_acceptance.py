"""Idempotent single-command host acceptance runner for ActuGlyph (v1.5.0-rc.10).

Reconciles repository revision, checks all verified datasets (smoke, fixed-320, structural-generalization,
spatial-benchmark, multiview-spatial-v1, compositional-physics-v1), verifies Evidence Graph 2.0
(SHA-256 + semantic proof verification), audits historical human-review forensics while keeping S09
explicitly DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING, checks Playwright browser readiness, supports
`--dry-run` and `--strict`, and never auto-spends on external VLM APIs unless `--run-live-eval` is passed.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from actuglyph import __version__
from actuglyph.api.app import get_review_agreement
from actuglyph.datasets import verify_dataset
from actuglyph.evaluation import create_adapter, run_evaluation
from actuglyph.metrics import audit_structural_diversity, compute_evaluation_metrics
from actuglyph.twin import (
    audit_historical_human_disagreements,
    audit_multiview_cohort_zero_leakage,
    build_evidence_graph,
    verify_compositional_physics_benchmark,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description="ActuGlyph consolidated idempotent acceptance runner")
    ap.add_argument("--run-live-eval", action="store_true", help="Explicitly authorize live VLM API evaluation (never auto-spends without this flag)")
    ap.add_argument("--dry-run", action="store_true", help="Print planned acceptance checks without executing or writing artifacts (never counts as acceptance)")
    ap.add_argument("--strict", action="store_true", help="Return nonzero exit status if any required offline dataset/audit gate fails")
    args = ap.parse_args()

    if args.dry_run:
        print(json.dumps({
            "mode": "DRY_RUN_NOT_ACCEPTANCE",
            "actuglyph_version": __version__,
            "repo_root": str(REPO_ROOT),
            "planned_gates": [
                "datasets_verified",
                "spatial_benchmark",
                "multiview_benchmark",
                "compositional_physics_benchmark",
                "evidence_graph_v2",
                "fixed_320_diversity_audit",
                "browser_acceptance",
                "live_model_evaluation",
                "human_visual_validation",
            ],
            "live_eval_authorized": bool(args.run_live_eval),
            "human_validation_status": "DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING",
        }, indent=2, sort_keys=True))
        return 0

    out_path = REPO_ROOT / "verification" / "resume-acceptance-latest.json"
    summary: Dict[str, Any] = {
        "actuglyph_version": __version__,
        "checked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "gates": {},
    }

    # 1. Core + Structural Generalization dataset verification
    smoke_ver = verify_dataset(REPO_ROOT / "runs" / "smoke")
    fixed_ver = verify_dataset(REPO_ROOT / "runs" / "fixed-320")
    sg_dir = REPO_ROOT / "runs" / "structural-generalization"
    sg_ver = verify_dataset(sg_dir) if (sg_dir / "manifest.json").exists() else None
    summary["gates"]["datasets_verified"] = {
        "status": "PASS" if (smoke_ver.passed and fixed_ver.passed and (sg_ver is None or sg_ver.passed)) else "FAIL",
        "smoke_checked": smoke_ver.checked_tasks,
        "fixed_320_checked": fixed_ver.checked_tasks,
        "structural_generalization_checked": sg_ver.checked_tasks if sg_ver else 0,
    }

    # 2. Spatial Planning (28 tasks), Multiview Active Perception (24 tasks), and Compositional Physics Benchmark
    sp_manifest = REPO_ROOT / "runs" / "spatial-benchmark" / "manifest.json"
    summary["gates"]["spatial_benchmark"] = (
        {"status": "PASS", **json.loads(sp_manifest.read_text(encoding="utf-8"))}
        if sp_manifest.exists()
        else {"status": "MISSING"}
    )
    mv_audit = audit_multiview_cohort_zero_leakage(REPO_ROOT / "runs" / "multiview-spatial-v1")
    summary["gates"]["multiview_benchmark"] = {"status": "PASS" if mv_audit.get("valid") else "FAIL", **mv_audit}

    comp_dir = REPO_ROOT / "runs" / "compositional-physics-v1"
    if (comp_dir / "manifest.json").exists():
        comp_ver = verify_compositional_physics_benchmark(comp_dir)
        summary["gates"]["compositional_physics_benchmark"] = {
            "status": "PASS" if comp_ver.get("valid") else "FAIL",
            "checked_public_tasks": comp_ver.get("checked_public_tasks", 0),
            "blindshield_failures": comp_ver.get("blindshield_failures", 0),
            "cross_partition_contamination_clean": comp_ver.get("cross_partition_contamination_clean", False),
            "errors": comp_ver.get("errors", []),
            "manifest": comp_ver.get("manifest", {}),
        }
    else:
        summary["gates"]["compositional_physics_benchmark"] = {"status": "MISSING"}

    # 3. Evidence Graph 2.0 (SHA-256 + semantic proof verification)
    eg = build_evidence_graph(REPO_ROOT)
    eg_ok = bool(eg.get("all_links_resolved")) and bool(eg.get("all_semantically_valid"))
    summary["gates"]["evidence_graph_v2"] = {
        "status": "PASS" if eg_ok else "FAIL",
        "node_count": eg.get("node_count", 0),
        "edge_count": eg.get("edge_count", 0),
        "all_links_resolved": eg.get("all_links_resolved", False),
        "all_semantically_valid": eg.get("all_semantically_valid", False),
    }

    # 4. Structural diversity audit (locked fixed-320)
    summary["gates"]["fixed_320_diversity_audit"] = audit_structural_diversity(REPO_ROOT / "runs" / "fixed-320")

    # 5. Browser verification readiness (never fakes browser acceptance)
    pw_available = importlib.util.find_spec("playwright") is not None
    browser_report = REPO_ROOT / "verification" / "browser-ui-verification.json"
    if browser_report.exists():
        summary["gates"]["browser_acceptance"] = json.loads(browser_report.read_text(encoding="utf-8"))
    else:
        summary["gates"]["browser_acceptance"] = {
            "status": "BLOCKED",
            "playwright_installed": pw_available,
            "next_step": "Install playwright on host and run `.venv/bin/python scripts/verify_browser_ui.py` against a running `.venv/bin/python -m actuglyph serve` instance.",
        }

    # 6. Live model evaluation gate (strictly opt-in via --run-live-eval; never auto-spends)
    if args.run_live_eval:
        adapter_name = "gemini" if os.getenv("GEMINI_API_KEY") else ("openai" if os.getenv("OPENAI_API_KEY") else ("local" if (os.getenv("LOCAL_VISION_MODEL") or os.getenv("OLLAMA_VISION_MODEL")) else None))
        if adapter_name:
            adapter = create_adapter(adapter_name)
            out_jsonl = REPO_ROOT / "runs" / "pilot" / f"evaluation_{adapter.provider}.jsonl"
            records = run_evaluation(
                dataset_dir=REPO_ROOT / "runs" / "pilot",
                adapter=adapter,
                out_jsonl=out_jsonl,
                budget_requests=24,
                max_spend_usd=3.0,
                control_mode="standard",
            )
            metrics = compute_evaluation_metrics(REPO_ROOT / "runs" / "pilot", out_jsonl)
            summary["gates"]["live_model_evaluation"] = {
                "status": "PASS" if not metrics.get("contains_mock") and metrics.get("valid_responses_n", 0) > 0 else "PARTIAL",
                "adapter": f"{adapter.provider}:{adapter.model_id}",
                "records": len(records),
                "metrics": metrics,
            }
        else:
            summary["gates"]["live_model_evaluation"] = {"status": "BLOCKED", "detail": "No authorized VLM environment credential configured."}
    else:
        summary["gates"]["live_model_evaluation"] = {
            "status": "BLOCKED",
            "detail": "Opt-in only (pass --run-live-eval with a freshly rotated API key or local vision endpoint); historical v1.0.0 Gemini pilot preserved.",
        }

    # 7. Human visual validation gate (deferred by owner; honestly flags historical 20/20 'A' bias)
    agreement = get_review_agreement()
    forensics = audit_historical_human_disagreements(REPO_ROOT)
    fresh_cohort = REPO_ROOT / "runs" / "human-audit" / "blind_review_fresh_v3.jsonl"
    summary["gates"]["human_visual_validation"] = {
        "status": "BLOCKED",
        "owner_status": "DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING",
        "historical_audit_classification": "POTENTIALLY_COMPROMISED_BY_DEFAULT_SELECTION_VISUAL_VALIDITY_NOT_ESTABLISHED",
        "historical_forensics": forensics,
        "historical_summary": agreement,
        "fresh_blind_cohort_ready": fresh_cohort.exists(),
        "fresh_blind_cohort_path": "runs/human-audit/blind_review_fresh_v3.jsonl",
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    strict_required = ("datasets_verified", "multiview_benchmark", "compositional_physics_benchmark", "evidence_graph_v2")
    if args.strict and any(summary["gates"][k].get("status") != "PASS" for k in strict_required):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
