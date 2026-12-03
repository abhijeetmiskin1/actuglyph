"""Directive 17 deep verification tests: cross-process locking, SceneDNA 2.0, Hypothesis Lab, Boundary 2.0, Capsule 2.0, Autopilot & Mobile CSS."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from actuglyph.twin import (
    build_intelligence_atlas,
    compile_experiment_spec,
    compute_scene_distance,
    compute_scene_dna,
    create_hypothesis,
    create_research_campaign,
    discover_decision_boundary,
    evaluate_hypothesis,
    export_research_capsule,
    reserve_campaign_budget,
    synthesize_targeted_tasks,
    verify_partition_isolation,
    verify_research_capsule,
)
from actuglyph.worlds import TEMPLATE_REGISTRY


def test_d17_cross_process_budget_lock_and_conflicting_idempotency(tmp_path: Path):
    """Sec 8: Independent OS processes contending on fcntl.flock never overspend; conflicting idempotency payload rejected."""
    camp = create_research_campaign(tmp_path, "Proc Race", "Cross-process lock audit", request_budget=4)
    cid = camp["campaign_id"]

    worker_code = (
        "import sys\n"
        "from pathlib import Path\n"
        "from actuglyph.twin import reserve_campaign_budget\n"
        "cdir, cid, idx = sys.argv[1], sys.argv[2], sys.argv[3]\n"
        "try:\n"
        "    r = reserve_campaign_budget(Path(cdir), cid, count=1, idempotency_key=f'proc-{idx}', payload_signature='unit')\n"
        "    sys.exit(0 if r.get('reserved') else 2)\n"
        "except ValueError:\n"
        "    sys.exit(1)\n"
    )
    procs = [subprocess.Popen([sys.executable, "-c", worker_code, str(tmp_path), cid, str(i)]) for i in range(10)]
    codes = [p.wait(timeout=15) for p in procs]
    assert sum(1 for c in codes if c == 0) == 4
    persisted = json.loads((tmp_path / f"{cid}.json").read_text(encoding="utf-8"))
    assert persisted["usage"]["requests_reserved"] == 4
    assert persisted["usage"]["remaining_budget"] == 0

    # Conflicting payload on an already-used idempotency key must be rejected
    camp2 = create_research_campaign(tmp_path, "Idemp Conflict", "Verify payload conflict rejection", request_budget=5)
    cid2 = camp2["campaign_id"]
    reserve_campaign_budget(tmp_path, cid2, count=1, idempotency_key="k1", payload_signature="task_a")
    dup = reserve_campaign_budget(tmp_path, cid2, count=1, idempotency_key="k1", payload_signature="task_a")
    assert dup["idempotent_duplicate"] is True
    with pytest.raises(ValueError, match="conflicting payload"):
        reserve_campaign_budget(tmp_path, cid2, count=2, idempotency_key="k1", payload_signature="task_b")


def test_d17_strict_compiler_schema_and_hypothesis_lab(tmp_path: Path):
    """Sec 11 & 20: Strict compiler rejects unknown/nested fields; Hypothesis Lab freezes and evaluates SUPPORTED/INCONCLUSIVE."""
    bad_unknown = compile_experiment_spec({"name": "Strict", "unexpected_param": 123})
    assert bad_unknown["compiled"] is False
    assert any("Unknown fields" in e for e in bad_unknown["errors"])

    bad_nested = compile_experiment_spec({"name": "Nested", "notes": {"inject": True}})
    assert bad_nested["compiled"] is False
    assert any("Nested container" in e for e in bad_nested["errors"])

    camp = create_research_campaign(tmp_path, "Hyp Camp", "Test Hypothesis Lab", request_budget=10)
    cid = camp["campaign_id"]
    hyp = create_hypothesis(
        tmp_path,
        cid,
        pattern_description="Tight clearance margins increase false feasible answers",
        physical_variable="target_margin_mm",
        expected_relationship="failure rate rises as margin approaches 0",
        success_threshold=0.75,
        min_samples=4,
    )
    assert hyp["frozen"] is True and hyp["status"] == "FROZEN_AWAITING_CONFIRMATION"

    # Too few valid trials -> INCONCLUSIVE
    inc = evaluate_hypothesis(tmp_path, cid, hyp["hypothesis_id"], [{"supports_hypothesis": True}, {"transport_error": True}])
    assert inc["status"] == "INCONCLUSIVE"

    # Sufficient supporting trials -> SUPPORTED (without mutating frozen_spec_hash)
    sup = evaluate_hypothesis(
        tmp_path,
        cid,
        hyp["hypothesis_id"],
        [{"supports_hypothesis": True}] * 4 + [{"supports_hypothesis": False}],
    )
    assert sup["status"] == "SUPPORTED"
    assert sup["frozen_spec_hash"] == hyp["frozen_spec_hash"]


def test_d17_scenedna2_order_and_id_rename_invariance_plus_distance():
    """Sec 10: Shuffling component order and renaming component IDs preserve SceneDNA; near-duplicate distance works separately."""
    w1, _ = TEMPLATE_REGISTRY["battery_bay"](42, target_margin_mm=6.0)
    w_shifted, _ = TEMPLATE_REGISTRY["battery_bay"](42, target_margin_mm=7.5)
    w_other_tpl, _ = TEMPLATE_REGISTRY["tool_station"](42, target_margin_mm=6.0)

    # Clone, reverse component order, and rename component IDs consistently on frozen Pydantic models
    id_map = {c.id: f"renamed_{idx}" for idx, c in enumerate(w1.components)}
    renamed_comps = [c.model_copy(update={"id": id_map[c.id]}) for c in reversed(w1.components)]
    renamed_acts = [
        a.model_copy(update={"component_id": id_map.get(a.component_id, a.component_id)})
        for a in w1.allowed_actions
    ]
    w_renamed = w1.model_copy(update={"components": renamed_comps, "allowed_actions": renamed_acts})

    dna1 = compute_scene_dna(w1)
    dna_renamed = compute_scene_dna(w_renamed)
    assert dna1["scene_dna"] == dna_renamed["scene_dna"]
    assert dna1["order_invariant"] is True and dna1["id_rename_invariant"] is True

    # Different template/semantics must NOT merge
    assert dna1["scene_dna"] != compute_scene_dna(w_other_tpl)["scene_dna"]

    # Geometric distance separates exact hash from near-duplicate geometry
    dist_near = compute_scene_distance(w1, w_shifted, near_dup_threshold_mm=5.0)
    assert dist_near["same_topology"] is True
    assert dist_near["exact_dna_match"] is False
    assert dist_near["near_duplicate"] is True


def test_d17_boundary2_wilson_terminology_and_capsule2_recomputed_hash_tamper():
    """Sec 14, 24, 31: Grid-based boundary reports finite-grid scope; Wilson labeled asymptotic; Capsule 2.0 rejects forged hashes."""
    bnd = discover_decision_boundary("battery_bay", seed=42, grid_samples=9)
    assert bnd["bracketed"] is True
    assert bnd["grid_samples"] == 9
    assert len(bnd["transition_intervals"]) >= 1
    assert "not an exhaustive continuous-space proof" in bnd["scope_note"]

    repo_root = Path(__file__).resolve().parents[2]
    atlas = build_intelligence_atlas(repo_root)
    assert atlas["ci_method"] == "wilson_score_asymptotic_95"

    # Capsule 2.0 adversarial test: attacker flips decision AND recomputes private_sha256!
    cap = export_research_capsule("battery_bay", seed=42, target_margin_mm=6.0)
    forged = json.loads(json.dumps(cap))
    forged["private_proof"]["primary_decision"] = "INFEASIBLE" if cap["private_proof"]["primary_decision"] == "FEASIBLE" else "FEASIBLE"
    forged["checksums"]["private_sha256"] = hashlib.sha256(
        json.dumps(forged["private_proof"], sort_keys=True).encode("utf-8")
    ).hexdigest()

    ver = verify_research_capsule(forged)
    assert ver["format_valid"] is True
    assert ver["hashes_match"] is True  # Attacker forged the hash!
    assert ver["physical_proof_valid"] is False  # Independent dual solver still catches it!
    assert ver["verified"] is False


def test_d17_end_to_end_offline_autopilot_and_mobile_css(tmp_path: Path):
    """Sec 2 & 5: Full offline research workflow + mobile responsive nav & reduced-motion CSS check."""
    # 1. Compile spec -> Create campaign -> Freeze hypothesis -> Synthesize DISCOVERY & CONFIRMATION -> Reserve budget -> Export Capsule
    comp = compile_experiment_spec({"name": "Autopilot Run", "weakness_type": "clearance_boundary", "partition": "DISCOVERY", "request_budget": 10, "generation_count": 2})
    assert comp["compiled"] is True
    camp = create_research_campaign(tmp_path, comp["plan"]["name"], "Offline autopilot E2E test", request_budget=comp["plan"]["request_budget"])
    cid = camp["campaign_id"]
    hyp = create_hypothesis(tmp_path, cid, "Near-zero clearance degrades accuracy", "margin_mm", "accuracy drops near 0", success_threshold=0.7, min_samples=2)
    disc = synthesize_targeted_tasks(tmp_path, cid, weakness_type="clearance_boundary", partition="DISCOVERY", count=2)
    conf = synthesize_targeted_tasks(tmp_path, cid, weakness_type="clearance_boundary", partition="CONFIRMATION", count=2)
    assert disc["accepted_count"] == 2 and conf["accepted_count"] == 2
    assert conf["partition_isolation"]["isolated"] is True

    res = reserve_campaign_budget(tmp_path, cid, count=2, idempotency_key="autopilot-batch-1", payload_signature="fixture")
    assert res["reserved"] is True
    ev = evaluate_hypothesis(tmp_path, cid, hyp["hypothesis_id"], [{"supports_hypothesis": True}, {"supports_hypothesis": True}])
    assert ev["status"] == "SUPPORTED"

    cap = export_research_capsule("battery_bay", seed=42, target_margin_mm=6.0)
    assert verify_research_capsule(cap)["verified"] is True

    # 2. Verify mobile CSS keeps .sidebar reachable in viewport and respects prefers-reduced-motion
    css = (Path(__file__).resolve().parents[2] / "web" / "styles" / "studio.css").read_text(encoding="utf-8")
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "transform: translateX(-100%)" not in css
    assert "overflow-x: auto;" in css
