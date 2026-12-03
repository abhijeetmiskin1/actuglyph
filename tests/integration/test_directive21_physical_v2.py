"""Directive 21 tests: Constraint Intervention Graph, Proof Delta, Adaptive 2D Refinement, Evidence Graph & 3-Window Crash Recovery 2.0."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from actuglyph.api.app import app
from actuglyph.domain import MutationOperator
from actuglyph.mutations import apply_mutation
from actuglyph.twin import (
    build_evidence_graph,
    compute_constraint_intervention_graph,
    compute_proof_delta,
    create_research_campaign,
    refine_2d_boundary_adaptive,
    validate_campaign_integrity,
)
from actuglyph.worlds import TEMPLATE_REGISTRY

client = TestClient(app)


def test_d21_constraint_intervention_graph_and_proof_delta():
    """Sec 22 & 23: Intervention graph classifies single + interacting pairs; Proof Delta separates cosmetic vs physical changes."""
    ig = compute_constraint_intervention_graph("battery_bay", seed=42, target_margin_mm=-6.0)
    assert ig["root"]["decision"] != "FEASIBLE"
    by_id = {n["node_id"]: n for n in ig["nodes"]}
    assert by_id["cosmetic_recolor"]["classification"] == "INEFFECTIVE_INTERVENTION"
    assert "full_open_10mm" in ig["sufficient_single_interventions"]
    assert ig["interacting_pair_sufficient"] is True

    w_base, _ = TEMPLATE_REGISTRY["battery_bay"](42, target_margin_mm=6.0)
    w_recol, _, _ = apply_mutation(w_base, MutationOperator.RECOLOR, {"palette_index": 2})
    w_blocked, _ = TEMPLATE_REGISTRY["battery_bay"](42, target_margin_mm=-6.0)

    d_cos = compute_proof_delta(w_base, w_recol)
    assert d_cos["cosmetic_preserves_proof"] is True and d_cos["decision_flipped"] is False

    d_phys = compute_proof_delta(w_base, w_blocked)
    assert d_phys["cosmetic_preserves_proof"] is False and d_phys["decision_flipped"] is True


def test_d21_adaptive_2d_refinement_and_verified_evidence_graph():
    """Sec 24 & 38: Adaptive 2D refinement subdivides transition cells within sample cap; Evidence Graph has zero broken links."""
    rf = refine_2d_boundary_adaptive("battery_bay", seed=42, max_samples=25)
    assert rf["coarse_samples"] == 9
    assert rf["adaptive_refinement_samples"] > 0
    assert rf["total_samples_evaluated"] <= 25
    assert rf["refined_transition_cells"] >= 1
    assert rf["empirical_model_boundary"] == "NOT_EVALUATED"

    repo_root = Path(__file__).resolve().parents[2]
    eg = build_evidence_graph(repo_root)
    assert eg["all_links_resolved"] is True
    assert eg["broken_references"] == []
    assert eg["node_count"] >= 7


def test_d21_crash_recovery_three_windows(tmp_path: Path):
    """Sec 30: Verify OS hard crashes (os._exit(9)) across before-reserve, after-reserve, and after-outcome windows."""
    camp = create_research_campaign(tmp_path, "Crash2.0", "3-window crash audit", request_budget=4)
    cid = camp["campaign_id"]

    # Window 1: Crash BEFORE reservation -> budget untouched (4)
    p1 = subprocess.Popen([sys.executable, "-c", "import os; os._exit(9)"])
    assert p1.wait(timeout=10) == 9
    c1 = json.loads((tmp_path / f"{cid}.json").read_text(encoding="utf-8"))
    assert validate_campaign_integrity(c1)["valid"] is True and c1["usage"]["remaining_budget"] == 4

    # Window 2: Crash AFTER reservation, BEFORE dispatch -> budget conserved (3)
    w2_code = (
        "import os, sys; from pathlib import Path; from actuglyph.twin import reserve_campaign_budget\n"
        "reserve_campaign_budget(Path(sys.argv[1]), sys.argv[2], 1, 'w2-key', 'p2')\n"
        "os._exit(9)\n"
    )
    assert subprocess.Popen([sys.executable, "-c", w2_code, str(tmp_path), cid]).wait(timeout=10) == 9
    c2 = json.loads((tmp_path / f"{cid}.json").read_text(encoding="utf-8"))
    assert validate_campaign_integrity(c2)["valid"] is True and c2["usage"]["remaining_budget"] == 3

    # Window 3: Crash AFTER recording dispatch outcome -> outcome durable & budget still 3
    w3_code = (
        "import os, sys; from pathlib import Path; from actuglyph.twin import record_dispatch_outcome\n"
        "record_dispatch_outcome(Path(sys.argv[1]), sys.argv[2], 'w2-key', 'AMBIGUOUS_TIMEOUT')\n"
        "os._exit(9)\n"
    )
    assert subprocess.Popen([sys.executable, "-c", w3_code, str(tmp_path), cid]).wait(timeout=10) == 9
    c3 = json.loads((tmp_path / f"{cid}.json").read_text(encoding="utf-8"))
    assert validate_campaign_integrity(c3)["valid"] is True
    assert c3["usage"]["remaining_budget"] == 3
    assert c3["usage"]["dispatch_outcomes"]["w2-key"]["outcome"] == "AMBIGUOUS_TIMEOUT"


def test_d21_api_routes_and_twinlab_ui_wiring():
    """API & TwinLab UI wiring verification for Intervention Graph, Proof Delta, Adaptive 2D, and Evidence Graph."""
    assert client.post("/v1/twin/interventions/graph", json={"template": "battery_bay", "seed": 42, "target_margin_mm": -6.0}).status_code == 200
    assert client.post("/v1/twin/proof-delta", json={"template": "battery_bay", "seed": 42, "margin_a_mm": 6.0, "margin_b_mm": -6.0}).status_code == 200
    assert client.post("/v1/twin/boundary/refine-2d", json={"template": "battery_bay", "seed": 42, "max_samples": 20}).status_code == 200
    assert client.get("/v1/twin/evidence/graph").json()["all_links_resolved"] is True

    ui_js = (Path(__file__).resolve().parents[2] / "web" / "js" / "twin" / "twinlab.js").read_text(encoding="utf-8")
    for ep in ("/v1/twin/interventions/graph", "/v1/twin/boundary/refine-2d", "/v1/twin/evidence/graph"):
        assert ep in ui_js
