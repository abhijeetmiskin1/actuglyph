"""Top-level CodingTaskFactory orchestrator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .candidate_discovery import discover_candidates
from .executor import (
    detect_container_runtime,
    execute_task_harbor_docker,
    execute_task_local_worktree,
    run_reproducibility_check,
)
from .harbor_builder import build_harbor_task_package, sanitize_task_id
from .models import (
    ExecutionBackend,
    ExecutionMode,
    ExecutionResult,
    FactoryTaskRecord,
    RepositoryAnalysis,
    ReproducibilityReport,
    TaskCandidate,
    ValidationReport,
)
from .registry import TaskRegistry, export_tasks_zip
from .repository_analyzer import analyze_click_repository, load_or_inspect_provenance
from .spec_generator import generate_task_spec
from .validator import validate_harbor_task


def _resolve_default_repo_root() -> Path:
    """Resolve the repository root for both editable checkouts and installed wheels."""
    pkg_candidate = Path(__file__).resolve().parents[3]
    if (pkg_candidate / "baselines" / "click_provenance.json").is_file() or (
        pkg_candidate / "harbor_tasks"
    ).is_dir():
        return pkg_candidate
    cwd = Path.cwd().resolve()
    for cand in (cwd, *cwd.parents):
        if (cand / "baselines" / "click_provenance.json").is_file() or (
            cand / "harbor_tasks"
        ).is_dir():
            return cand
    return cwd


class CodingTaskFactory:
    """End-to-end Harbor v0.25.0 Coding Task Factory grounded in pallets/click."""

    def __init__(
        self,
        repo_root: Optional[Path] = None,
        tasks_root: Optional[Path] = None,
        registry_path: Optional[Path] = None,
    ) -> None:
        self.repo_root = (repo_root or _resolve_default_repo_root()).resolve()
        self.tasks_root = (tasks_root or (self.repo_root / "harbor_tasks")).resolve()
        self.registry = TaskRegistry(
            registry_path or (self.repo_root / "runs" / "factory" / "registry.json")
        )

    def analyze_repository(self) -> RepositoryAnalysis:
        return analyze_click_repository(self.repo_root)

    def list_candidates(self) -> List[TaskCandidate]:
        analysis = self.analyze_repository()
        return discover_candidates(analysis)

    def runtime_status(self) -> Dict[str, Any]:
        prov = load_or_inspect_provenance(self.repo_root)
        runtime = detect_container_runtime()
        return {
            "provenance": prov.model_dump(),
            "runtime": runtime,
            "tasks_root": str(self.tasks_root),
            "registered_tasks": len(self.list_tasks()),
        }

    def generate_tasks(
        self,
        task_ids: Optional[List[str]] = None,
        validate_after: bool = True,
    ) -> List[FactoryTaskRecord]:
        analysis = self.analyze_repository()
        candidates = discover_candidates(analysis)
        cand_map = {c.task_id: c for c in candidates}

        selected_ids = [sanitize_task_id(tid) for tid in task_ids] if task_ids else [c.task_id for c in candidates]
        created: List[FactoryTaskRecord] = []

        for tid in selected_ids:
            cand = cand_map.get(tid)
            if cand is None:
                raise ValueError(f"Unknown task candidate: {tid}")
            spec = generate_task_spec(cand, analysis.provenance)
            pkg = build_harbor_task_package(spec, self.tasks_root)
            val_report = (
                validate_harbor_task(Path(pkg["task_dir"]), expected_base_commit=analysis.provenance.base_commit)
                if validate_after
                else None
            )
            existing = self.registry.get(tid)
            record = FactoryTaskRecord(
                task_id=tid,
                title=cand.title,
                category=cand.category,
                difficulty=cand.difficulty,
                target_module=cand.target_module,
                target_symbol=cand.target_symbol,
                summary=cand.summary,
                tags=cand.tags,
                task_dir=pkg["task_dir"],
                base_commit=analysis.provenance.base_commit,
                click_version=analysis.provenance.click_version,
                validation=val_report,
                executions=existing.executions if existing else {},
                reproducibility=existing.reproducibility if existing else None,
                package_sha256=pkg["package_sha256"],
            )
            self.registry.upsert(record)
            created.append(record)
        return created

    def list_tasks(self) -> List[FactoryTaskRecord]:
        records = self.registry.list_all()
        if records:
            return records
        # Auto-discover already generated harbor_tasks on disk if registry is fresh
        if self.tasks_root.exists():
            discovered: List[FactoryTaskRecord] = []
            for p in sorted(self.tasks_root.iterdir()):
                if p.is_dir() and (p / "task.toml").exists() and (p / "provenance.json").exists():
                    prov = json.loads((p / "provenance.json").read_text(encoding="utf-8"))
                    val = validate_harbor_task(p, expected_base_commit=prov.get("base_commit"))
                    rec = FactoryTaskRecord(
                        task_id=p.name,
                        title=p.name.replace("-", " ").title(),
                        category="click-feature",
                        difficulty="medium",
                        target_module="src/click",
                        target_symbol="Click",
                        summary="Generated Harbor v0.25.0 Click coding task.",
                        task_dir=str(p),
                        base_commit=prov.get("base_commit", ""),
                        click_version=prov.get("click_version", ""),
                        validation=val,
                    )
                    self.registry.upsert(rec)
                    discovered.append(rec)
            return discovered
        return []

    def get_task_detail(self, task_id: str, include_solution: bool = False) -> Dict[str, Any]:
        tid = sanitize_task_id(task_id)
        tdir = (self.tasks_root / tid).resolve()
        if not tdir.is_relative_to(self.tasks_root) or not tdir.exists():
            raise FileNotFoundError(f"Task {tid!r} not found in {self.tasks_root}")
        rec = self.registry.get(tid)
        detail: Dict[str, Any] = {
            "task_id": tid,
            "record": rec.model_dump() if rec else None,
            "files": sorted(
                p.relative_to(tdir).as_posix()
                for p in tdir.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts
            ),
            "task_toml": (tdir / "task.toml").read_text(encoding="utf-8"),
            "instruction_md": (tdir / "instruction.md").read_text(encoding="utf-8"),
            "dockerfile": (tdir / "environment" / "Dockerfile").read_text(encoding="utf-8"),
            "test_sh": (tdir / "tests" / "test.sh").read_text(encoding="utf-8"),
            "test_outputs_py": (tdir / "tests" / "test_outputs.py").read_text(encoding="utf-8"),
            "fail_to_pass": json.loads((tdir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")),
            "pass_to_pass": json.loads((tdir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8")),
        }
        if include_solution:
            detail["solve_sh"] = (tdir / "solution" / "solve.sh").read_text(encoding="utf-8")
        return detail

    def validate_task(self, task_id: str) -> ValidationReport:
        tid = sanitize_task_id(task_id)
        tdir = (self.tasks_root / tid).resolve()
        if not tdir.is_relative_to(self.tasks_root) or not tdir.exists():
            raise FileNotFoundError(f"Task {tid!r} not found")
        prov = load_or_inspect_provenance(self.repo_root)
        report = validate_harbor_task(tdir, expected_base_commit=prov.base_commit)
        rec = self.registry.get(tid)
        if rec is not None:
            rec.validation = report
            self.registry.upsert(rec)
        return report

    def execute_task(
        self,
        task_id: str,
        mode: ExecutionMode = ExecutionMode.ORACLE,
        backend: ExecutionBackend = ExecutionBackend.LOCAL_WORKTREE,
    ) -> ExecutionResult:
        tid = sanitize_task_id(task_id)
        tdir = (self.tasks_root / tid).resolve()
        if not tdir.is_relative_to(self.tasks_root) or not tdir.exists():
            raise FileNotFoundError(f"Task {tid!r} not found")
        prov = load_or_inspect_provenance(self.repo_root)
        if backend == ExecutionBackend.HARBOR_DOCKER:
            jobs_dir = self.repo_root / "runs" / "factory" / "harbor_jobs" / tid
            res = execute_task_harbor_docker(tdir, mode=mode, jobs_dir=jobs_dir)
        else:
            res = execute_task_local_worktree(
                task_dir=tdir,
                click_checkout=Path(prov.local_checkout_path),
                provenance=prov,
                mode=mode,
            )
        rec = self.registry.get(tid)
        if rec is not None:
            rec.executions[f"{backend.value}:{mode.value}"] = res
            self.registry.upsert(rec)
        return res

    def check_reproducibility(self, task_id: str, runs: int = 2) -> ReproducibilityReport:
        tid = sanitize_task_id(task_id)
        tdir = (self.tasks_root / tid).resolve()
        if not tdir.is_relative_to(self.tasks_root) or not tdir.exists():
            raise FileNotFoundError(f"Task {tid!r} not found")
        prov = load_or_inspect_provenance(self.repo_root)
        rep = run_reproducibility_check(
            task_dir=tdir,
            click_checkout=Path(prov.local_checkout_path),
            provenance=prov,
            runs=runs,
        )
        rec = self.registry.get(tid)
        if rec is not None:
            rec.reproducibility = rep
            self.registry.upsert(rec)
        return rep

    def export_zip(self, out_zip: Optional[Path] = None, task_ids: Optional[List[str]] = None) -> Path:
        target = out_zip or (self.repo_root / "runs" / "factory" / "actuglyph_harbor_tasks.zip")
        return export_tasks_zip(self.tasks_root, target, task_ids=task_ids)
