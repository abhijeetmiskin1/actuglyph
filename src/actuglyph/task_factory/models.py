"""Pydantic data models for the ActuGlyph Harbor v0.25.0 Coding Task Factory."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class ExecutionMode(str, Enum):
    NOP = "nop"
    ORACLE = "oracle"
    NEGATIVE = "negative"


class ExecutionBackend(str, Enum):
    LOCAL_WORKTREE = "local_worktree"
    HARBOR_DOCKER = "harbor_docker"


class RepositoryProvenance(BaseModel):
    repository: str = "pallets/click"
    upstream_url: str = "https://github.com/pallets/click"
    ref_type: str = "tag"
    ref_name: str
    click_version: str
    base_commit: str
    commit_subject: str = ""
    license: str = "BSD-3-Clause"
    copyright: str = "Copyright 2014 Pallets"
    local_checkout_path: str
    git_history_preserved: bool = True
    harbor_target_version: str = "0.25.0"


class ModuleAnalysis(BaseModel):
    relpath: str
    line_count: int
    classes: List[str] = Field(default_factory=list)
    functions: List[str] = Field(default_factory=list)
    methods_by_class: Dict[str, List[str]] = Field(default_factory=dict)


class RepositoryAnalysis(BaseModel):
    provenance: RepositoryProvenance
    analyzed_at_utc: str = Field(default_factory=utc_now_iso)
    source_module_count: int
    test_file_count: int
    total_source_lines: int
    modules: List[ModuleAnalysis] = Field(default_factory=list)


class TaskCandidate(BaseModel):
    task_id: str
    title: str
    category: str
    difficulty: str
    target_module: str
    target_symbol: str
    summary: str
    feature_rationale: str
    existing_symbol_verified: bool
    feature_absent_in_baseline: bool
    regression_test_files: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)


class TaskSpecification(BaseModel):
    task_id: str
    title: str
    category: str
    difficulty: str
    target_module: str
    target_symbol: str
    summary: str
    tags: List[str] = Field(default_factory=list)
    instruction_md: str
    test_outputs_py: str
    fail_to_pass: List[str]
    pass_to_pass: List[str]
    regression_test_files: List[str]
    solve_sh: str
    broken_patch_py: str
    provenance: RepositoryProvenance


class ValidationCheck(BaseModel):
    name: str
    passed: bool
    detail: str


class ValidationReport(BaseModel):
    task_id: str
    task_dir: str
    harbor_version_target: str = "0.25.0"
    passed: bool
    checks: List[ValidationCheck] = Field(default_factory=list)
    checked_at_utc: str = Field(default_factory=utc_now_iso)


class ExecutionResult(BaseModel):
    task_id: str
    mode: ExecutionMode
    backend: ExecutionBackend
    status: str  # "passed", "failed", "blocked"
    reward: Optional[float] = None
    expected_reward: float
    matched_expectation: bool
    duration_sec: float = 0.0
    fail_to_pass_passed: Optional[bool] = None
    pass_to_pass_passed: Optional[bool] = None
    command: str = ""
    stdout_tail: str = ""
    stderr_tail: str = ""
    blocker_reason: Optional[str] = None
    executed_at_utc: str = Field(default_factory=utc_now_iso)


class ReproducibilityReport(BaseModel):
    task_id: str
    runs: int
    backend: ExecutionBackend
    rewards: List[Optional[float]] = Field(default_factory=list)
    consistent: bool
    details: List[ExecutionResult] = Field(default_factory=list)


class FactoryTaskRecord(BaseModel):
    task_id: str
    title: str
    category: str
    difficulty: str
    target_module: str
    target_symbol: str
    summary: str
    tags: List[str] = Field(default_factory=list)
    task_dir: str
    base_commit: str
    click_version: str
    harbor_version_target: str = "0.25.0"
    created_at_utc: str = Field(default_factory=utc_now_iso)
    validation: Optional[ValidationReport] = None
    executions: Dict[str, ExecutionResult] = Field(default_factory=dict)
    reproducibility: Optional[ReproducibilityReport] = None
    package_sha256: str = ""
    extra: Dict[str, Any] = Field(default_factory=dict)
