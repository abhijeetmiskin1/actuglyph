"""Adversarial & functional tests for PACER (Proof-Constrained Adaptive Counterexample and Evidence Reduction)."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.evaluation.adapters import MockVisionAdapter
from actuglyph.twin import (
    discover_physical_visual_double_boundary,
    export_pacer_failure_certificate,
    generate_certified_intervention_family,
    run_pacer_adaptive_search,
    run_proof_constrained_reduction,
    verify_pacer_failure_certificate,
)
from actuglyph.worlds.compositional import enrich_structural_diversity, generate_composed_wrench_and_extract


def _rehash(cert: dict) -> dict:
    body = {k: v for k, v in cert.items() if k != "certificate_sha256"}
    sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return {**body, "certificate_sha256": sha}


def test_pacer_physical_visual_double_boundary_classifies_observation_validity() -> None:
    res = discover_physical_visual_double_boundary(template="battery_bay", seed=42)
    assert res["method"] == "PACER_PHYSICAL_VISUAL_DOUBLE_BOUNDARY"
    assert res["physical_boundary"]["boundary_found"] is True
    assert len(res["pairs"]) == 2
    assert any(p["classification"] == "PHYSICALLY_AND_VISUALLY_VERIFIED" for p in res["pairs"])
    assert "does NOT claim universal" in res["observation_model_scope"]


def test_pacer_certified_intervention_family_physical_vs_cosmetic() -> None:
    fam = generate_certified_intervention_family(
        template="battery_bay", seed=42, base_margin_mm=6.0, adapter=MockVisionAdapter(mode="always_A")
    )
    assert fam["physical_flips_reference"] is True
    assert fam["cosmetic_preserves_reference_and_geometry"] is True
    assert fam["composed_matches_physical_outcome"] is True
    assert fam["all_visually_answerable"] is True
    assert "does not infer internal model cognition" in fam["cognition_disclaimer"]


def test_pacer_proof_constrained_reduction_preserves_interaction_proof(tmp_path: Path) -> None:
    # Enriched composed world has non-essential distractor components that can be reduced while preserving InteractionProof
    w, q = generate_composed_wrench_and_extract(seed=50007, wrench_blocked=True)
    w_enriched = enrich_structural_diversity(w, 7)
    # Pick a mock mode that fails on blocked (No) world: always_yes predicts Yes while truth is No
    red = run_proof_constrained_reduction(
        world=w_enriched,
        question=q,
        adapter=MockVisionAdapter(mode="always_yes"),
        work_dir=tmp_path / "pacer_red",
        repeats=2,
    )
    assert red["reduced"] is True
    assert red["interaction_preservation_required"] is True
    assert red["reduced_complexity"] < red["original_complexity"]
    assert red["minimality_scope"] == "LOCAL_MINIMALITY_RELATIVE_TO_EXPLORED_OPERATORS"


def test_pacer_adaptive_search_matched_budget_and_isolated_confirmation() -> None:
    res = run_pacer_adaptive_search(budget=12)
    assert res["evidence_tier"] == "DETERMINISTIC_FIXTURE_ALGORITHM_VALIDATION"
    assert res["discovery_confirmation_isolated"] is True
    for k in ("uniform_random", "static_physical_boundary", "pacer_adaptive"):
        assert res["strategies"][k]["attempted_requests"] == 12
    assert res["strategies"]["pacer_adaptive"]["unique_scene_dnas"] >= 3


def test_pacer_failure_certificate_rejects_forged_label_and_swapped_evidence_even_if_rehashed() -> None:
    cert = export_pacer_failure_certificate(template="battery_bay", seed=42, base_margin_mm=6.0)
    ok = verify_pacer_failure_certificate(cert)
    assert ok["verified"] is True

    # Adversarial attack 1: forge physical decision in intervention_family AND recompute certificate_sha256
    forged_label = copy.deepcopy(cert)
    forged_label["intervention_family"]["members"][0]["decision"] = "BLOCKED"
    forged_label = _rehash(forged_label)
    v1 = verify_pacer_failure_certificate(forged_label)
    assert v1["hash_integrity_ok"] is True
    assert v1["verified"] is False

    # Adversarial attack 2: swap response task_id AND recompute certificate_sha256
    swapped = copy.deepcopy(cert)
    swapped["provenance_links"]["response_record"]["task_id"] = "pub-swapped-999999"
    swapped = _rehash(swapped)
    v2 = verify_pacer_failure_certificate(swapped)
    assert v2["hash_integrity_ok"] is True
    assert v2["provenance_integrity_ok"] is False
    assert v2["verified"] is False


def test_pacer_api_endpoints() -> None:
    client = TestClient(app)
    r = client.post("/v1/twin/pacer/demo?template=battery_bay&seed=42")
    assert r.status_code == 200
    body = r.json()
    assert body["independent_verification"]["verified"] is True
    rv = client.post("/v1/twin/pacer/certificate/verify", json=body["certificate"])
    assert rv.status_code == 200
    assert rv.json()["verified"] is True
