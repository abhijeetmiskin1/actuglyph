"""Shared test configuration for ActuGlyph.

Background
----------
A set of integration/research tests deliberately exercise **pre-generated benchmark cohorts**
that live under `runs/`. That directory is gitignored: the cohorts are large and are shipped as
*manifests + generator seeds* rather than as committed data (see
`docs/evaluation/REPRODUCIBILITY.md`). A fresh clone or a CI checkout therefore has an empty
`runs/`, and those tests cannot meaningfully run.

Policy
------
When **none** of the known cohort directories exist, we skip exactly the cohort-dependent tests
and run everything else. The skip is explicit and honest: pytest reports these as `skipped`,
never as `passed`. On the owner's machine (cohorts present) they run normally.

This keeps CI green for the right reason — every test that *can* run does run — instead of failing
on data that was intentionally not committed.
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = REPO_ROOT / "runs"

# Any of these present means the owner's pre-generated cohorts are available.
KNOWN_COHORTS = (
    "smoke",
    "pilot",
    "fixed-320",
    "structural-generalization",
    "compositional-physics-v1",
    "compositional-physics-v2",
    "compositional-physics-v3-clean",
    "compositional-physics-v3.1-debiased",
)

# Tests that require the pre-generated cohorts to exercise real endpoints/artifacts.
# Kept as node-id prefixes; a test here runs whenever any known cohort is present.
COHORT_DEPENDENT = (
    "tests/integration/test_directive16_hardening.py::test_n12_evidence_backed_intelligence_atlas",
    "tests/integration/test_directive21_physical_v2.py::test_d21_adaptive_2d_refinement_and_verified_evidence_graph",
    "tests/integration/test_directive21_physical_v2.py::test_d21_api_routes_and_twinlab_ui_wiring",
    "tests/integration/test_directive22_scientific_reconstruction.py::test_d22_historical_human_audit_forensics",
    "tests/integration/test_directive22_scientific_reconstruction.py::test_d22_compositional_benchmark_and_evidence_graph_2_0",
    "tests/integration/test_directive23_structure_first_and_motionspace.py::test_evidence_graph_v3_and_swapped_provenance_rejection",
    "tests/integration/test_directive23_structure_first_and_motionspace.py::test_strict_acceptance_scopes_enforce_nonzero_on_blocked_full_declared",
    "tests/integration/test_directive24_pacer2_redteam.py::test_global_scientific_audits_lineage_contamination_canonical_diversity_and_replication",
    "tests/integration/test_directive24_pacer2_redteam.py::test_pacer2_ablation_and_api_routes",
    "tests/integration/test_directive25_pacer21_validation.py::test_overlap_48_forensics_behavioral_diversity_and_calibration",
    "tests/integration/test_discovery_intelligence.py::test_discovery_campaign_lifecycle_fingerprints_synthesis_and_isolation",
    "tests/integration/test_rc10_full_project_hardening.py::test_blindshield_enforced_in_run_evaluation",
    "tests/integration/test_rc10_full_project_hardening.py::test_rc10_twin_api_routes",
    "tests/integration/test_rc10_full_project_hardening.py::test_rc10_cli_subcommands",
    "tests/integration/test_research_studio_pro.py::test_studio_real_data_endpoints_and_isolation",
    "tests/test_future_tech.py::test_rlhf_dpo_preference_pairs_export_from_v31_debiased",
    "tests/test_hackathon_winning_features.py::test_beat_the_ai_challenge_serves_real_archived_cases",
    "tests/test_hackathon_winning_features.py::test_v31_debiased_cohort_eliminates_option_shortcut",
    "tests/test_hackathon_winning_features.py::test_hf_eval_jsonl_export_is_blindshield_clean",
    "tests/test_shortcut_audit_and_ir.py::test_cohorts_shortcut_resistance_and_real_shortcut_detection",
    "tests/test_shortcut_audit_and_ir.py::test_shortcut_audit_api_endpoints",
    "tests/test_studio_usability_and_renderer_v25.py::test_pacer_studio_and_evidence_api_end_to_end",
)


def _cohorts_present() -> bool:
    return any((RUNS_DIR / name).is_dir() for name in KNOWN_COHORTS)


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    if _cohorts_present():
        return
    if any(item.nodeid.startswith(prefix) for prefix in COHORT_DEPENDENT):
        pytest.skip(
            "pre-generated cohorts absent (runs/ is gitignored; regenerate via "
            "docs/evaluation/REPRODUCIBILITY.md)"
        )