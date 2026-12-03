"""Directive 22 tests: BlindShield outbound leakage guard, human-audit forensics, compositional benchmark, Evidence Graph 2.0 & SVG visuals."""

from __future__ import annotations

import json
from pathlib import Path

from actuglyph.twin import (
    audit_historical_human_disagreements,
    audit_serialized_outbound_payload,
    build_compositional_physics_benchmark,
    build_evidence_graph,
    project_public_blind_task,
)


def test_d22_blindshield_outbound_leakage_prevention():
    """Sec 12: BlindShield anonymizes evaluator clear/blocked IDs and strips private fields; leaking payloads are caught."""
    raw = {
        "task_id": "mv-01-blocked-top",
        "question": "Can the payload translate safely?",
        "options": [{"id": "A", "text": "Yes"}, {"id": "B", "text": "No"}],
        "image_relpath": "images/mv-01-blocked-top.png",
        "reference_answer": "B",
        "witness": {"obstacle_id": "hidden_wall"},
        "certificate": {"hash": "abc"},
    }
    projected = project_public_blind_task(raw)
    assert projected["public_task_id"].startswith("pub-")
    assert "blocked" not in projected["public_task_id"].lower()
    assert "blocked" not in projected["image_ref"].lower()
    assert "reference_answer" not in projected
    assert audit_serialized_outbound_payload(projected)["clean"] is True

    # Deliberately leaking payload must be rejected by outbound audit
    leaking = {**projected, "public_task_id": "task-clear-01", "reference_answer": "A"}
    res_bad = audit_serialized_outbound_payload(leaking)
    assert res_bad["clean"] is False
    assert len(res_bad["errors"]) >= 2


def test_d22_historical_human_audit_forensics():
    """Sec 11: Forensics confirms legacy 20/20 'A'+'medium' default-selection defect and verifies current UI disables submit."""
    repo_root = Path(__file__).resolve().parents[2]
    forensics = audit_historical_human_disagreements(repo_root)
    assert forensics["available"] is True
    assert forensics["primary_root_cause_classification"] == "INTERFACE_DEFAULT_SELECTION_DEFECT"
    assert forensics["current_ui_defect_repaired"] is True
    assert forensics["historical_records_preserved_untouched"] is True
    assert "DEFERRED_BY_OWNER" in forensics["s09_status"]


def test_d22_compositional_benchmark_and_evidence_graph_2_0(tmp_path: Path):
    """Sec 8, 9, 25, 27: Compositional benchmark has genuine multi-mechanism diversity, zero contamination; Evidence Graph 2.0 validates hashes & proofs."""
    mf = build_compositional_physics_benchmark(tmp_path / "comp-v1", composed_count=12, catalog_seeds_per_family=2)
    assert mf["benchmark_id"] == "actuglyph-compositional-physics-v1"
    assert mf["composed_multi_mechanism_tasks"] >= 6
    assert mf["unique_core_physical_structures"] >= 10
    assert mf["cross_partition_contamination_clean"] is True
    assert mf["all_outbound_payloads_blindshield_clean"] is True

    repo_root = Path(__file__).resolve().parents[2]
    eg = build_evidence_graph(repo_root)
    assert eg["evidence_graph_version"] in ("2.0.0", "3.0.0")
    assert eg["all_links_resolved"] is True
    assert eg["semantic_errors"] == []
    assert all(n.get("sha256") and n.get("semantic_valid") for n in eg["nodes"])

    ui_js = (repo_root / "web" / "js" / "twin" / "twinlab.js").read_text(encoding="utf-8")
    assert 'aria-label="Constraint Intervention Graph"' in ui_js
    assert 'aria-label="Adaptive 2D Boundary Map"' in ui_js
