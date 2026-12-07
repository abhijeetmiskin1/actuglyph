"""AST and Git repository analyzer for the compulsory pallets/click baseline."""

from __future__ import annotations

import ast
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

from .models import ModuleAnalysis, RepositoryAnalysis, RepositoryProvenance


def _git(repo_dir: Path, args: List[str]) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo_dir),
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    )
    return proc.stdout.strip()


def ensure_click_baseline(
    repo_root: Path,
    click_dir: Optional[Path] = None,
) -> Path:
    """Provision the exact pinned pallets/click baseline commit from baselines/click_provenance.json."""
    import os

    env_override = os.getenv("ACTUGLYPH_CLICK_BASELINE_DIR")
    resolved_click = (
        click_dir
        or (Path(env_override) if env_override else (repo_root / "baselines" / "click"))
    ).resolve()
    prov_file = repo_root / "baselines" / "click_provenance.json"
    if not prov_file.exists():
        raise FileNotFoundError(f"Provenance file missing: {prov_file}")

    prov = json.loads(prov_file.read_text(encoding="utf-8"))
    clone_url = prov.get("clone_url", "https://github.com/pallets/click.git")
    base_commit = str(prov.get("base_commit", "")).strip()
    if len(base_commit) != 40 or any(c not in "0123456789abcdef" for c in base_commit.lower()):
        raise ValueError(f"Invalid pinned base_commit in {prov_file}: {base_commit!r}")

    if (resolved_click / ".git").exists() and (resolved_click / "src" / "click" / "__init__.py").is_file():
        head = _git(resolved_click, ["rev-parse", "HEAD"])
        if head == base_commit:
            return resolved_click

    resolved_click.mkdir(parents=True, exist_ok=True)
    if not (resolved_click / ".git").exists():
        _git(resolved_click, ["init"])
        _git(resolved_click, ["remote", "add", "origin", clone_url])
    _git(resolved_click, ["fetch", "--depth", "1", "origin", base_commit])
    _git(resolved_click, ["checkout", "--detach", "FETCH_HEAD"])

    actual = _git(resolved_click, ["rev-parse", "HEAD"])
    if actual != base_commit:
        raise RuntimeError(
            f"Provisioned Click HEAD {actual} does not match pinned base_commit {base_commit}"
        )
    required_files = (
        resolved_click / "src" / "click" / "__init__.py",
        resolved_click / "src" / "click" / "core.py",
    )
    missing = [str(p) for p in required_files if not p.is_file()]
    if missing:
        raise RuntimeError(
            f"Provisioned Click checkout at {resolved_click} is missing required source files: {missing}"
        )
    return resolved_click


def load_or_inspect_provenance(
    repo_root: Path,
    click_dir: Optional[Path] = None,
) -> RepositoryProvenance:
    """Inspect the live local pallets/click git clone (or provenance file fallback)."""
    import os

    env_override = os.getenv("ACTUGLYPH_CLICK_BASELINE_DIR")
    resolved_click = (
        click_dir
        or (Path(env_override) if env_override else (repo_root / "baselines" / "click"))
    ).resolve()
    prov_file = repo_root / "baselines" / "click_provenance.json"

    if (resolved_click / ".git").exists():
        base_commit = _git(resolved_click, ["rev-parse", "HEAD"])
        commit_subject = _git(resolved_click, ["log", "-1", "--pretty=%s"])
        try:
            ref_name = _git(resolved_click, ["describe", "--tags", "--exact-match"])
            ref_type = "tag"
        except subprocess.CalledProcessError:
            ref_name = _git(resolved_click, ["rev-parse", "--abbrev-ref", "HEAD"])
            ref_type = "branch"
        try:
            remote_url = _git(resolved_click, ["remote", "get-url", "origin"])
        except subprocess.CalledProcessError:
            remote_url = "https://github.com/pallets/click"
        if remote_url.endswith(".git"):
            remote_url = remote_url[:-4]

        click_version = ref_name.lstrip("v")
        pyproject = resolved_click / "pyproject.toml"
        if pyproject.exists():
            import tomllib

            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
            ver = data.get("project", {}).get("version")
            if isinstance(ver, str) and ver:
                click_version = ver

        license_text = ""
        for cand in ("LICENSE.txt", "LICENSE.rst", "LICENSE"):
            p = resolved_click / cand
            if p.exists():
                license_text = p.read_text(encoding="utf-8", errors="replace")
                break
        copyright_line = "Copyright 2014 Pallets"
        for line in license_text.splitlines():
            if line.strip().lower().startswith("copyright"):
                copyright_line = line.strip()
                break

        return RepositoryProvenance(
            repository="pallets/click",
            upstream_url=remote_url,
            ref_type=ref_type,
            ref_name=ref_name,
            click_version=click_version,
            base_commit=base_commit,
            commit_subject=commit_subject,
            license="BSD-3-Clause",
            copyright=copyright_line,
            local_checkout_path=str(resolved_click),
            git_history_preserved=True,
            harbor_target_version="0.25.0",
        )

    if prov_file.exists():
        raw = json.loads(prov_file.read_text(encoding="utf-8"))
        return RepositoryProvenance(
            repository=raw.get("repository", "pallets/click"),
            upstream_url=raw.get("upstream_url", "https://github.com/pallets/click"),
            ref_type=raw.get("ref_type", "tag"),
            ref_name=raw["ref_name"],
            click_version=raw["click_version"],
            base_commit=raw["base_commit"],
            commit_subject=raw.get("commit_subject", ""),
            license=raw.get("license", "BSD-3-Clause"),
            copyright=raw.get("copyright", "Copyright 2014 Pallets"),
            local_checkout_path=str(resolved_click),
            git_history_preserved=bool(raw.get("git_history_preserved", True)),
            harbor_target_version=raw.get("harbor_target", {}).get("pinned_version", "0.25.0"),
        )

    raise FileNotFoundError(
        f"Click baseline checkout not found at {resolved_click} and no provenance file at {prov_file}."
    )


def analyze_click_repository(
    repo_root: Path,
    click_dir: Optional[Path] = None,
) -> RepositoryAnalysis:
    """Parse real Click Python source modules with AST to discover classes and methods."""
    provenance = load_or_inspect_provenance(repo_root, click_dir=click_dir)
    click_path = Path(provenance.local_checkout_path)
    src_dir = click_path / "src" / "click"
    tests_dir = click_path / "tests"

    if not src_dir.exists():
        raise FileNotFoundError(f"Click source directory missing: {src_dir}")

    modules: List[ModuleAnalysis] = []
    total_lines = 0

    for py_file in sorted(src_dir.glob("*.py")):
        text = py_file.read_text(encoding="utf-8")
        line_count = len(text.splitlines())
        total_lines += line_count
        tree = ast.parse(text, filename=str(py_file))

        classes: List[str] = []
        functions: List[str] = []
        methods_by_class: Dict[str, List[str]] = {}

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                classes.append(node.name)
                methods_by_class[node.name] = [
                    item.name
                    for item in node.body
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                ]
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(node.name)

        modules.append(
            ModuleAnalysis(
                relpath=str(py_file.relative_to(click_path)),
                line_count=line_count,
                classes=classes,
                functions=functions,
                methods_by_class=methods_by_class,
            )
        )

    test_files = sorted(tests_dir.glob("test_*.py")) if tests_dir.exists() else []
    return RepositoryAnalysis(
        provenance=provenance,
        source_module_count=len(modules),
        test_file_count=len(test_files),
        total_source_lines=total_lines,
        modules=modules,
    )
