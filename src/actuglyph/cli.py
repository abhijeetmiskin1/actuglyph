"""ActuGlyph command-line interface."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from actuglyph import __version__
from actuglyph.curriculum import generate_targeted_curriculum
from actuglyph.datasets import (
    build_advanced_benchmark_suite,
    build_structural_generalization_cohort,
    export_blind_human_audit,
    export_organizer_jsonl,
    generate_dataset,
    reproduce_dataset,
    verify_dataset,
)
from actuglyph.diagnostics import reduce_counterexample, run_faulttrace_probes
from actuglyph.domain import (
    DatasetSplit,
    PrivateTaskRecord,
    PublicTaskRecord,
    QuestionContract,
    ReasoningMechanism,
    to_jsonable,
)
from actuglyph.evaluation import create_adapter, run_evaluation
from actuglyph.metrics import audit_structural_diversity, compute_evaluation_metrics, generate_markdown_report
from actuglyph.mutations import build_intervention_iq_case, build_nonmonotonic_blocker_atlas, build_opening_width_atlas
from actuglyph.worlds import build_viewquest_case


def cmd_doctor(_args: argparse.Namespace) -> int:
    from actuglyph.evaluation import load_dotenv_if_present

    loaded = load_dotenv_if_present()
    deps = {}
    for mod in ("pydantic", "numpy", "shapely", "PIL", "fastapi", "uvicorn", "httpx"):
        try:
            m = __import__(mod)
            deps[mod] = getattr(m, "__version__", "installed")
        except ImportError:
            deps[mod] = "MISSING"

    providers = {
        "OPENAI_API_KEY": "configured" if os.getenv("OPENAI_API_KEY") else "not_configured",
        "GEMINI_API_KEY": "configured" if os.getenv("GEMINI_API_KEY") else "not_configured",
        "ANTHROPIC_API_KEY": "configured" if os.getenv("ANTHROPIC_API_KEY") else "not_configured",
        "LOCAL_VISION_MODEL": os.getenv("LOCAL_VISION_MODEL") or os.getenv("OLLAMA_VISION_MODEL") or "not_configured",
        "LOCAL_VISION_BASE_URL": os.getenv("LOCAL_VISION_BASE_URL") or "default",
    }
    report = {
        "actuglyph_version": __version__,
        "python": sys.version.split()[0],
        "env_keys_loaded": len(loaded),
        "dependencies": deps,
        "model_providers": providers,
        "offline_factory_ready": all(v != "MISSING" for v in deps.values()),
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["offline_factory_ready"] else 1


def cmd_generate(args: argparse.Namespace) -> int:
    split = DatasetSplit(args.split)
    templates = tuple(t.strip() for t in args.templates.split(",") if t.strip()) if args.templates else (
        "battery_bay",
        "tool_station",
        "motor_cradle",
        "service_assembly",
    )
    manifest = generate_dataset(
        out_dir=Path(args.out),
        master_seed=args.seed,
        num_families=args.families,
        templates=templates,
        split=split,
    )
    print(
        json.dumps(
            {
                "dataset_id": manifest.dataset_id,
                "accepted_tasks": manifest.accepted_tasks,
                "rejected_tasks": manifest.rejected_tasks,
                "families": len(manifest.family_ids),
                "unique_structural_signatures": manifest.unique_structural_signatures,
                "mechanisms": manifest.mechanism_counts,
                "manifest_sha256": manifest.manifest_sha256,
                "out": str(args.out),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if manifest.accepted_tasks > 0 else 1


def cmd_verify(args: argparse.Namespace) -> int:
    rep = verify_dataset(Path(args.dataset))
    print(json.dumps({"passed": rep.passed, "checked_tasks": rep.checked_tasks, "checked_certificates": rep.checked_certificates, "errors": list(rep.errors)}, indent=2, sort_keys=True))
    return 0 if rep.passed else 1


def cmd_reproduce(args: argparse.Namespace) -> int:
    ok, msg = reproduce_dataset(Path(args.manifest), Path(args.out))
    print(json.dumps({"reproduced": ok, "message": msg, "out": str(args.out)}, indent=2, sort_keys=True))
    return 0 if ok else 1


def cmd_boundary_atlas(args: argparse.Namespace) -> int:
    res = build_opening_width_atlas(seed=args.seed, out_dir=Path(args.out))
    nonmono = build_nonmonotonic_blocker_atlas(seed=args.seed)
    summary = {
        "opening_width_certificate": res["certificate"],
        "sweep_tasks_count": len(res["sweep_tasks"]),
        "nonmonotonic_blocker_intervals": list(nonmono.reference_intervals),
        "out": str(args.out),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


def cmd_intervention_iq(args: argparse.Namespace) -> int:
    res = build_intervention_iq_case(seed=args.seed, out_dir=Path(args.out), allow_tie=args.allow_tie)
    print(json.dumps(res, indent=2, sort_keys=True))
    return 0


def cmd_viewquest(args: argparse.Namespace) -> int:
    bundle = build_viewquest_case(out_dir=Path(args.out), seed=args.seed)
    print(
        json.dumps(
            {
                "initial_image_identical": bundle.initial_image_identical,
                "initial_sha256": bundle.initial_sha256,
                "optimal_resolving_view": bundle.optimal_resolving_view,
                "optimal_view_cost": bundle.optimal_view_cost,
                "views": bundle.views,
                "out": str(args.out),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if bundle.initial_image_identical else 1


def cmd_evaluate(args: argparse.Namespace) -> int:
    adapter = create_adapter(args.adapter)
    ok_cfg, msg_cfg = adapter.validate_configuration()
    if not ok_cfg:
        print(json.dumps({"status": "unconfigured", "adapter": args.adapter, "message": msg_cfg}, indent=2))
        return 2
    ok_vis, msg_vis = adapter.check_vision_support()
    if not ok_vis:
        print(json.dumps({"status": "unsupported_vision", "adapter": args.adapter, "message": msg_vis}, indent=2))
        return 2

    out_jsonl = Path(args.out) if args.out else Path(args.dataset) / "evaluation.jsonl"
    records = run_evaluation(
        dataset_dir=Path(args.dataset),
        adapter=adapter,
        out_jsonl=out_jsonl,
        budget_requests=args.budget_requests,
        max_spend_usd=args.max_spend_usd,
        control_mode=args.control_mode,
        trial_id=args.trial_id,
    )
    metrics = compute_evaluation_metrics(Path(args.dataset), out_jsonl)
    print(json.dumps({"records_written": len(records), "out": str(out_jsonl), "metrics": metrics}, indent=2, sort_keys=True))
    return 0


def cmd_diagnose(args: argparse.Namespace) -> int:
    eval_path = Path(args.evaluation)
    dataset_dir = Path(args.dataset) if args.dataset else eval_path.parent
    adapter = create_adapter(args.adapter)
    ok_cfg, msg_cfg = adapter.validate_configuration()
    if not ok_cfg:
        print(json.dumps({"status": "unconfigured", "message": msg_cfg}, indent=2))
        return 2

    evals = [json.loads(line) for line in eval_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    failed = [e for e in evals if not e.get("is_correct") and not e.get("transport_error")]
    if not failed:
        print(json.dumps({"status": "no_failures_observed", "checked_records": len(evals)}, indent=2))
        return 0

    pub_map = {r["task_id"]: PublicTaskRecord(**r) for r in (json.loads(l) for l in (dataset_dir / "public" / "tasks.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    priv_map = {r["task_id"]: PrivateTaskRecord(**r) for r in (json.loads(l) for l in (dataset_dir / "private" / "tasks.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}

    tid = failed[0]["task_id"]
    pub, priv = pub_map[tid], priv_map[tid]
    assert priv.world is not None
    q = QuestionContract(
        question_id=f"diag-{tid}",
        mechanism=pub.mechanism,
        prompt_text=pub.question,
        answer_type=pub.answer_type,
        options=pub.options,
        required_evidence_ids=tuple(c.id for c in priv.world.components if c.role in ("target", "tool", "bracket"))[:3],
    )
    _, cf_rec = reduce_counterexample(priv.world, q, pub, priv.reference_answer, adapter, dataset_dir / "diagnostics" / tid, max_requests=max(6, args.max_requests // 2))
    ft_rec = run_faulttrace_probes(priv.world, pub, dataset_dir / "public" / pub.image_relpath, priv.reference_answer, adapter, max_requests=max(4, args.max_requests // 2))
    out_path = dataset_dir / "diagnostics" / f"{tid}_report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"counterforge": to_jsonable(cf_rec), "faulttrace": to_jsonable(ft_rec)}
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def cmd_curriculum(args: argparse.Namespace) -> int:
    rec = generate_targeted_curriculum(args.source_task_id, ReasoningMechanism(args.mechanism), args.weakness, Path(args.out), seed=args.seed, num_families=args.families)
    print(json.dumps(to_jsonable(rec), indent=2, sort_keys=True))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    text = generate_markdown_report(Path(args.run), Path(args.out))
    print(f"Wrote report to {args.out} ({len(text)} chars)")
    return 0


def cmd_export_organizer(args: argparse.Namespace) -> int:
    count = export_organizer_jsonl(Path(args.dataset), Path(args.out), include_private_answers=args.include_private)
    print(json.dumps({"exported_tasks": count, "out": str(args.out)}, indent=2))
    return 0


def cmd_export_human_audit(args: argparse.Namespace) -> int:
    count = export_blind_human_audit(Path(args.dataset), Path(args.out), max_items=args.max_items)
    print(json.dumps({"exported_blind_items": count, "out": str(args.out)}, indent=2))
    return 0


def cmd_advanced_suite(args: argparse.Namespace) -> int:
    manifest = build_advanced_benchmark_suite(Path(args.out), master_seed=args.seed)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


def cmd_structural_generalization(args: argparse.Namespace) -> int:
    report = build_structural_generalization_cohort(Path(args.out), master_seed=args.seed)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


def cmd_diversity_audit(args: argparse.Namespace) -> int:
    audit = audit_structural_diversity(Path(args.dataset))
    print(json.dumps(audit, indent=2, sort_keys=True))
    return 0


def cmd_compositional_benchmark(args: argparse.Namespace) -> int:
    from actuglyph.twin import build_compositional_physics_benchmark, verify_compositional_physics_benchmark

    out_dir = Path(args.out)
    if args.verify_only:
        res = verify_compositional_physics_benchmark(out_dir)
        print(json.dumps(res, indent=2, sort_keys=True))
        return 0 if res.get("valid") else 1
    manifest = build_compositional_physics_benchmark(out_dir)
    ver = verify_compositional_physics_benchmark(out_dir)
    print(json.dumps({"manifest": manifest, "verification": ver}, indent=2, sort_keys=True))
    return 0 if ver.get("valid") else 1


def cmd_human_forensics(args: argparse.Namespace) -> int:
    from actuglyph.twin import audit_historical_human_disagreements

    rep = audit_historical_human_disagreements(Path(args.repo_root))
    print(json.dumps(rep, indent=2, sort_keys=True))
    return 0


def cmd_evidence_graph(args: argparse.Namespace) -> int:
    from actuglyph.twin import build_evidence_graph

    eg = build_evidence_graph(Path(args.repo_root))
    print(json.dumps(eg, indent=2, sort_keys=True))
    return 0 if (eg.get("all_links_resolved") and eg.get("all_semantically_valid")) else 1


def cmd_compositional_v2(args: argparse.Namespace) -> int:
    from actuglyph.twin import build_compositional_physics_v2, verify_compositional_physics_benchmark

    out_dir = Path(args.out)
    manifest = build_compositional_physics_v2(out_dir, budget=args.budget)
    ver = verify_compositional_physics_benchmark(out_dir)
    print(json.dumps({"manifest": manifest, "verification": ver}, indent=2, sort_keys=True))
    return 0 if ver.get("valid") else 1


def cmd_worldforge_benchmark(args: argparse.Namespace) -> int:
    from actuglyph.twin import benchmark_generation_strategies

    res = benchmark_generation_strategies(budget=args.budget)
    print(json.dumps(res, indent=2, sort_keys=True))
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    from actuglyph.twin import run_acceptance_evaluation

    code, rep = run_acceptance_evaluation(
        Path(args.repo_root), scope=args.scope, strict=args.strict, dry_run=args.dry_run, write_report=not args.no_write
    )
    print(json.dumps(rep, indent=2, sort_keys=True))
    return code


def cmd_pacer_demo(args: argparse.Namespace) -> int:
    from actuglyph.twin import (
        export_pacer_failure_certificate,
        run_pacer_adaptive_search,
        verify_pacer_failure_certificate,
    )

    cert = export_pacer_failure_certificate(template=args.template, seed=args.seed, base_margin_mm=args.margin)
    ver = verify_pacer_failure_certificate(cert)
    search = run_pacer_adaptive_search(budget=args.budget)
    if args.out_cert:
        Path(args.out_cert).write_text(json.dumps(cert, indent=2, sort_keys=True), encoding="utf-8")
    if args.out_bench:
        Path(args.out_bench).write_text(json.dumps(search, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"certificate_verified": ver, "adaptive_search": search}, indent=2, sort_keys=True))
    return 0 if ver.get("verified") else 1


def cmd_scientific_audit(args: argparse.Namespace) -> int:
    from actuglyph.twin import (
        audit_canonical_structural_diversity,
        audit_dataset_lineage,
        audit_global_cohort_contamination,
        replicate_worldforge_ablation,
    )

    root = Path(args.repo_root)
    rep = {
        "lineage": audit_dataset_lineage(root),
        "global_contamination": audit_global_cohort_contamination(root),
        "compositional_v2_canonical_diversity": audit_canonical_structural_diversity(root / "runs" / "compositional-physics-v2"),
        "worldforge_same_space_replication": replicate_worldforge_ablation(budgets=(32, 64), seeds=(101, 202, 303)),
    }
    if args.out:
        Path(args.out).write_text(json.dumps(rep, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(rep, indent=2, sort_keys=True))
    return 0


def cmd_pacer_v21_suite(args: argparse.Namespace) -> int:
    from actuglyph.twin import (
        audit_blindshield_all_channels,
        build_leakage_controlled_v3_benchmark,
        run_five_strategy_worldforge_benchmark,
        verify_compositional_physics_benchmark,
    )

    root = Path(args.repo_root)
    v3_dir = root / "runs" / "compositional-physics-v3-clean"
    v3_mf = build_leakage_controlled_v3_benchmark(root, v3_dir)
    v3_ver = verify_compositional_physics_benchmark(v3_dir)
    wf5 = run_five_strategy_worldforge_benchmark(budget=args.budget)
    bs7 = audit_blindshield_all_channels()
    (root / "verification" / "compositional-physics-v3-clean-manifest.json").write_text(json.dumps(v3_mf, indent=2, sort_keys=True), encoding="utf-8")
    (root / "verification" / "worldforge-5-strategy-v1.5.0-rc.14.json").write_text(json.dumps(wf5, indent=2, sort_keys=True), encoding="utf-8")
    (root / "verification" / "blindshield-channel-audit-v1.5.0-rc.14.json").write_text(json.dumps(bs7, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"v3_clean_valid": v3_ver["valid"], "v3_manifest": v3_mf, "worldforge_5": wf5, "blindshield_7": bs7}, indent=2, sort_keys=True))
    return 0 if (v3_ver["valid"] and bs7["all_channels_clean"]) else 1


def cmd_factory(args: argparse.Namespace) -> int:
    from actuglyph.task_factory import CodingTaskFactory, ExecutionBackend, ExecutionMode
    from actuglyph.task_factory.repository_analyzer import ensure_click_baseline

    repo_root = Path(args.repo_root) if getattr(args, "repo_root", "") else None
    factory = CodingTaskFactory(repo_root=repo_root)
    action = args.factory_action

    if action == "sync-baseline":
        click_path = ensure_click_baseline(factory.repo_root)
        prov = factory.runtime_status()["provenance"]
        print(json.dumps({"synced": True, "path": str(click_path), "base_commit": prov["base_commit"], "click_version": prov["click_version"]}, indent=2, sort_keys=True))
        return 0
    if action == "status":
        print(json.dumps(factory.runtime_status(), indent=2, sort_keys=True))
        return 0
    if action == "analyze":
        print(json.dumps(factory.analyze_repository().model_dump(), indent=2, sort_keys=True))
        return 0
    if action == "candidates":
        cands = [c.model_dump() for c in factory.list_candidates()]
        print(json.dumps({"count": len(cands), "candidates": cands}, indent=2, sort_keys=True))
        return 0
    if action == "generate":
        ids = [x.strip() for x in args.tasks.split(",") if x.strip()] if args.tasks else None
        recs = factory.generate_tasks(task_ids=ids, validate_after=True)
        print(json.dumps({"generated_count": len(recs), "tasks": [r.model_dump() for r in recs]}, indent=2, sort_keys=True))
        return 0 if all(r.validation and r.validation.passed for r in recs) else 1
    if action == "list":
        recs = factory.list_tasks()
        print(json.dumps({"count": len(recs), "tasks": [r.model_dump() for r in recs]}, indent=2, sort_keys=True))
        return 0
    if action == "validate":
        if args.task_id == "all":
            reports = [factory.validate_task(t.task_id).model_dump() for t in factory.list_tasks()]
            print(json.dumps({"count": len(reports), "reports": reports}, indent=2, sort_keys=True))
            return 0 if all(r["passed"] for r in reports) else 1
        rep = factory.validate_task(args.task_id)
        print(json.dumps(rep.model_dump(), indent=2, sort_keys=True))
        return 0 if rep.passed else 1
    if action == "execute":
        mode = ExecutionMode(args.mode)
        backend = ExecutionBackend(args.backend)
        if args.task_id == "all":
            results = [factory.execute_task(t.task_id, mode=mode, backend=backend).model_dump() for t in factory.list_tasks()]
            print(json.dumps({"count": len(results), "results": results}, indent=2, sort_keys=True))
            return 0 if all(r["matched_expectation"] for r in results) else 1
        res = factory.execute_task(args.task_id, mode=mode, backend=backend)
        print(json.dumps(res.model_dump(), indent=2, sort_keys=True))
        return 0 if res.matched_expectation else 1
    if action == "reproduce":
        if args.task_id == "all":
            reports = [factory.check_reproducibility(t.task_id, runs=args.runs).model_dump() for t in factory.list_tasks()]
            print(json.dumps({"count": len(reports), "reports": reports}, indent=2, sort_keys=True))
            return 0 if all(r["consistent"] for r in reports) else 1
        rep = factory.check_reproducibility(args.task_id, runs=args.runs)
        print(json.dumps(rep.model_dump(), indent=2, sort_keys=True))
        return 0 if rep.consistent else 1
    if action == "export":
        out = Path(args.out) if args.out else None
        zpath = factory.export_zip(out_zip=out)
        print(json.dumps({"exported_zip": str(zpath), "size_bytes": zpath.stat().st_size}, indent=2))
        return 0
    return 1


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("actuglyph.api.app:app", host=args.host, port=args.port, reload=False)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="actuglyph", description=f"ActuGlyph {__version__} Certified Physical Intelligence Lab")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Inspect runtime, dependencies, and provider configuration").set_defaults(func=cmd_doctor)

    pg = sub.add_parser("generate", help="Generate a verified synthetic visual task dataset")
    pg.add_argument("--seed", type=int, default=42)
    pg.add_argument("--families", type=int, default=12)
    pg.add_argument("--templates", type=str, default="")
    pg.add_argument("--split", type=str, default=DatasetSplit.FIXED_TEST.value)
    pg.add_argument("--out", type=str, default="runs/smoke")
    pg.set_defaults(func=cmd_generate)

    pv = sub.add_parser("verify", help="Independently verify dataset checksums, isolation, and certificates")
    pv.add_argument("--dataset", type=str, required=True)
    pv.set_defaults(func=cmd_verify)

    pr = sub.add_parser("reproduce", help="Deterministically reproduce a dataset from its manifest")
    pr.add_argument("--manifest", type=str, required=True)
    pr.add_argument("--out", type=str, required=True)
    pr.set_defaults(func=cmd_reproduce)

    pas = sub.add_parser("advanced-suite", help="Build the 8-capability Advanced Physical Intelligence Benchmark Suite")
    pas.add_argument("--seed", type=int, default=1001)
    pas.add_argument("--out", type=str, default="runs/advanced-suite")
    pas.set_defaults(func=cmd_advanced_suite)

    psg = sub.add_parser("structural-generalization", help="Build the 18-structure Structural Generalization Cohort")
    psg.add_argument("--seed", type=int, default=3001)
    psg.add_argument("--out", type=str, default="runs/structural-generalization")
    psg.set_defaults(func=cmd_structural_generalization)

    pda = sub.add_parser("diversity-audit", help="Audit structural, dependency, action, parameter, and appearance diversity")
    pda.add_argument("--dataset", type=str, required=True)
    pda.set_defaults(func=cmd_diversity_audit)

    pcb = sub.add_parser("compositional-benchmark", help="Build or verify the Compositional Physics Benchmark (BlindShield + SceneDNA 2.0)")
    pcb.add_argument("--out", type=str, default="runs/compositional-physics-v1")
    pcb.add_argument("--verify-only", action="store_true")
    pcb.set_defaults(func=cmd_compositional_benchmark)

    phf = sub.add_parser("human-forensics", help="Run non-destructive forensic audit on historical human review submissions")
    phf.add_argument("--repo-root", type=str, default=".")
    phf.set_defaults(func=cmd_human_forensics)

    peg = sub.add_parser("evidence-graph", help="Verify Evidence Graph 3.0 (SHA-256 + semantic proof verification)")
    peg.add_argument("--repo-root", type=str, default=".")
    peg.set_defaults(func=cmd_evidence_graph)

    pc2 = sub.add_parser("compositional-v2", help="Build and verify Structure-First Compositional Physics V2 benchmark")
    pc2.add_argument("--out", type=str, default="runs/compositional-physics-v2")
    pc2.add_argument("--budget", type=int, default=96)
    pc2.set_defaults(func=cmd_compositional_v2)

    pwf = sub.add_parser("worldforge-benchmark", help="Run matched-budget legacy vs structure-first generation efficiency benchmark")
    pwf.add_argument("--budget", type=int, default=64)
    pwf.set_defaults(func=cmd_worldforge_benchmark)

    pac = sub.add_parser("accept", help="Run scoped ActuGlyph acceptance evaluation with explicit aggregate requirements")
    pac.add_argument("--repo-root", type=str, default=".")
    pac.add_argument("--scope", choices=["offline_engineering", "host_browser", "scientific", "full_declared"], default="offline_engineering")
    pac.add_argument("--strict", action="store_true")
    pac.add_argument("--dry-run", action="store_true")
    pac.add_argument("--no-write", action="store_true")
    pac.set_defaults(func=cmd_accept)

    ppd = sub.add_parser("pacer-demo", help="Run guided PACER diagnostic search, proof-constrained reduction, and failure certificate verification")
    ppd.add_argument("--template", type=str, default="battery_bay")
    ppd.add_argument("--seed", type=int, default=42)
    ppd.add_argument("--margin", type=float, default=6.0)
    ppd.add_argument("--budget", type=int, default=12)
    ppd.add_argument("--out-cert", type=str, default="")
    ppd.add_argument("--out-bench", type=str, default="")
    ppd.set_defaults(func=cmd_pacer_demo)

    psa = sub.add_parser("scientific-audit", help="Run global dataset lineage, cross-cohort contamination, canonical diversity, and WorldForge replication audits")
    psa.add_argument("--repo-root", type=str, default=".")
    psa.add_argument("--out", type=str, default="")
    psa.set_defaults(func=cmd_scientific_audit)

    pv21 = sub.add_parser("pacer-v21-suite", help="Build leakage-controlled v3-clean benchmark, run 5-strategy WorldForge, and audit 7 BlindShield channels")
    pv21.add_argument("--repo-root", type=str, default=".")
    pv21.add_argument("--budget", type=int, default=48)
    pv21.set_defaults(func=cmd_pacer_v21_suite)

    pba = sub.add_parser("boundary-atlas", help="Run certified BoundaryAtlas physical decision boundary sweep")
    pba.add_argument("--seed", type=int, default=42)
    pba.add_argument("--out", type=str, default="runs/boundary-atlas")
    pba.set_defaults(func=cmd_boundary_atlas)

    piq = sub.add_parser("intervention-iq", help="Generate certified InterventionIQ minimum-cost intervention case")
    piq.add_argument("--seed", type=int, default=42)
    piq.add_argument("--allow-tie", action="store_true")
    piq.add_argument("--out", type=str, default="runs/intervention-iq")
    piq.set_defaults(func=cmd_intervention_iq)

    pvq = sub.add_parser("viewquest", help="Generate certified ViewQuest observational indistinguishability case")
    pvq.add_argument("--seed", type=int, default=701)
    pvq.add_argument("--out", type=str, default="runs/viewquest")
    pvq.set_defaults(func=cmd_viewquest)

    pe = sub.add_parser("evaluate", help="Evaluate a configured multimodal model adapter")
    pe.add_argument("--dataset", type=str, required=True)
    pe.add_argument("--adapter", type=str, required=True)
    pe.add_argument("--budget-requests", type=int, default=48)
    pe.add_argument("--max-spend-usd", type=float, default=5.0)
    pe.add_argument("--control-mode", type=str, default="standard", choices=["standard", "text_only", "swapped_image"])
    pe.add_argument("--trial-id", type=str, default="trial-0")
    pe.add_argument("--out", type=str, default="")
    pe.set_defaults(func=cmd_evaluate)

    pd = sub.add_parser("diagnose", help="Run CounterForge reduction and FaultTrace probes on observed failures")
    pd.add_argument("--evaluation", type=str, required=True)
    pd.add_argument("--dataset", type=str, default="")
    pd.add_argument("--adapter", type=str, default="mock:always_A")
    pd.add_argument("--max-requests", type=int, default=20)
    pd.set_defaults(func=cmd_diagnose)

    pc = sub.add_parser("curriculum", help="Generate SkillForge failure-targeted curriculum tasks")
    pc.add_argument("--source-task-id", type=str, default="manual-target")
    pc.add_argument("--mechanism", type=str, default=ReasoningMechanism.ROTATIONAL_CLEARANCE.value)
    pc.add_argument("--weakness", type=str, default="Wrench rotational clearance misjudgment")
    pc.add_argument("--seed", type=int, default=9001)
    pc.add_argument("--families", type=int, default=4)
    pc.add_argument("--out", type=str, default="runs/curriculum")
    pc.set_defaults(func=cmd_curriculum)

    prep = sub.add_parser("report", help="Generate Markdown evaluation and dataset report")
    prep.add_argument("--run", type=str, required=True)
    prep.add_argument("--out", type=str, required=True)
    prep.set_defaults(func=cmd_report)

    pex = sub.add_parser("export-organizer", help="Export dataset in flat organizer-compatible JSONL")
    pex.add_argument("--dataset", type=str, required=True)
    pex.add_argument("--out", type=str, required=True)
    pex.add_argument("--include-private", action="store_true")
    pex.set_defaults(func=cmd_export_organizer)

    pha = sub.add_parser("export-human-audit", help="Export stratified blind human-review JSONL without answers")
    pha.add_argument("--dataset", type=str, required=True)
    pha.add_argument("--out", type=str, required=True)
    pha.add_argument("--max-items", type=int, default=50)
    pha.set_defaults(func=cmd_export_human_audit)

    pf = sub.add_parser("factory", help="Harbor v0.25.0 Coding Task Factory built on pallets/click")
    pf.add_argument(
        "factory_action",
        choices=["sync-baseline", "status", "analyze", "candidates", "generate", "list", "validate", "execute", "reproduce", "export"],
    )
    pf.add_argument("--tasks", type=str, default="", help="Comma-separated task IDs for generate")
    pf.add_argument("--task-id", type=str, default="all", help="Task ID or 'all' for validate/execute/reproduce")
    pf.add_argument("--mode", choices=["nop", "oracle", "negative"], default="oracle")
    pf.add_argument("--backend", choices=["local_worktree", "harbor_docker"], default="local_worktree")
    pf.add_argument("--runs", type=int, default=2)
    pf.add_argument("--out", type=str, default="")
    pf.add_argument("--repo-root", type=str, default="", help="Optional ActuGlyph repository root path")
    pf.set_defaults(func=cmd_factory)

    ps = sub.add_parser("serve", help="Start ActuGlyph FastAPI server and Research Studio")
    ps.add_argument("--host", type=str, default="127.0.0.1")
    ps.add_argument("--port", type=int, default=8000)
    ps.set_defaults(func=cmd_serve)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
