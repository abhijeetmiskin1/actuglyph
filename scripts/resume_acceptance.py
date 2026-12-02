"""Single-command autonomous acceptance resume script for ActuGlyph.

Rechecks newly available external prerequisites (configured provider credentials,
local vision endpoint, Docker daemon, and completed blind human reviews), runs any
newly unblocked acceptance steps automatically, and updates verification evidence.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from actuglyph import __version__
from actuglyph.api.app import get_review_agreement
from actuglyph.datasets import verify_dataset
from actuglyph.evaluation import create_adapter, load_dotenv_if_present, run_evaluation
from actuglyph.metrics import audit_structural_diversity, compute_evaluation_metrics

REPO_ROOT = Path(__file__).resolve().parents[1]


def _check_docker_daemon() -> Dict[str, Any]:
    try:
        proc = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=8)
        if proc.returncode == 0:
            return {"status": "AVAILABLE", "detail": "Docker daemon reachable"}
        return {"status": "BLOCKED", "detail": (proc.stderr or proc.stdout).strip().splitlines()[0] if (proc.stderr or proc.stdout) else "Docker daemon not running"}
    except Exception as exc:
        return {"status": "BLOCKED", "detail": str(exc)}


def main() -> int:
    loaded_keys = load_dotenv_if_present(REPO_ROOT)
    summary: Dict[str, Any] = {
        "actuglyph_version": __version__,
        "checked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "env_keys_loaded_from_local_file": len(loaded_keys),
        "gates": {},
    }

    # 1. Core dataset verification
    smoke_ver = verify_dataset(REPO_ROOT / "runs" / "smoke")
    fixed_ver = verify_dataset(REPO_ROOT / "runs" / "fixed-320")
    summary["gates"]["datasets_verified"] = {
        "status": "PASS" if (smoke_ver.passed and fixed_ver.passed) else "FAIL",
        "smoke_checked": smoke_ver.checked_tasks,
        "fixed_320_checked": fixed_ver.checked_tasks,
    }

    # 2. Structural diversity audit on fixed-320
    summary["gates"]["fixed_320_diversity_audit"] = audit_structural_diversity(REPO_ROOT / "runs" / "fixed-320")

    # 3. Real model evaluation gate
    adapter_name = None
    if os.getenv("GEMINI_API_KEY"):
        adapter_name = "gemini"
    elif os.getenv("OPENAI_API_KEY"):
        adapter_name = "openai"
    elif os.getenv("LOCAL_VISION_MODEL") or os.getenv("OLLAMA_VISION_MODEL"):
        adapter_name = "local"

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
        summary["gates"]["real_model_evaluation"] = {
            "status": "PASS" if not metrics.get("contains_mock") and metrics.get("valid_responses_n", 0) > 0 else "PARTIAL",
            "adapter": f"{adapter.provider}:{adapter.model_id}",
            "evaluation_tier": adapter.evaluation_tier,
            "records": len(records),
            "metrics": metrics,
        }
    else:
        summary["gates"]["real_model_evaluation"] = {
            "status": "BLOCKED",
            "detail": "No frontier API credentials or local vision model configured yet.",
        }

    # 4. Blind human review gate
    agreement = get_review_agreement()
    if agreement.get("submitted_reviews", 0) >= 20:
        summary["gates"]["blind_human_audit"] = {"status": "PASS", **agreement}
    else:
        summary["gates"]["blind_human_audit"] = {
            "status": "BLOCKED",
            "detail": f"Only {agreement.get('submitted_reviews', 0)} blind reviews submitted (need >= 20).",
            **agreement,
        }

    # 5. Docker clean build gate
    docker_state = _check_docker_daemon()
    if docker_state["status"] == "AVAILABLE":
        proc = subprocess.run(
            ["docker", "build", "-t", f"actuglyph:{__version__}", "."],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=600,
        )
        summary["gates"]["docker_clean_build"] = {
            "status": "PASS" if proc.returncode == 0 else "FAIL",
            "detail": f"docker build exit={proc.returncode}",
        }
    else:
        summary["gates"]["docker_clean_build"] = docker_state

    out_path = REPO_ROOT / "verification" / "resume-acceptance-latest.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
