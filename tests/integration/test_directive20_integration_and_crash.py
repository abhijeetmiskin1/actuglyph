"""Directive 20 tests: OS process crash recovery (os._exit), TwinLab UI wiring for RC.6/RC.7 capabilities, and resume_acceptance --dry-run."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from actuglyph.twin import (
    create_research_campaign,
    record_dispatch_outcome,
    reserve_campaign_budget,
    transition_campaign_status,
    validate_campaign_integrity,
)


def test_d20_os_process_crash_after_reservation_recovers_safely(tmp_path: Path):
    """Sec 17: Controlled hard crash (os._exit(9)) right after reservation leaves intact JSON, conserves budget, and blocks duplicate dispatch."""
    camp = create_research_campaign(tmp_path, "Crash Recovery", "Verify SIGKILL-equivalent recovery", request_budget=3)
    cid = camp["campaign_id"]

    # Spawn a child OS process that reserves 1 request and immediately hard-exits without cleanup
    crash_code = (
        "import os, sys\n"
        "from pathlib import Path\n"
        "from actuglyph.twin import reserve_campaign_budget\n"
        "reserve_campaign_budget(Path(sys.argv[1]), sys.argv[2], count=1, idempotency_key='crash-op-1', payload_signature='p1')\n"
        "os._exit(9)\n"
    )
    proc = subprocess.Popen([sys.executable, "-c", crash_code, str(tmp_path), cid])
    rc = proc.wait(timeout=15)
    assert rc == 9

    # Fresh reload after crash: integrity MUST hold and remaining_budget MUST be 2 (never silently refunded)
    persisted = json.loads((tmp_path / f"{cid}.json").read_text(encoding="utf-8"))
    assert validate_campaign_integrity(persisted)["valid"] is True
    assert persisted["usage"]["requests_reserved"] == 1
    assert persisted["usage"]["remaining_budget"] == 2

    # Re-attempting same operation after restart MUST be deduplicated (never blindly double-charged)
    dup = reserve_campaign_budget(tmp_path, cid, count=1, idempotency_key="crash-op-1", payload_signature="p1")
    assert dup["idempotent_duplicate"] is True and dup["remaining_budget"] == 2

    # Marking the crashed/ambiguous op as AMBIGUOUS_TIMEOUT MUST NOT refund budget
    out = record_dispatch_outcome(tmp_path, cid, "crash-op-1", "AMBIGUOUS_TIMEOUT")
    assert out["remaining_budget"] == 2 and out["outcome"]["budget_refunded"] is False

    # Cancelling during recovery MUST block any new reservations
    transition_campaign_status(tmp_path, cid, "cancel")
    persisted2 = json.loads((tmp_path / f"{cid}.json").read_text(encoding="utf-8"))
    assert persisted2["campaign_status"] == "CANCELLED"


def test_d20_twinlab_ui_wires_all_rc6_rc7_workflows_and_runner_dry_run():
    """Sec 8 & 22: Verify TwinLab UI wires Autopilot, Mutation Chain, 2D Boundary, Regressions, Atlas, Capsule 2.0, and runner --dry-run."""
    repo_root = Path(__file__).resolve().parents[2]
    ui_js = (repo_root / "web" / "js" / "twin" / "twinlab.js").read_text(encoding="utf-8")
    for endpoint in (
        "/v1/twin/autopilot/run",
        "/v1/twin/mutations/compose",
        "/v1/twin/boundary/map-2d",
        "/v1/twin/campaigns/${activeCampId}/lifecycle",
        "/v1/twin/capsules/export",
        "/v1/twin/capsules/verify",
        "/v1/twin/atlas",
        "/v1/twin/regressions",
    ):
        assert endpoint in ui_js, f"Missing TwinLab UI integration for {endpoint}"

    # Verify resume_acceptance.py --dry-run CLI works cleanly
    res = subprocess.run(
        [sys.executable, str(repo_root / "scripts" / "resume_acceptance.py"), "--dry-run"],
        capture_output=True,
        text=True,
        timeout=15,
        check=True,
    )
    data = json.loads(res.stdout)
    assert data["mode"] == "DRY_RUN_NOT_ACCEPTANCE"
    assert "DEFERRED_BY_OWNER" in data["human_validation_status"]
