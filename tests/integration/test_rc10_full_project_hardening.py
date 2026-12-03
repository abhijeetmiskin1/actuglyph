"""Integration tests for v1.5.0-rc.10 full-project hardening, BlindShield evaluation enforcement,
expanded Compositional Physics Benchmark verification, API routes, CLI subcommands, and TwinLab UI.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.cli import main as cli_main
from actuglyph.evaluation import create_adapter, run_evaluation
from actuglyph.twin import build_compositional_physics_benchmark, verify_compositional_physics_benchmark

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_expanded_compositional_benchmark_diversity_and_tamper_detection(tmp_path: Path) -> None:
    out_dir = tmp_path / "comp-v1"
    manifest = build_compositional_physics_benchmark(out_dir)
    assert manifest["accepted_tasks"] >= 40
    assert manifest["composed_multi_mechanism_tasks"] >= 30
    assert manifest["unique_core_physical_structures"] >= 20
    assert manifest["cross_partition_contamination_clean"] is True
    assert manifest["all_outbound_payloads_blindshield_clean"] is True

    ver = verify_compositional_physics_benchmark(out_dir)
    assert ver["valid"] is True
    assert ver["blindshield_failures"] == 0

    # Tamper with public_tasks.jsonl and confirm SHA-256 mismatch is caught
    pub_path = out_dir / "public_tasks.jsonl"
    pub_path.write_text(pub_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    tampered = verify_compositional_physics_benchmark(out_dir)
    assert tampered["valid"] is False
    assert any("SHA-256 mismatch" in e for e in tampered["errors"])


def test_blindshield_enforced_in_run_evaluation(tmp_path: Path) -> None:
    adapter = create_adapter("mock:always_A")
    out_jsonl = tmp_path / "eval_blindshield.jsonl"
    records = run_evaluation(
        dataset_dir=REPO_ROOT / "runs" / "smoke",
        adapter=adapter,
        out_jsonl=out_jsonl,
        budget_requests=4,
        enforce_blindshield=True,
    )
    assert len(records) == 4
    for rec in records:
        assert rec.request_config.get("blindshield_verified") is True
        pub_id = str(rec.request_config.get("blindshield_public_id", ""))
        assert pub_id.startswith("pub-")
        assert "clear" not in pub_id.lower() and "blocked" not in pub_id.lower()


def test_rc10_twin_api_routes() -> None:
    client = TestClient(app)

    r_comp = client.get("/v1/twin/compositional-benchmark")
    assert r_comp.status_code == 200
    assert r_comp.json()["valid"] is True

    r_bs = client.post(
        "/v1/twin/blindshield/audit",
        json={
            "task_id": "mv-clear-001",
            "question": "Is the path clear?",
            "answer_options": [{"id": "A", "text": "Yes"}, {"id": "B", "text": "No"}],
            "reference_answer": "A",
            "witness": "secret_witness",
        },
    )
    assert r_bs.status_code == 200
    body = r_bs.json()
    assert body["audit"]["clean"] is True
    assert body["projected_public_payload"]["public_task_id"].startswith("pub-")
    assert "reference_answer" not in body["projected_public_payload"]

    r_hf = client.get("/v1/twin/forensics/human-audit")
    assert r_hf.status_code == 200
    assert r_hf.json()["primary_root_cause_classification"] == "INTERFACE_DEFAULT_SELECTION_DEFECT"
    assert r_hf.json()["s09_status"] == "DEFERRED_BY_OWNER — HUMAN_VALIDATION_PENDING"

    r_eg = client.get("/v1/twin/evidence/graph")
    assert r_eg.status_code == 200
    assert r_eg.json()["all_links_resolved"] is True
    assert r_eg.json()["all_semantically_valid"] is True


def test_rc10_cli_subcommands(capsys) -> None:
    rc_hf = cli_main(["human-forensics", "--repo-root", str(REPO_ROOT)])
    assert rc_hf == 0
    out_hf = json.loads(capsys.readouterr().out)
    assert out_hf["primary_root_cause_classification"] == "INTERFACE_DEFAULT_SELECTION_DEFECT"

    rc_eg = cli_main(["evidence-graph", "--repo-root", str(REPO_ROOT)])
    assert rc_eg == 0
    out_eg = json.loads(capsys.readouterr().out)
    assert out_eg["all_semantically_valid"] is True


def test_twinlab_ui_contains_rc10_controls() -> None:
    js = (REPO_ROOT / "web" / "js" / "twin" / "twinlab.js").read_text(encoding="utf-8")
    for token in ("evCompBtn", "evBlindBtn", "evForensicsBtn", "all_semantically_valid", 'aria-pressed'):
        assert token in js
