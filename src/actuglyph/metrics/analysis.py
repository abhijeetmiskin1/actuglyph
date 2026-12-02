"""Statistical benchmark metrics, family-clustered bootstrap CIs, and Markdown report generator."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Tuple

from actuglyph.domain import DatasetManifest, EvaluationRecord, PrivateTaskRecord, TaskFamily


def _family_bootstrap_ci(family_scores: List[float], n_boot: int = 500, seed: int = 12345) -> Tuple[float, float]:
    if not family_scores:
        return (0.0, 0.0)
    if len(family_scores) == 1:
        return (round(family_scores[0], 4), round(family_scores[0], 4))
    rng = random.Random(seed)
    n = len(family_scores)
    means = sorted(sum(family_scores[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return (round(means[int(0.025 * n_boot)], 4), round(means[int(0.975 * n_boot)], 4))


def compute_evaluation_metrics(dataset_dir: Path, evaluation_jsonl: Path) -> Dict[str, Any]:
    dataset_dir = Path(dataset_dir)
    manifest = DatasetManifest(**json.loads((dataset_dir / "manifest.json").read_text(encoding="utf-8")))
    priv_map = {
        rec.task_id: rec
        for rec in (
            PrivateTaskRecord(**json.loads(line))
            for line in (dataset_dir / "private" / "tasks.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    families = [
        TaskFamily(**json.loads(line))
        for line in (dataset_dir / "private" / "families.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    evals = [
        EvaluationRecord(**json.loads(line))
        for line in Path(evaluation_jsonl).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    if not evals:
        return {"total_requests": 0, "contains_mock": False, "error": "No evaluation records found"}

    by_task = {e.task_id: e for e in evals if e.control_mode == "standard"}
    std_evals = list(by_task.values())
    n = len(std_evals)
    correct = sum(1 for e in std_evals if e.is_correct)
    parse_errs = sum(1 for e in std_evals if e.parse_error)
    trans_errs = sum(1 for e in std_evals if e.transport_error)
    valid_n = sum(1 for e in std_evals if not e.parse_error and not e.transport_error)

    mech_totals: Dict[str, int] = {}
    mech_correct: Dict[str, int] = {}
    for e in std_evals:
        priv = priv_map.get(e.task_id)
        mech = priv.world.mechanism.value if priv and priv.world else "unknown"
        mech_totals[mech] = mech_totals.get(mech, 0) + 1
        if e.is_correct:
            mech_correct[mech] = mech_correct.get(mech, 0) + 1

    pms_num = pms_den = raw_flip_num = 0
    app_num = app_den = raw_inv_num = 0
    comp_fam_num = comp_fam_den = 0
    fam_accs: List[float] = []

    for fam in families:
        members = [by_task[tid] for tid in fam.member_task_ids if tid in by_task]
        if len(members) == len(fam.member_task_ids) and members:
            comp_fam_den += 1
            fam_accs.append(sum(1 for m in members if m.is_correct) / len(members))
            if all(m.is_correct for m in members):
                comp_fam_num += 1

        for t_a, t_b in fam.physical_flip_pairs:
            if t_a in by_task and t_b in by_task:
                pms_den += 1
                ea, eb = by_task[t_a], by_task[t_b]
                if ea.is_correct and eb.is_correct:
                    pms_num += 1
                if ea.parsed_answer is not None and eb.parsed_answer is not None and ea.parsed_answer != eb.parsed_answer:
                    raw_flip_num += 1

        for t_a, t_b in fam.appearance_invariant_pairs:
            if t_a in by_task and t_b in by_task:
                app_den += 1
                ea, eb = by_task[t_a], by_task[t_b]
                if ea.is_correct and eb.is_correct:
                    app_num += 1
                if ea.parsed_answer is not None and eb.parsed_answer is not None and ea.parsed_answer == eb.parsed_answer:
                    raw_inv_num += 1

    ci_lo, ci_hi = _family_bootstrap_ci(fam_accs)
    contains_mock = any(e.is_mock for e in evals)

    return {
        "dataset_id": manifest.dataset_id,
        "manifest_sha256": manifest.manifest_sha256,
        "model_ids": sorted({e.model_id for e in evals}),
        "contains_mock": contains_mock,
        "warning": "OFFLINE MOCK TEST DATA — DO NOT PUBLISH AS RESEARCH RESULTS" if contains_mock else "",
        "total_requests": len(evals),
        "standard_n": n,
        "valid_responses_n": valid_n,
        "overall_accuracy": round(correct / n, 4) if n else 0.0,
        "accuracy_among_valid": round(correct / valid_n, 4) if valid_n else 0.0,
        "family_bootstrap_ci_95": [ci_lo, ci_hi],
        "physical_mutation_pair_accuracy": round(pms_num / pms_den, 4) if pms_den else 0.0,
        "physical_mutation_pairs_n": pms_den,
        "raw_flip_rate": round(raw_flip_num / pms_den, 4) if pms_den else 0.0,
        "appearance_pair_accuracy": round(app_num / app_den, 4) if app_den else 0.0,
        "appearance_pairs_n": app_den,
        "raw_invariance_rate": round(raw_inv_num / app_den, 4) if app_den else 0.0,
        "complete_family_accuracy": round(comp_fam_num / comp_fam_den, 4) if comp_fam_den else 0.0,
        "complete_families_n": comp_fam_den,
        "per_mechanism_accuracy": {
            m: {"correct": mech_correct.get(m, 0), "n": t, "accuracy": round(mech_correct.get(m, 0) / t, 4)}
            for m, t in sorted(mech_totals.items())
        },
        "parse_errors": parse_errs,
        "transport_errors": trans_errs,
        "validation_acceptance_rate": round(manifest.accepted_tasks / manifest.total_candidates, 4) if manifest.total_candidates else 0.0,
    }


def generate_markdown_report(run_dir: Path, out_md: Path) -> str:
    run_dir = Path(run_dir)
    manifest = DatasetManifest(**json.loads((run_dir / "manifest.json").read_text(encoding="utf-8")))
    lines = [
        f"# ActuGlyph Run Report — `{manifest.dataset_id}`",
        "",
        f"- **Generator version:** `{manifest.generator_version}`",
        f"- **Master seed:** `{manifest.master_seed}`",
        f"- **Manifest SHA-256:** `{manifest.manifest_sha256}`",
        f"- **Accepted tasks:** {manifest.accepted_tasks} / {manifest.total_candidates} candidates (rejected: {manifest.rejected_tasks})",
        f"- **Verified families:** {len(manifest.family_ids)}",
        f"- **Unique structural signatures:** {manifest.unique_structural_signatures}",
        f"- **Reasoning mechanisms:** {json.dumps(manifest.mechanism_counts, sort_keys=True)}",
        "",
    ]

    eval_path = run_dir / "evaluation.jsonl"
    if eval_path.exists():
        metrics = compute_evaluation_metrics(run_dir, eval_path)
        if metrics.get("contains_mock"):
            lines.append("> **WARNING:** Evaluation records below come from an offline `mock` test adapter and are NOT real model research results.")
            lines.append("")
        lines.extend(
            [
                "## Evaluation Summary",
                "",
                f"- **Models:** {', '.join(metrics.get('model_ids', []))}",
                f"- **Overall accuracy:** {metrics['overall_accuracy']:.1%} (N={metrics['standard_n']}, 95% CI: {metrics['family_bootstrap_ci_95']})",
                f"- **Physical Mutation Pair Accuracy (PMS):** {metrics['physical_mutation_pair_accuracy']:.1%} (pairs={metrics['physical_mutation_pairs_n']}, raw flip={metrics['raw_flip_rate']:.1%})",
                f"- **Appearance Pair Accuracy:** {metrics['appearance_pair_accuracy']:.1%} (pairs={metrics['appearance_pairs_n']}, raw inv={metrics['raw_invariance_rate']:.1%})",
                f"- **Complete-Family Accuracy:** {metrics['complete_family_accuracy']:.1%} (families={metrics['complete_families_n']})",
                f"- **Parse / Transport Errors:** {metrics['parse_errors']} / {metrics['transport_errors']}",
            ]
        )
    else:
        lines.append("## Evaluation Summary\n\nNo `evaluation.jsonl` recorded in this run directory.")

    text = "\n".join(lines) + "\n"
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(text, encoding="utf-8")
    return text
