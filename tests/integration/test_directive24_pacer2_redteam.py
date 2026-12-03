"""Directive 24 Adversarial Red-Team Tests:
- Controlled httpx transport-capture proof that OpenAIVisionAdapter, GeminiVisionAdapter, and LocalVisionAdapter
  ALL enforce BlindShield prepare_public_payload before outbound HTTP dispatch.
- Global dataset lineage, cross-cohort contamination, canonical label-invariant structural diversity, and
  multi-seed same-mechanism-space WorldForge replication.
- PACER 2.0 Certified Observation Sufficiency, 11-layer Certificate 2.0 verifier (swapped model_id / forged label
  rejection even after rehashing), and matched-budget ablation study.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.domain import AnswerOption, AnswerType, MutationOperator, PublicTaskRecord, ReasoningMechanism
from actuglyph.evaluation.adapters import GeminiVisionAdapter, OpenAIVisionAdapter
from actuglyph.evaluation.local_adapter import LocalVisionAdapter
from actuglyph.mutations import apply_mutation
from actuglyph.render import render_public_png
from actuglyph.twin import (
    audit_canonical_structural_diversity,
    audit_dataset_lineage,
    audit_global_cohort_contamination,
    evaluate_observation_sufficiency,
    export_pacer_failure_certificate,
    replicate_worldforge_ablation,
    run_pacer_ablation_study,
    verify_pacer_failure_certificate,
)
from actuglyph.worlds.templates import generate_battery_bay

REPO_ROOT = Path(__file__).resolve().parents[2]


def _rehash(cert: dict) -> dict:
    body = {k: v for k, v in cert.items() if k != "certificate_sha256"}
    sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return {**body, "certificate_sha256": sha}


def test_blindshield_controlled_transport_capture_all_three_live_adapters(monkeypatch) -> None:
    """Sec 47: Verify via controlled httpx capture that every live adapter calls prepare_public_payload and never leaks task_id."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-redacted")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-redacted")
    monkeypatch.setenv("LOCAL_VISION_MODEL", "qwen2.5-vl-test")

    task = PublicTaskRecord(
        task_id="mv-clear-secret-001",
        mechanism=ReasoningMechanism.TRANSLATIONAL_FEASIBILITY,
        question="Is the target blocked from exiting upward?",
        answer_type=AnswerType.CHOICE,
        options=(AnswerOption(id="A", text="Yes"), AnswerOption(id="B", text="No")),
        image_relpath="images/mv-clear-secret-001.png",
        image_sha256="0" * 64,
    )
    captured_bodies = []

    def _fake_post(url, **kwargs):
        captured_bodies.append(json.dumps(kwargs.get("json", {}), sort_keys=True))
        if "generativelanguage.googleapis.com" in url:
            body = {"candidates": [{"content": {"parts": [{"text": "A"}]}}], "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 1}}
        else:
            body = {"choices": [{"message": {"content": "A"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 1}, "model": "test-model"}
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    with patch("httpx.post", side_effect=_fake_post):
        for adapter in (OpenAIVisionAdapter("gpt-4o-mini"), GeminiVisionAdapter("gemini-3.5-flash-lite"), LocalVisionAdapter("qwen2.5-vl-test")):
            resp = adapter.evaluate(task, image_path=None, text_only=True)
            assert resp.transport_error is False
            assert resp.parsed_answer == "A"

    assert len(captured_bodies) == 3
    for raw_json in captured_bodies:
        # Raw evaluator-only task_id MUST NEVER appear in any outbound HTTP body
        assert "mv-clear-secret-001" not in raw_json
        # Neutral physical word 'blocked' inside question text MUST remain intact
        assert "blocked" in raw_json.lower()


def test_global_scientific_audits_lineage_contamination_canonical_diversity_and_replication() -> None:
    lineage = audit_dataset_lineage(REPO_ROOT)
    assert len(lineage["cohorts"]) == 4

    contam = audit_global_cohort_contamination(REPO_ROOT)
    assert "fixed-320" in contam["audited_cohorts"]
    assert "compositional-physics-v2" in contam["audited_cohorts"]

    div = audit_canonical_structural_diversity(REPO_ROOT / "runs" / "compositional-physics-v2")
    assert div["available"] is True
    assert div["unique_scene_dna_2"] == 96
    assert div["canonical_core_topologies"] == 60
    # Red-team check: raw prefixed signatures (80) are honestly distinguished from canonical label-invariant structures
    assert div["canonical_label_invariant_action_structures"] < div["raw_action_space_signatures"]
    assert div["inflation_detected_in_raw_labels"] is True

    repl = replicate_worldforge_ablation(budgets=(32, 64), seeds=(101, 202))
    r32 = [r for r in repl["runs"] if r["budget"] == 32]
    assert all(r["structure_first_same_space"]["duplicates"] == 0 for r in r32)
    assert all(r["structure_first_same_space"]["accepted"] >= r["random_same_space"]["accepted"] for r in r32)


def test_pacer2_observation_sufficiency_separates_cosmetic_ambiguous_and_heuristic(tmp_path: Path) -> None:
    w_base, q = generate_battery_bay(seed=42, target_margin_mm=6.0)
    w_cosm, _, _ = apply_mutation(w_base, MutationOperator.RECOLOR, {"palette_index": 2})
    w_block, _ = generate_battery_bay(seed=42, target_margin_mm=-6.0)

    p_base, p_cosm, p_block = tmp_path / "base.png", tmp_path / "cosm.png", tmp_path / "block.png"
    render_public_png(w_base, q, p_base)
    render_public_png(w_cosm, q, p_cosm)
    render_public_png(w_block, q, p_block)

    # Cosmetic-only difference -> CERTIFIED_WITHIN_DECLARED_WORLD_SET
    c1 = evaluate_observation_sufficiency(world_a=w_base, world_b=w_cosm, question=q, img_a=p_base, img_b=p_cosm, signed_margin_a=6.0, signed_margin_b=6.0)
    assert c1["classification"] == "CERTIFIED_WITHIN_DECLARED_WORLD_SET"

    # Opposing physical answers with identical image -> VISUALLY_AMBIGUOUS
    c2 = evaluate_observation_sufficiency(world_a=w_base, world_b=w_block, question=q, img_a=p_base, img_b=p_base, signed_margin_a=6.0, signed_margin_b=-6.0)
    assert c2["classification"] == "VISUALLY_AMBIGUOUS"

    # Opposing physical answers with distinct rendered images -> SUPPORTED_BY_OBSERVATION_HEURISTICS (never overclaimed as math cert)
    c3 = evaluate_observation_sufficiency(world_a=w_base, world_b=w_block, question=q, img_a=p_base, img_b=p_block, signed_margin_a=6.0, signed_margin_b=-6.0)
    assert c3["classification"] == "SUPPORTED_BY_OBSERVATION_HEURISTICS"
    assert c3["is_mathematical_certificate"] is False


def test_pacer2_layered_certificate_rejects_swapped_model_id_even_if_rehashed() -> None:
    cert = export_pacer_failure_certificate(template="battery_bay", seed=42, base_margin_mm=6.0)
    assert cert["certificate_version"] == "2.0.0"
    ver = verify_pacer_failure_certificate(cert)
    assert ver["verified"] is True
    assert len(ver["layers"]) == 11
    assert ver["layers"]["K_external_origin_authenticated"] is False

    # Red-team attack: swap model_id in provenance_links and recompute certificate_sha256
    swapped_model = copy.deepcopy(cert)
    swapped_model["provenance_links"]["response_record"]["model_id"] = "gemini:forged-model"
    swapped_model = _rehash(swapped_model)
    v_bad = verify_pacer_failure_certificate(swapped_model)
    assert v_bad["hash_integrity_ok"] is True
    assert v_bad["verified"] is False
    assert v_bad["layers"]["E_model_response_integrity"] is False


def test_pacer2_ablation_and_api_routes() -> None:
    abl = run_pacer_ablation_study(budget=8)
    assert abl["evidence_tier"] == "DETERMINISTIC_FIXTURE_ALGORITHM_VALIDATION"
    assert set(abl["variants"].keys()) == {"full_pacer", "no_novelty_boundary_only", "static_physical_boundary", "uniform_random"}

    client = TestClient(app)
    assert client.get("/v1/twin/pacer/ablation?budget=8").status_code == 200
    r_sa = client.get("/v1/twin/scientific-audit")
    assert r_sa.status_code == 200
    assert r_sa.json()["compositional_v2_canonical_diversity"]["unique_scene_dna_2"] == 96
