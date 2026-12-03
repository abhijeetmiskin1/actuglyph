"""Adversarial, concurrency, structural contamination & capsule tests for Master Directive 16 (N01-N15)."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.domain import MutationOperator
from actuglyph.mutations import apply_mutation
from actuglyph.twin import (
    build_intelligence_atlas,
    check_cross_partition_contamination,
    compile_experiment_spec,
    compute_scene_dna,
    create_research_campaign,
    discover_decision_boundary,
    export_research_capsule,
    reserve_campaign_budget,
    synthesize_targeted_tasks,
    transition_campaign_status,
    validate_campaign_integrity,
    verify_partition_isolation,
    verify_research_capsule,
)
from actuglyph.worlds import TEMPLATE_REGISTRY

client = TestClient(app)


def test_n01_concurrent_budget_reservation_never_exceeds_limit(tmp_path: Path):
    """N01: 16 concurrent threads attempting to reserve from a 5-request budget must never exceed 5."""
    camp = create_research_campaign(
        tmp_path,
        name="Concurrency Race Audit",
        scientific_objective="Verify atomic flock budget enforcement",
        request_budget=5,
        generation_limit=6,
    )
    cid = camp["campaign_id"]

    def _try_reserve(i: int) -> bool:
        try:
            res = reserve_campaign_budget(tmp_path, cid, count=1, idempotency_key=f"req-{i}")
            return bool(res.get("reserved"))
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=16) as pool:
        outcomes = list(pool.map(_try_reserve, range(16)))

    assert sum(outcomes) == 5
    persisted = json.loads((tmp_path / f"{cid}.json").read_text(encoding="utf-8"))
    assert persisted["usage"]["requests_reserved"] == 5
    assert persisted["usage"]["remaining_budget"] == 0
    assert validate_campaign_integrity(persisted)["valid"] is True


def test_n01_idempotency_tamper_and_corrupt_json_rejection(tmp_path: Path):
    """N01: Duplicate idempotency keys do not double-charge; tampered hash and corrupt JSON are rejected."""
    camp = create_research_campaign(
        tmp_path,
        name="Integrity Tamper Audit",
        scientific_objective="Detect config tamper and corrupt records",
        request_budget=4,
    )
    cid = camp["campaign_id"]

    r1 = reserve_campaign_budget(tmp_path, cid, count=2, idempotency_key="dup-key-1")
    r2 = reserve_campaign_budget(tmp_path, cid, count=2, idempotency_key="dup-key-1")
    assert r1["reserved"] is True and r1["remaining_budget"] == 2
    assert r2["reserved"] is False and r2["idempotent_duplicate"] is True and r2["remaining_budget"] == 2

    # Tamper frozen_config without updating frozen_config_hash
    cpath = tmp_path / f"{cid}.json"
    data = json.loads(cpath.read_text(encoding="utf-8"))
    data["frozen_config"]["request_budget"] = 999
    cpath.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="integrity check failed"):
        reserve_campaign_budget(tmp_path, cid, count=1)

    # Corrupt JSON
    cpath.write_text("{corrupt-json", encoding="utf-8")
    with pytest.raises(ValueError, match="Corrupted campaign JSON"):
        reserve_campaign_budget(tmp_path, cid, count=1)


def test_n11_campaign_pause_resume_cancel_lifecycle(tmp_path: Path):
    """N11: PAUSED and CANCELLED campaigns block reservations; CANCELLED cannot be resumed."""
    camp = create_research_campaign(tmp_path, name="Lifecycle Test", scientific_objective="Verify pause/resume/cancel", request_budget=4)
    cid = camp["campaign_id"]

    st = transition_campaign_status(tmp_path, cid, "pause")
    assert st["campaign_status"] == "PAUSED"
    with pytest.raises(ValueError, match="PAUSED"):
        reserve_campaign_budget(tmp_path, cid, count=1)

    st2 = transition_campaign_status(tmp_path, cid, "resume")
    assert st2["campaign_status"] == "ACTIVE_RESUMED"
    res = reserve_campaign_budget(tmp_path, cid, count=1)
    assert res["reserved"] is True

    st3 = transition_campaign_status(tmp_path, cid, "cancel")
    assert st3["campaign_status"] == "CANCELLED"
    with pytest.raises(ValueError, match="CANCELLED"):
        reserve_campaign_budget(tmp_path, cid, count=1)
    with pytest.raises(ValueError, match="Cannot resume a CANCELLED"):
        transition_campaign_status(tmp_path, cid, "resume")


def test_n02_scenedna_appearance_invariance_and_contamination_guard():
    """N02: Recolored copies share identical SceneDNA; deliberate cross-partition contamination is caught."""
    w_orig, _ = TEMPLATE_REGISTRY["battery_bay"](42, target_margin_mm=6.0)
    w_recol, _, _ = apply_mutation(w_orig, MutationOperator.RECOLOR, {"palette": "high_contrast"})
    dna_orig = compute_scene_dna(w_orig)["scene_dna"]
    dna_recol = compute_scene_dna(w_recol)["scene_dna"]
    assert dna_orig == dna_recol

    # Deliberate contamination fixture: same SceneDNA placed in DISCOVERY and CONFIRMATION
    contaminated = check_cross_partition_contamination({
        "FIXED": [{"family_id": "fixed-1", "scene_dna": "dna-00000000000000000001"}],
        "DISCOVERY": [{"family_id": "disc-1", "scene_dna": dna_orig}],
        "CONFIRMATION": [{"family_id": "conf-1", "scene_dna": dna_recol}],
    })
    assert contaminated["clean"] is False
    assert "CONFIRMATION__vs__DISCOVERY" in contaminated["cross_partition_dna_overlaps"]


def test_n05_decision_boundary_discovery_dual_sided():
    """N05: Bracketing + binary search finds physical threshold and independently verifies both sides."""
    res = discover_decision_boundary(template="battery_bay", seed=42, lo_margin_mm=-12.0, hi_margin_mm=12.0)
    assert res["bracketed"] is True
    assert res["blocked_example"]["independent_agreed"] is True
    assert res["feasible_example"]["independent_agreed"] is True
    assert res["blocked_example"]["decision"] != res["feasible_example"]["decision"]
    assert res["blocked_example"]["scene_dna"] != res["feasible_example"]["scene_dna"]


def test_n10_declarative_experiment_compiler_rejects_unsafe_specs():
    """N10: Compiler accepts valid declarative specs and rejects code execution, NaN, traversal, and oversized budgets."""
    ok = compile_experiment_spec({
        "name": "Clearance Sweep",
        "weakness_type": "clearance_boundary",
        "partition": "DISCOVERY",
        "request_budget": 24,
        "generation_count": 6,
        "margin_mm": 2.5,
    })
    assert ok["compiled"] is True and ok["spec_hash"]

    bad_code = compile_experiment_spec({"name": "Inject", "code": "import os; os.system('id')"})
    assert bad_code["compiled"] is False
    assert any("Forbidden executable keys" in e for e in bad_code["errors"])

    bad_nan = compile_experiment_spec({"name": "NaN Test", "margin_mm": float("nan"), "request_budget": 9999})
    assert bad_nan["compiled"] is False
    assert any("finite" in e for e in bad_nan["errors"])
    assert any("request_budget" in e for e in bad_nan["errors"])

    bad_path = compile_experiment_spec({"name": "../../etc/passwd"})
    assert bad_path["compiled"] is False


def test_n12_evidence_backed_intelligence_atlas():
    """N12: Atlas aggregates real archived pilot results with Wilson 95% CIs and marks unevaluated cohorts explicitly."""
    repo_root = Path(__file__).resolve().parents[2]
    atlas = build_intelligence_atlas(repo_root)
    assert atlas["evidence_basis"] == "GENUINE_ARCHIVED_ARTIFACTS_ONLY"
    assert atlas["historical_pilot_summary"]["requested"] == 24
    not_eval = [d for d in atlas["dimensions"] if d["model"] == "NOT_EVALUATED"]
    assert len(not_eval) >= 2
    assert all(d["valid_accuracy"] is None for d in not_eval)


def test_n15_standalone_research_capsule_export_and_tamper_detection():
    """N15: Capsule passes independent verification and detects tampered checksums or verdicts."""
    cap = export_research_capsule(template="battery_bay", seed=42, target_margin_mm=6.0)
    ver = verify_research_capsule(cap)
    assert ver["verified"] is True

    tampered = json.loads(json.dumps(cap))
    tampered["private_proof"]["primary_decision"] = "INFEASIBLE" if cap["private_proof"]["primary_decision"] == "FEASIBLE" else "FEASIBLE"
    ver_bad = verify_research_capsule(tampered)
    assert ver_bad["verified"] is False
    assert any("SHA-256 mismatch" in e for e in ver_bad["errors"])


def test_directive16_api_routes_end_to_end():
    """API integration check for compile, boundary discovery, atlas, and capsule export/verify routes."""
    r_comp = client.post("/v1/twin/experiments/compile", json={"name": "API Spec", "weakness_type": "clearance_boundary"})
    assert r_comp.status_code == 200 and r_comp.json()["compiled"] is True

    r_bad = client.post("/v1/twin/experiments/compile", json={"name": "Bad", "exec": "print(1)"})
    assert r_bad.status_code == 400

    r_bnd = client.post("/v1/twin/boundary/discover", json={"template": "tool_station", "seed": 42})
    assert r_bnd.status_code == 200 and r_bnd.json()["bracketed"] is True

    r_atlas = client.get("/v1/twin/atlas")
    assert r_atlas.status_code == 200 and r_atlas.json()["evidence_basis"] == "GENUINE_ARCHIVED_ARTIFACTS_ONLY"

    r_cap = client.post("/v1/twin/capsules/export", json={"template": "battery_bay", "seed": 42, "target_margin_mm": 6.0})
    assert r_cap.status_code == 200
    r_ver = client.post("/v1/twin/capsules/verify", json=r_cap.json())
    assert r_ver.status_code == 200 and r_ver.json()["verified"] is True
