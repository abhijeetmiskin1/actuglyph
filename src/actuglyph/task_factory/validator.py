"""Strict Harbor v0.25.0 schema, structure, and security validator."""

from __future__ import annotations

import ast
import json
import os
import stat
import tomllib
from pathlib import Path
from typing import List

from .harbor_builder import sanitize_task_id
from .models import ValidationCheck, ValidationReport

REQUIRED_FILES = [
    "task.toml",
    "instruction.md",
    "environment/Dockerfile",
    "tests/test.sh",
    "tests/test_outputs.py",
    "tests/fail_to_pass.json",
    "tests/pass_to_pass.json",
    "solution/solve.sh",
    "provenance.json",
]

LEAK_PATTERNS = [
    "solution/solve.sh",
    "/solution/",
    "solve.sh",
]


def validate_harbor_task(task_dir: Path, expected_base_commit: str | None = None) -> ValidationReport:
    """Validate a Harbor v0.25.0 task directory against schema, quality, and security rules."""
    resolved = task_dir.resolve()
    task_id = resolved.name
    checks: List[ValidationCheck] = []

    try:
        sanitize_task_id(task_id)
        checks.append(ValidationCheck(name="task_id_format", passed=True, detail=f"Valid task_id: {task_id}"))
    except ValueError as exc:
        checks.append(ValidationCheck(name="task_id_format", passed=False, detail=str(exc)))

    # 1. Required files present and non-empty
    missing = [rel for rel in REQUIRED_FILES if not (resolved / rel).is_file()]
    empty = [rel for rel in REQUIRED_FILES if (resolved / rel).is_file() and (resolved / rel).stat().st_size == 0]
    checks.append(
        ValidationCheck(
            name="required_files_present",
            passed=not missing and not empty,
            detail="All required Harbor v0.25.0 files present and non-empty."
            if (not missing and not empty)
            else f"Missing={missing}, Empty={empty}",
        )
    )

    # 2. Executable bits on shell entrypoints
    exec_issues = []
    for rel in ("tests/test.sh", "solution/solve.sh"):
        p = resolved / rel
        if p.exists():
            mode = p.stat().st_mode
            if not (mode & stat.S_IXUSR):
                exec_issues.append(rel)
    checks.append(
        ValidationCheck(
            name="executable_scripts",
            passed=not exec_issues,
            detail="tests/test.sh and solution/solve.sh have executable permission bits."
            if not exec_issues
            else f"Missing +x on: {exec_issues}",
        )
    )

    # 3. Parse task.toml and verify Harbor 0.25.0 schema
    toml_path = resolved / "task.toml"
    toml_data = {}
    if toml_path.exists():
        try:
            toml_data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
            has_sections = all(k in toml_data for k in ("metadata", "verifier", "agent", "environment"))
            ver_mode = toml_data.get("verifier", {}).get("environment_mode")
            harbor_ver = toml_data.get("metadata", {}).get("harbor_target_version")
            ok = has_sections and ver_mode in ("shared", "separate") and str(harbor_ver).startswith("0.25.")
            checks.append(
                ValidationCheck(
                    name="task_toml_schema",
                    passed=ok,
                    detail=f"Parsed task.toml (harbor={harbor_ver}, verifier.environment_mode={ver_mode}).",
                )
            )
        except Exception as exc:
            checks.append(ValidationCheck(name="task_toml_schema", passed=False, detail=f"TOML parse error: {exc}"))
    else:
        checks.append(ValidationCheck(name="task_toml_schema", passed=False, detail="task.toml missing"))

    # 4. Dockerfile pins pallets/click + base_commit
    df_path = resolved / "environment" / "Dockerfile"
    if df_path.exists():
        df_text = df_path.read_text(encoding="utf-8")
        commit_to_check = expected_base_commit or toml_data.get("metadata", {}).get("base_commit", "")
        has_click = "https://github.com/pallets/click" in df_text
        has_commit = bool(commit_to_check) and commit_to_check in df_text
        checks.append(
            ValidationCheck(
                name="dockerfile_baseline_pin",
                passed=has_click and has_commit,
                detail=f"Dockerfile clones pallets/click and pins commit {commit_to_check[:12]}."
                if (has_click and has_commit)
                else "Dockerfile missing pallets/click clone or exact base_commit pin.",
            )
        )
    else:
        checks.append(ValidationCheck(name="dockerfile_baseline_pin", passed=False, detail="Dockerfile missing"))

    # 5. Verifier writes /logs/verifier/reward.txt
    test_sh = resolved / "tests" / "test.sh"
    if test_sh.exists():
        t_text = test_sh.read_text(encoding="utf-8")
        has_reward = "reward.txt" in t_text and "/logs/verifier" in t_text
        checks.append(
            ValidationCheck(
                name="verifier_reward_contract",
                passed=has_reward,
                detail="tests/test.sh writes Harbor reward to /logs/verifier/reward.txt."
                if has_reward
                else "tests/test.sh missing /logs/verifier/reward.txt output.",
            )
        )
    else:
        checks.append(ValidationCheck(name="verifier_reward_contract", passed=False, detail="tests/test.sh missing"))

    # 6. instruction.md quality & zero solution leakage
    instr_path = resolved / "instruction.md"
    if instr_path.exists():
        i_text = instr_path.read_text(encoding="utf-8")
        leaks = [pat for pat in LEAK_PATTERNS if pat in i_text.lower()]
        length_ok = len(i_text.strip()) >= 200
        checks.append(
            ValidationCheck(
                name="instruction_quality_and_no_leakage",
                passed=length_ok and not leaks,
                detail=f"instruction.md length={len(i_text.strip())} chars, zero solution leakage."
                if (length_ok and not leaks)
                else f"length_ok={length_ok}, leaks={leaks}",
            )
        )
    else:
        checks.append(ValidationCheck(name="instruction_quality_and_no_leakage", passed=False, detail="instruction.md missing"))

    # 7. test_outputs.py parses as valid Python with >= 3 test functions
    test_py = resolved / "tests" / "test_outputs.py"
    if test_py.exists():
        try:
            tree = ast.parse(test_py.read_text(encoding="utf-8"), filename=str(test_py))
            test_fns = [
                n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
            ]
            checks.append(
                ValidationCheck(
                    name="test_outputs_python_syntax",
                    passed=len(test_fns) >= 3,
                    detail=f"Valid Python AST with {len(test_fns)} test functions.",
                )
            )
        except SyntaxError as exc:
            checks.append(ValidationCheck(name="test_outputs_python_syntax", passed=False, detail=f"SyntaxError: {exc}"))
    else:
        checks.append(ValidationCheck(name="test_outputs_python_syntax", passed=False, detail="test_outputs.py missing"))

    # 8. fail_to_pass.json and pass_to_pass.json valid & non-empty
    try:
        f2p = json.loads((resolved / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        p2p = json.loads((resolved / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
        ok = bool(f2p.get("tests")) and bool(p2p.get("tests"))
        checks.append(
            ValidationCheck(
                name="test_manifests_json",
                passed=ok,
                detail=f"fail_to_pass={len(f2p.get('tests', []))} tests, pass_to_pass={len(p2p.get('tests', []))} suites.",
            )
        )
    except Exception as exc:
        checks.append(ValidationCheck(name="test_manifests_json", passed=False, detail=f"JSON error: {exc}"))

    return ValidationReport(
        task_id=task_id,
        task_dir=str(resolved),
        passed=all(c.passed for c in checks),
        checks=checks,
    )
