"""Feature-slot discovery grounded in the analyzed pallets/click AST."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from .models import RepositoryAnalysis, TaskCandidate


def _read_module_source(analysis: RepositoryAnalysis, relpath: str) -> str:
    path = Path(analysis.provenance.local_checkout_path) / relpath
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def discover_candidates(analysis: RepositoryAnalysis) -> List[TaskCandidate]:
    """Discover 5 distinct, non-overlapping new-feature candidates on Click 8.5.1.

    Each candidate verifies via AST + source inspection that:
      1. The target module and symbol genuinely exist in the checked-out Click baseline.
      2. The proposed feature is genuinely absent in the unmodified baseline.
    """
    modules_by_path: Dict[str, object] = {m.relpath: m for m in analysis.modules}

    def _has_class(relpath: str, cls_name: str) -> bool:
        mod = modules_by_path.get(relpath)
        return bool(mod and cls_name in mod.classes)

    def _has_method(relpath: str, cls_name: str, method_name: str) -> bool:
        mod = modules_by_path.get(relpath)
        return bool(mod and method_name in mod.methods_by_class.get(cls_name, []))

    types_src = _read_module_source(analysis, "src/click/types.py")
    core_src = _read_module_source(analysis, "src/click/core.py")
    fmt_src = _read_module_source(analysis, "src/click/formatting.py")
    test_src = _read_module_source(analysis, "src/click/testing.py")

    candidates = [
        TaskCandidate(
            task_id="click-choice-aliases",
            title="Choice Parameter Aliases Support",
            category="parameter-types",
            difficulty="medium",
            target_module="src/click/types.py",
            target_symbol="Choice",
            summary="Add first-class alias mapping (`aliases`) to `click.Choice` with case-sensitivity, normalization, introspection, and shell completion support.",
            feature_rationale="CLIs frequently accept shorthand aliases (e.g. 'y' -> 'yes', 'prod' -> 'production') without duplicating canonical enum/choice handling.",
            existing_symbol_verified=_has_class("src/click/types.py", "Choice"),
            feature_absent_in_baseline="self.aliases" not in types_src,
            regression_test_files=["tests/test_options.py", "tests/test_arguments.py"],
            tags=["click", "types", "choice", "feature"],
        ),
        TaskCandidate(
            task_id="click-group-aliases",
            title="Group Subcommand Aliases",
            category="command-routing",
            difficulty="medium",
            target_module="src/click/core.py",
            target_symbol="Group",
            summary="Add declarative command aliases to `click.Group.add_command` and `@group.command(aliases=...)` with resolution, help display, collision checks, and introspection.",
            feature_rationale="Developers routinely subclass `click.Group` just to support short aliases like `co` for `checkout`; native support standardizes resolution and help rendering.",
            existing_symbol_verified=_has_method("src/click/core.py", "Group", "add_command"),
            feature_absent_in_baseline="_command_aliases" not in core_src,
            regression_test_files=["tests/test_commands.py", "tests/test_basic.py"],
            tags=["click", "group", "routing", "feature"],
        ),
        TaskCandidate(
            task_id="click-option-mutual-exclusion",
            title="Declarative Mutually Exclusive Options",
            category="option-validation",
            difficulty="hard",
            target_module="src/click/core.py",
            target_symbol="Option",
            summary="Add `mutually_exclusive_with` on `click.Option` enforced during `Command.parse_args()` only for explicitly supplied options (ignoring defaults).",
            feature_rationale="Mutually exclusive flags (e.g., `--json` vs `--yaml`) are one of the most requested CLI validation primitives and require ParameterSource-aware checking.",
            existing_symbol_verified=_has_class("src/click/core.py", "Option")
            and _has_method("src/click/core.py", "Command", "parse_args"),
            feature_absent_in_baseline="mutually_exclusive_with" not in core_src,
            regression_test_files=["tests/test_options.py", "tests/test_parser.py"],
            tags=["click", "options", "validation", "feature"],
        ),
        TaskCandidate(
            task_id="click-formatter-table",
            title="HelpFormatter Multi-Column Table Writer",
            category="formatting",
            difficulty="medium",
            target_module="src/click/formatting.py",
            target_symbol="HelpFormatter",
            summary="Add `HelpFormatter.write_table(headers, rows, *, col_spacing=2, header_separator='-', align=None)` with ANSI-aware column widths, alignment, and indentation.",
            feature_rationale="`HelpFormatter` currently supports only 2-column definition lists (`write_dl`); structured multi-column tables are needed for rich CLI help and status pages.",
            existing_symbol_verified=_has_class("src/click/formatting.py", "HelpFormatter"),
            feature_absent_in_baseline=not _has_method("src/click/formatting.py", "HelpFormatter", "write_table"),
            regression_test_files=["tests/test_formatting.py"],
            tags=["click", "formatting", "help", "feature"],
        ),
        TaskCandidate(
            task_id="click-testing-result-helpers",
            title="CliRunner Result Structured Helpers",
            category="testing-utilities",
            difficulty="easy",
            target_module="src/click/testing.py",
            target_symbol="Result",
            summary="Add `Result.json(**kwargs)`, `Result.lines`, and `Result.assert_exit_code(expected=0)` helpers to `click.testing.Result` with rich diagnostic messages.",
            feature_rationale="Testing JSON-emitting and multi-line Click CLIs requires repetitive boilerplate; first-class helpers on `Result` improve test clarity and failure diagnostics.",
            existing_symbol_verified=_has_class("src/click/testing.py", "Result"),
            feature_absent_in_baseline="def assert_exit_code" not in test_src,
            regression_test_files=["tests/test_testing.py"],
            tags=["click", "testing", "clirunner", "feature"],
        ),
    ]
    return candidates
