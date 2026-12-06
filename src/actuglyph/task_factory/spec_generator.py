"""Task specification, test suite, and oracle solution generator for Click 8.5.1."""

from __future__ import annotations

from typing import Dict, List

from .models import RepositoryProvenance, TaskCandidate, TaskSpecification


def _wrap_python_solve_sh(python_body: str, task_id: str) -> str:
    return f'''#!/usr/bin/env bash
set -euo pipefail

# Oracle reference solution for {task_id}
REPO_DIR="${{CLICK_REPO_DIR:-/workspace/click}}"
PYTHON_BIN="${{CLICK_PYTHON_BIN:-python3}}"

export CLICK_REPO_DIR="$REPO_DIR"
"$PYTHON_BIN" - <<'PYEOF'
import os
from pathlib import Path

repo_dir = Path(os.environ["CLICK_REPO_DIR"]).resolve()
{python_body}
PYEOF
'''


def _spec_choice_aliases(provenance: RepositoryProvenance) -> TaskSpecification:
    instruction_md = """# Feature Request: Alias Support for `click.Choice`

## Repository Context
- Repository: `pallets/click` (version `8.5.1`, base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- Target file: `src/click/types.py` (`class Choice`)

## Objective
Extend `click.Choice` to accept an optional `aliases` mapping that maps shorthand alias strings to canonical choice values.

## Requirements
1. **Constructor Signature:**
   Update `Choice.__init__` to accept:
   ```python
   def __init__(
       self,
       choices: cabc.Iterable[_ValueT_co],
       case_sensitive: bool = True,
       aliases: cabc.Mapping[str, _ValueT_co] | None = None,
   ) -> None:
   ```
   Store a normalized dictionary copy on `self.aliases: dict[str, _ValueT_co]` (defaulting to `{}` when `aliases is None`).

2. **Alias Validation at Initialization:**
   - Every target value in `aliases.values()` must exist in `self.choices`. If an alias maps to a value not in `self.choices`, raise `ValueError`.
   - Every alias key must be a non-empty `str`; otherwise raise `ValueError`.

3. **Conversion Behavior (`Choice.convert`):**
   - When converting input `value`, first match against canonical choices as before (respecting `self.case_sensitive` and `ctx.token_normalize_func`).
   - If no canonical choice matches, normalize `value` via `self.normalize_choice(choice=value, ctx=ctx)` and compare against normalized alias keys (`self.normalize_choice(choice=alias, ctx=ctx)`).
   - If an alias matches, return its canonical target value from `self.choices`.
   - If neither canonical choices nor aliases match, call `self.fail(self.get_invalid_choice_message(value=value, ctx=ctx), param=param, ctx=ctx)`.

4. **Introspection (`Choice.to_info_dict`):**
   - Include `"aliases": dict(self.aliases)` in the returned dictionary.

5. **Shell Completion (`Choice.shell_complete`):**
   - Return `CompletionItem` entries for matching canonical choices followed by matching alias keys (preserving `case_sensitive` filtering and avoiding duplicates).

6. **Backwards Compatibility:**
   - All existing `Choice` behavior when `aliases` is omitted or `None` must remain unchanged.
"""

    test_outputs_py = '''import pytest
import click
from click.testing import CliRunner


def test_choice_alias_converts_to_canonical_value():
    @click.command()
    @click.option(
        "--answer",
        type=click.Choice(["yes", "no", "maybe"], aliases={"y": "yes", "n": "no"}),
    )
    def cli(answer):
        click.echo(f"answer={answer}")

    runner = CliRunner()
    assert runner.invoke(cli, ["--answer", "y"]).output.strip() == "answer=yes"
    assert runner.invoke(cli, ["--answer", "n"]).output.strip() == "answer=no"
    assert runner.invoke(cli, ["--answer", "maybe"]).output.strip() == "answer=maybe"


def test_choice_alias_case_insensitive():
    c = click.Choice(
        ["production", "staging"],
        case_sensitive=False,
        aliases={"prod": "production", "stg": "staging"},
    )
    assert c.convert("PROD", None, None) == "production"
    assert c.convert("StG", None, None) == "staging"


def test_choice_alias_case_sensitive_rejects_wrong_case():
    c = click.Choice(
        ["production", "staging"],
        case_sensitive=True,
        aliases={"prod": "production"},
    )
    assert c.convert("prod", None, None) == "production"
    with pytest.raises(click.BadParameter):
        c.convert("PROD", None, None)


def test_choice_alias_invalid_target_raises_value_error():
    with pytest.raises(ValueError):
        click.Choice(["yes", "no"], aliases={"m": "maybe"})


def test_choice_alias_empty_key_raises_value_error():
    with pytest.raises(ValueError):
        click.Choice(["yes", "no"], aliases={"": "yes"})


def test_choice_alias_to_info_dict():
    c = click.Choice(["yes", "no"], aliases={"y": "yes"})
    info = c.to_info_dict()
    assert info["aliases"] == {"y": "yes"}
    assert info["choices"] == ("yes", "no")


def test_choice_alias_shell_complete():
    c = click.Choice(["production", "staging"], aliases={"prod": "production", "stg": "staging"})
    cmd = click.Command("cli", params=[click.Option(["--env"], type=c)])
    ctx = click.Context(cmd)
    values = [item.value for item in c.shell_complete(ctx, cmd.params[0], "p")]
    assert "production" in values
    assert "prod" in values
    assert "staging" not in values
'''

    solve_body = r'''
target = repo_dir / "src" / "click" / "types.py"
src = target.read_text(encoding="utf-8")

if "self.aliases" not in src:
    old_info_1 = """    class ChoiceInfoDict(ParamTypeInfoDict, t.Generic[_ValueT_co]):
        choices: tuple[_ValueT_co, ...]
        case_sensitive: bool"""
    new_info_1 = """    class ChoiceInfoDict(ParamTypeInfoDict, t.Generic[_ValueT_co]):
        choices: tuple[_ValueT_co, ...]
        case_sensitive: bool
        aliases: dict[str, _ValueT_co]"""
    assert old_info_1 in src, "ChoiceInfoDict typing block not found"
    src = src.replace(old_info_1, new_info_1, 1)

    old_info_2 = """    class ChoiceInfoDict(ParamTypeInfoDict):
        choices: tuple[t.Any, ...]
        case_sensitive: bool"""
    new_info_2 = """    class ChoiceInfoDict(ParamTypeInfoDict):
        choices: tuple[t.Any, ...]
        case_sensitive: bool
        aliases: dict[str, t.Any]"""
    assert old_info_2 in src, "ChoiceInfoDict runtime block not found"
    src = src.replace(old_info_2, new_info_2, 1)

    old_init = """    choices: tuple[_ValueT_co, ...]
    case_sensitive: bool

    def __init__(
        self, choices: cabc.Iterable[_ValueT_co], case_sensitive: bool = True
    ) -> None:
        self.choices = tuple(choices)
        self.case_sensitive = case_sensitive

    def to_info_dict(self) -> ChoiceInfoDict[_ValueT_co]:
        return {
            "choices": self.choices,
            "case_sensitive": self.case_sensitive,
            **super().to_info_dict(),
        }"""
    new_init = """    choices: tuple[_ValueT_co, ...]
    case_sensitive: bool
    aliases: dict[str, _ValueT_co]

    def __init__(
        self,
        choices: cabc.Iterable[_ValueT_co],
        case_sensitive: bool = True,
        aliases: cabc.Mapping[str, _ValueT_co] | None = None,
    ) -> None:
        self.choices = tuple(choices)
        self.case_sensitive = case_sensitive
        validated_aliases: dict[str, _ValueT_co] = {}
        if aliases is not None:
            for alias_key, target_val in aliases.items():
                if not isinstance(alias_key, str) or not alias_key:
                    raise ValueError(f"Alias key must be a non-empty string, got {alias_key!r}.")
                if target_val not in self.choices:
                    raise ValueError(
                        f"Alias {alias_key!r} targets {target_val!r}, which is not in choices {self.choices!r}."
                    )
                validated_aliases[alias_key] = target_val
        self.aliases = validated_aliases

    def to_info_dict(self) -> ChoiceInfoDict[_ValueT_co]:
        return {
            "choices": self.choices,
            "case_sensitive": self.case_sensitive,
            "aliases": dict(self.aliases),
            **super().to_info_dict(),
        }"""
    assert old_init in src, "Choice.__init__ block not found"
    src = src.replace(old_init, new_init, 1)

    old_convert = """        except StopIteration:
            self.fail(
                self.get_invalid_choice_message(value=value, ctx=ctx),
                param=param,
                ctx=ctx,
            )"""
    new_convert = """        except StopIteration:
            for alias_key, target_val in self.aliases.items():
                if self.normalize_choice(choice=alias_key, ctx=ctx) == normed_value:
                    return target_val
            self.fail(
                self.get_invalid_choice_message(value=value, ctx=ctx),
                param=param,
                ctx=ctx,
            )"""
    assert old_convert in src, "Choice.convert block not found"
    src = src.replace(old_convert, new_convert, 1)

    old_complete = """        str_choices = [self.normalize_choice(choice, ctx) for choice in self.choices]
        if self.case_sensitive:
            matched = (c for c in str_choices if c.startswith(incomplete))
        else:
            incomplete = incomplete.lower()
            matched = (c for c in str_choices if c.lower().startswith(incomplete))

        return [CompletionItem(c) for c in matched]"""
    new_complete = """        candidates = [self.normalize_choice(choice, ctx) for choice in self.choices]
        for alias_key in self.aliases:
            norm_alias = self.normalize_choice(alias_key, ctx)
            if norm_alias not in candidates:
                candidates.append(norm_alias)
        if self.case_sensitive:
            matched = (c for c in candidates if c.startswith(incomplete))
        else:
            incomplete = incomplete.lower()
            matched = (c for c in candidates if c.lower().startswith(incomplete))

        return [CompletionItem(c) for c in matched]"""
    assert old_complete in src, "Choice.shell_complete block not found"
    src = src.replace(old_complete, new_complete, 1)

    target.write_text(src, encoding="utf-8")
'''

    broken_patch_py = '''
from pathlib import Path
import os
p = Path(os.environ["CLICK_REPO_DIR"]) / "src" / "click" / "types.py"
src = p.read_text(encoding="utf-8")
# Deliberately broken: accepts aliases kwarg but ignores it completely
src = src.replace(
    "def __init__(\\n        self, choices: cabc.Iterable[_ValueT_co], case_sensitive: bool = True\\n    ) -> None:",
    "def __init__(\\n        self, choices: cabc.Iterable[_ValueT_co], case_sensitive: bool = True, aliases=None\\n    ) -> None:",
    1,
)
p.write_text(src, encoding="utf-8")
'''

    return TaskSpecification(
        task_id="click-choice-aliases",
        title="Choice Parameter Aliases Support",
        category="parameter-types",
        difficulty="medium",
        target_module="src/click/types.py",
        target_symbol="Choice",
        summary="Add first-class alias mapping (`aliases`) to `click.Choice`.",
        tags=["click", "types", "choice", "feature"],
        instruction_md=instruction_md,
        test_outputs_py=test_outputs_py,
        fail_to_pass=[
            "test_outputs.py::test_choice_alias_converts_to_canonical_value",
            "test_outputs.py::test_choice_alias_case_insensitive",
            "test_outputs.py::test_choice_alias_case_sensitive_rejects_wrong_case",
            "test_outputs.py::test_choice_alias_invalid_target_raises_value_error",
            "test_outputs.py::test_choice_alias_empty_key_raises_value_error",
            "test_outputs.py::test_choice_alias_to_info_dict",
            "test_outputs.py::test_choice_alias_shell_complete",
        ],
        pass_to_pass=[
            "tests/test_options.py",
            "tests/test_arguments.py",
        ],
        regression_test_files=["tests/test_options.py", "tests/test_arguments.py"],
        solve_sh=_wrap_python_solve_sh(solve_body, "click-choice-aliases"),
        broken_patch_py=broken_patch_py,
        provenance=provenance,
    )


def _spec_group_aliases(provenance: RepositoryProvenance) -> TaskSpecification:
    instruction_md = """# Feature Request: First-Class Subcommand Aliases on `click.Group`

## Repository Context
- Repository: `pallets/click` (version `8.5.1`, base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- Target file: `src/click/core.py` (`class Group`)

## Objective
Add first-class subcommand alias support to `click.Group` so subcommands can be registered with one or more short aliases, invoked by alias, displayed cleanly in `--help`, and inspected via `to_info_dict()`.

## Requirements
1. **Alias Storage:**
   Initialize `self._command_aliases: dict[str, str] = {}` on `Group.__init__` mapping each alias string to its canonical subcommand name.

2. **`Group.add_command` Signature:**
   ```python
   def add_command(
       self,
       cmd: Command,
       name: str | None = None,
       aliases: cabc.Sequence[str] | None = None,
   ) -> None:
   ```
   - Register each alias in `aliases` pointing to `name`.
   - Raise `ValueError` if an alias is empty, equals the canonical command name, collides with an already registered command name, or collides with an already registered alias pointing to a different command.

3. **`@group.command(..., aliases=...)` and `@group.group(..., aliases=...)`:**
   - Pop optional `aliases` from `kwargs` in `Group.command` and `Group.group` and forward it to `self.add_command(cmd, aliases=aliases)`.

4. **Resolution & Listing:**
   - `Group.get_command(ctx, cmd_name)` must look up `cmd_name` in `self.commands` first, and if not found, resolve `self._command_aliases.get(cmd_name)` to return the canonical `Command`.
   - `Group.list_commands(ctx)` must continue returning only sorted canonical command names (no duplicate entries for aliases).

5. **Help Formatting (`Group.format_commands`):**
   - For any command that has registered aliases, display its label in the Commands section as `<canonical> (<alias1>, <alias2>)` (preserving alias registration order), e.g., `deploy (d, dep)`.
   - Commands without aliases must render identically to Click 8.5.1.

6. **Introspection (`Group.to_info_dict`):**
   - Include `"command_aliases": dict(self._command_aliases)` in the returned info dict.
"""

    test_outputs_py = '''import pytest
import click
from click.testing import CliRunner


def test_group_command_decorator_aliases_invoke():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d", "dep"])
    @click.argument("target")
    def deploy(target):
        """Deploy the application."""
        click.echo(f"deploying:{target}")

    runner = CliRunner()
    assert runner.invoke(cli, ["deploy", "prod"]).output.strip() == "deploying:prod"
    assert runner.invoke(cli, ["d", "prod"]).output.strip() == "deploying:prod"
    assert runner.invoke(cli, ["dep", "staging"]).output.strip() == "deploying:staging"


def test_group_add_command_aliases_and_list_commands_no_duplicates():
    cli = click.Group()

    @click.command()
    def status():
        """Show status."""
        click.echo("ok")

    cli.add_command(status, aliases=["st", "s"])
    ctx = click.Context(cli)
    assert cli.list_commands(ctx) == ["status"]
    assert cli.get_command(ctx, "st") is status
    assert cli.get_command(ctx, "s") is status


def test_group_help_displays_aliases():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d", "dep"])
    def deploy():
        """Deploy app."""

    @cli.command()
    def check():
        """Run checks."""

    runner = CliRunner()
    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert "deploy (d, dep)" in res.output
    assert "check (" not in res.output


def test_group_alias_collision_raises_value_error():
    cli = click.Group()

    @click.command()
    def build():
        pass

    @click.command()
    def bundle():
        pass

    cli.add_command(build, aliases=["b"])
    with pytest.raises(ValueError):
        cli.add_command(bundle, aliases=["b"])

    with pytest.raises(ValueError):
        cli.add_command(bundle, aliases=["build"])


def test_group_alias_empty_or_self_raises_value_error():
    cli = click.Group()

    @click.command()
    def run():
        pass

    with pytest.raises(ValueError):
        cli.add_command(run, aliases=[""])

    with pytest.raises(ValueError):
        cli.add_command(run, aliases=["run"])


def test_group_to_info_dict_exposes_command_aliases():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["co"])
    def checkout():
        pass

    ctx = click.Context(cli)
    info = cli.to_info_dict(ctx)
    assert info["command_aliases"] == {"co": "checkout"}
'''

    solve_body = r'''
target = repo_dir / "src" / "click" / "core.py"
src = target.read_text(encoding="utf-8")

if "_command_aliases" not in src:
    old_group_cmds = """        #: The registered subcommands by their exported names.
        self.commands = commands"""
    new_group_cmds = """        #: The registered subcommands by their exported names.
        self.commands = commands
        self._command_aliases: dict[str, str] = {}"""
    assert old_group_cmds in src, "Group.commands init not found"
    src = src.replace(old_group_cmds, new_group_cmds, 1)

    old_info = """        info_dict.update(commands=commands, chain=self.chain)
        return info_dict"""
    new_info = """        info_dict.update(
            commands=commands,
            chain=self.chain,
            command_aliases=dict(self._command_aliases),
        )
        return info_dict"""
    assert old_info in src, "Group.to_info_dict update not found"
    src = src.replace(old_info, new_info, 1)

    old_add = """    def add_command(self, cmd: Command, name: str | None = None) -> None:
        \"\"\"Registers another :class:`Command` with this group.  If the name
        is not provided, the name of the command is used.
        \"\"\"
        name = name or cmd.name
        if name is None:
            raise TypeError("Command has no name.")
        _check_nested_chain(self, name, cmd, register=True)
        self.commands[name] = cmd"""
    new_add = """    def add_command(
        self,
        cmd: Command,
        name: str | None = None,
        aliases: cabc.Sequence[str] | None = None,
    ) -> None:
        \"\"\"Registers another :class:`Command` with this group.  If the name
        is not provided, the name of the command is used.
        \"\"\"
        name = name or cmd.name
        if name is None:
            raise TypeError("Command has no name.")
        _check_nested_chain(self, name, cmd, register=True)
        if aliases is not None:
            for alias in aliases:
                if not isinstance(alias, str) or not alias:
                    raise ValueError(f"Command alias must be a non-empty string, got {alias!r}.")
                if alias == name:
                    raise ValueError(f"Alias {alias!r} cannot match canonical command name {name!r}.")
                if alias in self.commands:
                    raise ValueError(f"Alias {alias!r} collides with existing command {alias!r}.")
                existing = self._command_aliases.get(alias)
                if existing is not None and existing != name:
                    raise ValueError(
                        f"Alias {alias!r} is already registered for command {existing!r}."
                    )
        self.commands[name] = cmd
        if aliases is not None:
            for alias in aliases:
                self._command_aliases[alias] = name"""
    assert old_add in src, "Group.add_command not found"
    src = src.replace(old_add, new_add, 1)

    old_cmd_dec = """        def decorator(f: t.Callable[..., t.Any]) -> Command:
            cmd: Command = command(*args, **kwargs)(f)
            self.add_command(cmd)
            return cmd"""
    new_cmd_dec = """        aliases = kwargs.pop("aliases", None)

        def decorator(f: t.Callable[..., t.Any]) -> Command:
            cmd: Command = command(*args, **kwargs)(f)
            self.add_command(cmd, aliases=aliases)
            return cmd"""
    assert old_cmd_dec in src, "Group.command decorator not found"
    src = src.replace(old_cmd_dec, new_cmd_dec, 1)

    old_grp_dec = """        def decorator(f: t.Callable[..., t.Any]) -> Group:
            cmd: Group = group(*args, **kwargs)(f)
            self.add_command(cmd)
            return cmd"""
    new_grp_dec = """        aliases = kwargs.pop("aliases", None)

        def decorator(f: t.Callable[..., t.Any]) -> Group:
            cmd: Group = group(*args, **kwargs)(f)
            self.add_command(cmd, aliases=aliases)
            return cmd"""
    assert old_grp_dec in src, "Group.group decorator not found"
    src = src.replace(old_grp_dec, new_grp_dec, 1)

    old_get_cmd = """    def get_command(self, ctx: Context, cmd_name: str) -> Command | None:
        \"\"\"Given a context and a command name, this returns a :class:`Command`
        object if it exists or returns ``None``.
        \"\"\"
        return self.commands.get(cmd_name)"""
    new_get_cmd = """    def get_command(self, ctx: Context, cmd_name: str) -> Command | None:
        \"\"\"Given a context and a command name, this returns a :class:`Command`
        object if it exists or returns ``None``.
        \"\"\"
        cmd = self.commands.get(cmd_name)
        if cmd is not None:
            return cmd
        canonical = self._command_aliases.get(cmd_name)
        if canonical is not None:
            return self.commands.get(canonical)
        return None"""
    assert old_get_cmd in src, "Group.get_command not found"
    src = src.replace(old_get_cmd, new_get_cmd, 1)

    old_fmt = """        # allow for 3 times the default spacing
        if len(commands):
            limit = formatter.width - 6 - max(len(cmd[0]) for cmd in commands)

            rows = []
            for subcommand, cmd in commands:
                help = cmd.get_short_help_str(limit)
                rows.append((subcommand, help))"""
    new_fmt = """        # allow for 3 times the default spacing
        if len(commands):
            labels = []
            for subcommand, cmd in commands:
                cmd_aliases = [
                    alias
                    for alias, target in self._command_aliases.items()
                    if target == subcommand
                ]
                label = (
                    f"{subcommand} ({', '.join(cmd_aliases)})"
                    if cmd_aliases
                    else subcommand
                )
                labels.append((label, cmd))

            limit = formatter.width - 6 - max(len(lbl) for lbl, _ in labels)

            rows = []
            for label, cmd in labels:
                help = cmd.get_short_help_str(limit)
                rows.append((label, help))"""
    assert old_fmt in src, "Group.format_commands not found"
    src = src.replace(old_fmt, new_fmt, 1)

    target.write_text(src, encoding="utf-8")
'''

    broken_patch_py = '''
from pathlib import Path
import os
p = Path(os.environ["CLICK_REPO_DIR"]) / "src" / "click" / "core.py"
src = p.read_text(encoding="utf-8")
src = src.replace(
    "def add_command(self, cmd: Command, name: str | None = None) -> None:",
    "def add_command(self, cmd: Command, name: str | None = None, aliases=None) -> None:",
    1,
)
p.write_text(src, encoding="utf-8")
'''

    return TaskSpecification(
        task_id="click-group-aliases",
        title="Group Subcommand Aliases",
        category="command-routing",
        difficulty="medium",
        target_module="src/click/core.py",
        target_symbol="Group",
        summary="Add declarative command aliases to `click.Group`.",
        tags=["click", "group", "routing", "feature"],
        instruction_md=instruction_md,
        test_outputs_py=test_outputs_py,
        fail_to_pass=[
            "test_outputs.py::test_group_command_decorator_aliases_invoke",
            "test_outputs.py::test_group_add_command_aliases_and_list_commands_no_duplicates",
            "test_outputs.py::test_group_help_displays_aliases",
            "test_outputs.py::test_group_alias_collision_raises_value_error",
            "test_outputs.py::test_group_alias_empty_or_self_raises_value_error",
            "test_outputs.py::test_group_to_info_dict_exposes_command_aliases",
        ],
        pass_to_pass=[
            "tests/test_commands.py",
            "tests/test_basic.py",
        ],
        regression_test_files=["tests/test_commands.py", "tests/test_basic.py"],
        solve_sh=_wrap_python_solve_sh(solve_body, "click-group-aliases"),
        broken_patch_py=broken_patch_py,
        provenance=provenance,
    )


def _spec_option_mutual_exclusion(provenance: RepositoryProvenance) -> TaskSpecification:
    instruction_md = """# Feature Request: Declarative Mutually Exclusive Options (`mutually_exclusive_with`)

## Repository Context
- Repository: `pallets/click` (version `8.5.1`, base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- Target file: `src/click/core.py` (`class Option` and `Command.parse_args`)

## Objective
Add declarative mutual exclusion support to `click.Option` via a `mutually_exclusive_with` parameter, enforced automatically during `Command.parse_args()`.

## Requirements
1. **`Option.__init__` Parameter:**
   Accept `mutually_exclusive_with: cabc.Sequence[str] | None = None` on `Option.__init__` (which also flows through `@click.option(...)`).
   - Store `self.mutually_exclusive_with: tuple[str, ...] = tuple(mutually_exclusive_with or ())`.
   - Each entry in `mutually_exclusive_with` is the parameter name (e.g. `"yaml_out"` or `"json"`).

2. **Runtime Validation in `Command.parse_args`:**
   - After all parameters are processed in `Command.parse_args`, if `not ctx.resilient_parsing`, check every `Option` with a non-empty `mutually_exclusive_with`.
   - An option counts as **explicitly provided** if and only if its `ctx.get_parameter_source(opt.name)` is not `None` and `< ParameterSource.DEFAULT_MAP` (i.e. `PROMPT`, `COMMANDLINE`, or `ENVIRONMENT` — default values and `default_map` values must NOT trigger a conflict).
   - If an option `A` is explicitly provided AND any option `B` listed in `A.mutually_exclusive_with` is also explicitly provided, raise `click.UsageError` via `ctx.fail(...)` with a message containing both options' error hints (e.g. `f"Illegal usage: {opt.get_error_hint(ctx)} is mutually exclusive with {other_hint}."`).

3. **Introspection (`Option.to_info_dict`):**
   - Include `"mutually_exclusive_with": list(self.mutually_exclusive_with)` in `Option.to_info_dict()`.

4. **Backwards Compatibility:**
   - Options without `mutually_exclusive_with` behave identically to Click 8.5.1.
"""

    test_outputs_py = '''import click
from click.testing import CliRunner


def test_mutually_exclusive_options_reject_both_from_cli():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, mutually_exclusive_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, mutually_exclusive_with=["as_json"])
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json},yaml={as_yaml}")

    runner = CliRunner()
    res = runner.invoke(cli, ["--json", "--yaml"])
    assert res.exit_code == 2
    assert "mutually exclusive" in res.output.lower()
    assert "--json" in res.output
    assert "--yaml" in res.output


def test_mutually_exclusive_options_allow_single_option():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, mutually_exclusive_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, mutually_exclusive_with=["as_json"])
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json},yaml={as_yaml}")

    runner = CliRunner()
    res1 = runner.invoke(cli, ["--json"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "json=True,yaml=False"

    res2 = runner.invoke(cli, ["--yaml"])
    assert res2.exit_code == 0
    assert res2.output.strip() == "json=False,yaml=True"


def test_mutually_exclusive_ignores_defaults():
    @click.command()
    @click.option("--host", default="localhost", mutually_exclusive_with=["socket"])
    @click.option("--socket", default="/tmp/app.sock", mutually_exclusive_with=["host"])
    def cli(host, socket):
        click.echo(f"{host}|{socket}")

    runner = CliRunner()
    # Neither passed explicitly -> defaults must not conflict
    res0 = runner.invoke(cli, [])
    assert res0.exit_code == 0
    # Only one passed explicitly -> other is still from DEFAULT -> no conflict
    res1 = runner.invoke(cli, ["--host", "127.0.0.1"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "127.0.0.1|/tmp/app.sock"
    # Both passed explicitly -> conflict
    res2 = runner.invoke(cli, ["--host", "127.0.0.1", "--socket", "/tmp/x.sock"])
    assert res2.exit_code == 2


def test_mutually_exclusive_detects_envvar_conflict():
    @click.command()
    @click.option("--token", envvar="APP_TOKEN", mutually_exclusive_with=["password"])
    @click.option("--password", envvar="APP_PASS", mutually_exclusive_with=["token"])
    def cli(token, password):
        click.echo("ok")

    runner = CliRunner()
    res = runner.invoke(cli, ["--password", "secret"], env={"APP_TOKEN": "tok123"})
    assert res.exit_code == 2
    assert "mutually exclusive" in res.output.lower()


def test_mutually_exclusive_unidirectional_declaration():
    @click.command()
    @click.option("--fast", is_flag=True, mutually_exclusive_with=["thorough"])
    @click.option("--thorough", is_flag=True)
    def cli(fast, thorough):
        click.echo("ok")

    runner = CliRunner()
    res = runner.invoke(cli, ["--fast", "--thorough"])
    assert res.exit_code == 2


def test_mutually_exclusive_to_info_dict():
    opt = click.Option(["--json"], is_flag=True, mutually_exclusive_with=["yaml"])
    info = opt.to_info_dict()
    assert info["mutually_exclusive_with"] == ["yaml"]
'''

    solve_body = r'''
target = repo_dir / "src" / "click" / "core.py"
src = target.read_text(encoding="utf-8")

if "mutually_exclusive_with" not in src:
    old_parse_block = """        for name, value in ctx.params.items():
            if value is UNSET:
                ctx.params[name] = None

        if args and not ctx.allow_extra_args and not ctx.resilient_parsing:"""
    new_parse_block = """        for name, value in ctx.params.items():
            if value is UNSET:
                ctx.params[name] = None

        if not ctx.resilient_parsing:
            params_by_name = {
                p.name: p for p in self.get_params(ctx) if p.name
            }
            for param in self.get_params(ctx):
                if (
                    isinstance(param, Option)
                    and param.mutually_exclusive_with
                ):
                    src_a = ctx.get_parameter_source(param.name)
                    if src_a is not None and src_a < ParameterSource.DEFAULT_MAP:
                        for other_name in param.mutually_exclusive_with:
                            src_b = ctx.get_parameter_source(other_name)
                            if src_b is not None and src_b < ParameterSource.DEFAULT_MAP:
                                other_param = params_by_name.get(other_name)
                                other_hint = (
                                    other_param.get_error_hint(ctx)
                                    if other_param is not None
                                    else f"'{other_name}'"
                                )
                                ctx.fail(
                                    f"Illegal usage: {param.get_error_hint(ctx)} is mutually exclusive with {other_hint}."
                                )

        if args and not ctx.allow_extra_args and not ctx.resilient_parsing:"""
    assert old_parse_block in src, "Command.parse_args block not found"
    src = src.replace(old_parse_block, new_parse_block, 1)

    old_opt_attrs = """    show_choices: bool
    show_envvar: bool

    def __init__(
        self,
        param_decls: cabc.Sequence[str] | None = None,
        show_default: bool | str | None = None,
        prompt: bool | str = False,
        confirmation_prompt: bool | str = False,
        prompt_required: bool = True,
        hide_input: bool = False,
        is_flag: bool | None = None,
        flag_value: t.Any = UNSET,
        multiple: bool = False,
        count: bool = False,
        allow_from_autoenv: bool = True,
        type: types.ParamType[t.Any] | t.Any | None = None,
        help: str | None = None,
        hidden: bool = False,
        show_choices: bool = True,
        show_envvar: bool = False,
        deprecated: bool | str = False,
        **attrs: t.Any,
    ) -> None:"""
    new_opt_attrs = """    show_choices: bool
    show_envvar: bool
    mutually_exclusive_with: tuple[str, ...]

    def __init__(
        self,
        param_decls: cabc.Sequence[str] | None = None,
        show_default: bool | str | None = None,
        prompt: bool | str = False,
        confirmation_prompt: bool | str = False,
        prompt_required: bool = True,
        hide_input: bool = False,
        is_flag: bool | None = None,
        flag_value: t.Any = UNSET,
        multiple: bool = False,
        count: bool = False,
        allow_from_autoenv: bool = True,
        type: types.ParamType[t.Any] | t.Any | None = None,
        help: str | None = None,
        hidden: bool = False,
        show_choices: bool = True,
        show_envvar: bool = False,
        deprecated: bool | str = False,
        mutually_exclusive_with: cabc.Sequence[str] | None = None,
        **attrs: t.Any,
    ) -> None:"""
    assert old_opt_attrs in src, "Option.__init__ signature not found"
    src = src.replace(old_opt_attrs, new_opt_attrs, 1)

    old_opt_assign = """        self.show_choices = show_choices
        self.show_envvar = show_envvar"""
    new_opt_assign = """        self.show_choices = show_choices
        self.show_envvar = show_envvar
        self.mutually_exclusive_with = tuple(mutually_exclusive_with or ())"""
    assert old_opt_assign in src, "Option.__init__ assignment not found"
    src = src.replace(old_opt_assign, new_opt_assign, 1)

    old_opt_info = """            count=self.count,
            hidden=self.hidden,
        )
        return info_dict"""
    new_opt_info = """            count=self.count,
            hidden=self.hidden,
            mutually_exclusive_with=list(self.mutually_exclusive_with),
        )
        return info_dict"""
    assert old_opt_info in src, "Option.to_info_dict not found"
    src = src.replace(old_opt_info, new_opt_info, 1)

    target.write_text(src, encoding="utf-8")
'''

    broken_patch_py = '''
from pathlib import Path
import os
p = Path(os.environ["CLICK_REPO_DIR"]) / "src" / "click" / "core.py"
src = p.read_text(encoding="utf-8")
src = src.replace(
    "deprecated: bool | str = False,\\n        **attrs: t.Any,",
    "deprecated: bool | str = False,\\n        mutually_exclusive_with=None,\\n        **attrs: t.Any,",
    1,
)
p.write_text(src, encoding="utf-8")
'''

    return TaskSpecification(
        task_id="click-option-mutual-exclusion",
        title="Declarative Mutually Exclusive Options",
        category="option-validation",
        difficulty="hard",
        target_module="src/click/core.py",
        target_symbol="Option",
        summary="Add `mutually_exclusive_with` on `click.Option` with ParameterSource-aware validation.",
        tags=["click", "options", "validation", "feature"],
        instruction_md=instruction_md,
        test_outputs_py=test_outputs_py,
        fail_to_pass=[
            "test_outputs.py::test_mutually_exclusive_options_reject_both_from_cli",
            "test_outputs.py::test_mutually_exclusive_options_allow_single_option",
            "test_outputs.py::test_mutually_exclusive_ignores_defaults",
            "test_outputs.py::test_mutually_exclusive_detects_envvar_conflict",
            "test_outputs.py::test_mutually_exclusive_unidirectional_declaration",
            "test_outputs.py::test_mutually_exclusive_to_info_dict",
        ],
        pass_to_pass=[
            "tests/test_options.py",
            "tests/test_parser.py",
        ],
        regression_test_files=["tests/test_options.py", "tests/test_parser.py"],
        solve_sh=_wrap_python_solve_sh(solve_body, "click-option-mutual-exclusion"),
        broken_patch_py=broken_patch_py,
        provenance=provenance,
    )


def _spec_formatter_table(provenance: RepositoryProvenance) -> TaskSpecification:
    instruction_md = """# Feature Request: Multi-Column Table Writer on `click.HelpFormatter`

## Repository Context
- Repository: `pallets/click` (version `8.5.1`, base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- Target file: `src/click/formatting.py` (`class HelpFormatter`)

## Objective
Add `HelpFormatter.write_table(...)` to render cleanly aligned multi-column tables into the formatter buffer with ANSI-aware width calculation, indentation support, column alignment, and optional header separator rules.

## Requirements
1. **Method Signature:**
   ```python
   def write_table(
       self,
       headers: cabc.Sequence[str],
       rows: cabc.Iterable[cabc.Sequence[str]],
       *,
       col_spacing: int = 2,
       header_separator: str | None = "-",
       align: cabc.Sequence[str] | None = None,
   ) -> None:
   ```

2. **Validation:**
   - `headers` must be non-empty; otherwise raise `ValueError`.
   - Every row in `rows` must have `len(row) == len(headers)`; otherwise raise `ValueError`.
   - If `align` is provided, its length must equal `len(headers)` and every entry must be one of `"left"`, `"right"`, or `"center"`; otherwise raise `ValueError`. When `align is None`, default every column to `"left"`.

3. **Width & ANSI Handling:**
   - Compute each column's width as `max(term_len(cell) for cell in column)` across both `headers` and all `rows`.
   - Pad cells using visible width (`term_len(cell)`) so ANSI escape sequences do not break column alignment.

4. **Rendering Format:**
   - Prefix every emitted line with `" " * self.current_indent`.
   - Separate adjacent columns by `" " * col_spacing`.
   - Strip trailing spaces from each emitted line and terminate with `"\\n"`.
   - If `header_separator` is not `None` and non-empty, emit a separator row immediately beneath the header row where each column contains `(header_separator * width)[:width]`.
   - If `header_separator` is `None` or `""`, omit the separator row.
"""

    test_outputs_py = '''import pytest
import click


def test_write_table_basic_and_indentation():
    fmt = click.HelpFormatter(indent_increment=2)
    with fmt.section("Metrics"):
        fmt.write_table(
            ["Name", "Score"],
            [("alpha", "10"), ("beta-long", "100")],
            align=["left", "right"],
        )
    out = fmt.getvalue()
    lines = out.splitlines()
    assert lines[0] == "Metrics:"
    assert lines[1] == "  Name       Score"
    assert lines[2] == "  ---------  -----"
    assert lines[3] == "  alpha         10"
    assert lines[4] == "  beta-long    100"


def test_write_table_no_separator():
    fmt = click.HelpFormatter()
    fmt.write_table(["A", "B"], [("1", "2")], header_separator=None)
    lines = fmt.getvalue().splitlines()
    assert len(lines) == 2
    assert lines[0] == "A  B"
    assert lines[1] == "1  2"


def test_write_table_center_alignment():
    fmt = click.HelpFormatter()
    fmt.write_table(["Col"], [("x",), ("12345",)], align=["center"], header_separator=None)
    lines = fmt.getvalue().splitlines()
    assert lines[0] == " Col"
    assert lines[1] == "  x"
    assert lines[2] == "12345"


def test_write_table_ansi_aware_widths():
    fmt = click.HelpFormatter()
    styled = click.style("ok", fg="green")
    fmt.write_table(["Status", "Value"], [(styled, "42")], header_separator=None)
    lines = fmt.getvalue().splitlines()
    assert click.unstyle(lines[1]) == "ok      42"


def test_write_table_validation_errors():
    fmt = click.HelpFormatter()
    with pytest.raises(ValueError):
        fmt.write_table([], [])
    with pytest.raises(ValueError):
        fmt.write_table(["A", "B"], [("only-one",)])
    with pytest.raises(ValueError):
        fmt.write_table(["A", "B"], [("1", "2")], align=["left"])
    with pytest.raises(ValueError):
        fmt.write_table(["A"], [("1",)], align=["justify"])
'''

    solve_body = r'''
target = repo_dir / "src" / "click" / "formatting.py"
src = target.read_text(encoding="utf-8")

if "def write_table(" not in src:
    anchor = """    @contextmanager
    def section(self, name: str) -> cabc.Generator[None]:"""
    addition = """    def write_table(
        self,
        headers: cabc.Sequence[str],
        rows: cabc.Iterable[cabc.Sequence[str]],
        *,
        col_spacing: int = 2,
        header_separator: str | None = "-",
        align: cabc.Sequence[str] | None = None,
    ) -> None:
        \"\"\"Writes an aligned multi-column table into the buffer.\"\"\"
        header_list = [str(h) for h in headers]
        if not header_list:
            raise ValueError("headers must not be empty.")
        num_cols = len(header_list)

        row_list = [[str(cell) for cell in row] for row in rows]
        for idx, row in enumerate(row_list):
            if len(row) != num_cols:
                raise ValueError(
                    f"Row {idx} has {len(row)} columns, expected {num_cols}."
                )

        if align is None:
            alignments = ["left"] * num_cols
        else:
            alignments = list(align)
            if len(alignments) != num_cols:
                raise ValueError(
                    f"align has {len(alignments)} entries, expected {num_cols}."
                )
            for a in alignments:
                if a not in ("left", "right", "center"):
                    raise ValueError(
                        f"Invalid column alignment {a!r}; expected 'left', 'right', or 'center'."
                    )

        widths = [term_len(h) for h in header_list]
        for row in row_list:
            for col_idx, cell in enumerate(row):
                widths[col_idx] = max(widths[col_idx], term_len(cell))

        indent = " " * self.current_indent
        spacer = " " * col_spacing

        def _pad(text: str, width: int, mode: str) -> str:
            pad = max(width - term_len(text), 0)
            if mode == "right":
                return (" " * pad) + text
            if mode == "center":
                left = pad // 2
                right = pad - left
                return (" " * left) + text + (" " * right)
            return text + (" " * pad)

        def _emit(cells: cabc.Sequence[str]) -> None:
            formatted = spacer.join(
                _pad(cell, widths[i], alignments[i]) for i, cell in enumerate(cells)
            )
            self.write(f"{indent}{formatted}".rstrip(" ") + "\\n")

        _emit(header_list)
        if header_separator:
            sep_cells = [
                (header_separator * w)[:w] if w > 0 else "" for w in widths
            ]
            self.write(f"{indent}{spacer.join(sep_cells)}".rstrip(" ") + "\\n")

        for row in row_list:
            _emit(row)

    @contextmanager
    def section(self, name: str) -> cabc.Generator[None]:"""
    assert anchor in src, "HelpFormatter.section anchor not found"
    src = src.replace(anchor, addition, 1)
    target.write_text(src, encoding="utf-8")
'''

    broken_patch_py = '''
from pathlib import Path
import os
p = Path(os.environ["CLICK_REPO_DIR"]) / "src" / "click" / "formatting.py"
src = p.read_text(encoding="utf-8")
anchor = "    @contextmanager\\n    def section(self, name: str) -> cabc.Generator[None]:"
broken = "    def write_table(self, headers, rows, **kwargs):\\n        self.write('broken\\\\n')\\n\\n" + anchor
p.write_text(src.replace(anchor, broken, 1), encoding="utf-8")
'''

    return TaskSpecification(
        task_id="click-formatter-table",
        title="HelpFormatter Multi-Column Table Writer",
        category="formatting",
        difficulty="medium",
        target_module="src/click/formatting.py",
        target_symbol="HelpFormatter",
        summary="Add `HelpFormatter.write_table(...)` with ANSI-aware column widths and alignment.",
        tags=["click", "formatting", "help", "feature"],
        instruction_md=instruction_md,
        test_outputs_py=test_outputs_py,
        fail_to_pass=[
            "test_outputs.py::test_write_table_basic_and_indentation",
            "test_outputs.py::test_write_table_no_separator",
            "test_outputs.py::test_write_table_center_alignment",
            "test_outputs.py::test_write_table_ansi_aware_widths",
            "test_outputs.py::test_write_table_validation_errors",
        ],
        pass_to_pass=[
            "tests/test_formatting.py",
        ],
        regression_test_files=["tests/test_formatting.py"],
        solve_sh=_wrap_python_solve_sh(solve_body, "click-formatter-table"),
        broken_patch_py=broken_patch_py,
        provenance=provenance,
    )


def _spec_testing_result_helpers(provenance: RepositoryProvenance) -> TaskSpecification:
    instruction_md = """# Feature Request: Structured Assertion & Parsing Helpers on `click.testing.Result`

## Repository Context
- Repository: `pallets/click` (version `8.5.1`, base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- Target file: `src/click/testing.py` (`class Result`)

## Objective
Add three structured testing helpers to `click.testing.Result` to streamline assertions on JSON-emitting and multi-line CLI commands.

## Requirements
1. **`Result.lines` property:**
   - Returns `list[str]` equal to `self.output.splitlines()`.

2. **`Result.json(self, **kwargs: t.Any) -> t.Any` method:**
   - Parses `self.stdout` using `json.loads(self.stdout, **kwargs)` and returns the decoded Python object.
   - If `self.stdout` is not valid JSON, raises `ValueError` with a clear message including an excerpt of `self.stdout` (and chaining the original `json.JSONDecodeError`).

3. **`Result.assert_exit_code(self, expected: int = 0) -> Result` method:**
   - If `self.exit_code == expected`, returns `self` (allowing fluent chaining, e.g., `runner.invoke(cli).assert_exit_code(0).json()`).
   - Otherwise raises `AssertionError` with a diagnostic message containing `expected`, `self.exit_code`, `self.stdout`, `self.stderr`, and `self.exception` (if present).

4. **Backwards Compatibility:**
   - Existing `Result` attributes (`stdout`, `stderr`, `output`, `exit_code`, `exception`, `return_value`) must remain unchanged.
"""

    test_outputs_py = '''import json
import pytest
import click
from click.testing import CliRunner


def test_result_json_parses_stdout():
    @click.command()
    def cli():
        click.echo("diagnostic", err=True)
        click.echo(json.dumps({"ok": True, "count": 3}))

    runner = CliRunner()
    res = runner.invoke(cli)
    assert res.assert_exit_code(0) is res
    assert res.json() == {"ok": True, "count": 3}


def test_result_json_invalid_raises_value_error_with_context():
    @click.command()
    def cli():
        click.echo("not-json-output")

    runner = CliRunner()
    res = runner.invoke(cli)
    with pytest.raises(ValueError) as exc_info:
        res.json()
    assert "not-json-output" in str(exc_info.value)


def test_result_lines_property():
    @click.command()
    def cli():
        click.echo("first")
        click.echo("second")

    runner = CliRunner()
    res = runner.invoke(cli)
    assert res.lines == ["first", "second"]


def test_result_assert_exit_code_failure_includes_diagnostics():
    @click.command()
    def cli():
        click.echo("bad input", err=True)
        raise click.ClickException("boom")

    runner = CliRunner()
    res = runner.invoke(cli)
    with pytest.raises(AssertionError) as exc_info:
        res.assert_exit_code(0)
    msg = str(exc_info.value)
    assert "Expected exit code 0" in msg
    assert "got 1" in msg
    assert "bad input" in msg


def test_result_assert_exit_code_non_zero_match_and_chaining():
    @click.command()
    def cli():
        click.echo('{"status": "err"}')
        raise SystemExit(2)

    runner = CliRunner()
    data = runner.invoke(cli).assert_exit_code(2).json()
    assert data == {"status": "err"}
'''

    solve_body = r'''
target = repo_dir / "src" / "click" / "testing.py"
src = target.read_text(encoding="utf-8")

if "def assert_exit_code(" not in src:
    anchor = """    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>\""""
    addition = """    @property
    def lines(self) -> list[str]:
        \"\"\"The combined terminal output split into lines.\"\"\"
        return self.output.splitlines()

    def json(self, **kwargs: t.Any) -> t.Any:
        \"\"\"Parse ``self.stdout`` as JSON and return the decoded value.\"\"\"
        import json as _json

        try:
            return _json.loads(self.stdout, **kwargs)
        except _json.JSONDecodeError as exc:
            excerpt = self.stdout[:200]
            raise ValueError(
                f"Failed to parse CLI stdout as JSON: {exc}. Stdout excerpt: {excerpt!r}"
            ) from exc

    def assert_exit_code(self, expected: int = 0) -> Result:
        \"\"\"Assert that ``self.exit_code == expected`` and return ``self``.\"\"\"
        if self.exit_code != expected:
            parts = [
                f"Expected exit code {expected}, got {self.exit_code}.",
                f"stdout={self.stdout!r}",
                f"stderr={self.stderr!r}",
            ]
            if self.exception is not None:
                parts.append(f"exception={self.exception!r}")
            raise AssertionError(" ".join(parts))
        return self

    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>\""""
    assert anchor in src, "Result.__repr__ anchor not found"
    src = src.replace(anchor, addition, 1)
    target.write_text(src, encoding="utf-8")
'''

    broken_patch_py = '''
from pathlib import Path
import os
p = Path(os.environ["CLICK_REPO_DIR"]) / "src" / "click" / "testing.py"
src = p.read_text(encoding="utf-8")
anchor = "    def __repr__(self) -> str:"
broken = "    @property\\n    def lines(self):\\n        return []\\n\\n    def json(self, **kwargs):\\n        return None\\n\\n    def assert_exit_code(self, expected=0):\\n        return self\\n\\n" + anchor
p.write_text(src.replace(anchor, broken, 1), encoding="utf-8")
'''

    return TaskSpecification(
        task_id="click-testing-result-helpers",
        title="CliRunner Result Structured Helpers",
        category="testing-utilities",
        difficulty="easy",
        target_module="src/click/testing.py",
        target_symbol="Result",
        summary="Add `Result.json()`, `Result.lines`, and `Result.assert_exit_code()` helpers.",
        tags=["click", "testing", "clirunner", "feature"],
        instruction_md=instruction_md,
        test_outputs_py=test_outputs_py,
        fail_to_pass=[
            "test_outputs.py::test_result_json_parses_stdout",
            "test_outputs.py::test_result_json_invalid_raises_value_error_with_context",
            "test_outputs.py::test_result_lines_property",
            "test_outputs.py::test_result_assert_exit_code_failure_includes_diagnostics",
            "test_outputs.py::test_result_assert_exit_code_non_zero_match_and_chaining",
        ],
        pass_to_pass=[
            "tests/test_testing.py",
        ],
        regression_test_files=["tests/test_testing.py"],
        solve_sh=_wrap_python_solve_sh(solve_body, "click-testing-result-helpers"),
        broken_patch_py=broken_patch_py,
        provenance=provenance,
    )


SPEC_BUILDERS = {
    "click-choice-aliases": _spec_choice_aliases,
    "click-group-aliases": _spec_group_aliases,
    "click-option-mutual-exclusion": _spec_option_mutual_exclusion,
    "click-formatter-table": _spec_formatter_table,
    "click-testing-result-helpers": _spec_testing_result_helpers,
}


def generate_task_spec(
    candidate: TaskCandidate,
    provenance: RepositoryProvenance,
) -> TaskSpecification:
    builder = SPEC_BUILDERS.get(candidate.task_id)
    if builder is None:
        raise ValueError(f"Unsupported task candidate: {candidate.task_id}")
    return builder(provenance)


def list_supported_task_ids() -> List[str]:
    return list(SPEC_BUILDERS.keys())


def get_broken_patch_for_task(task_id: str, provenance: RepositoryProvenance) -> str:
    builder = SPEC_BUILDERS.get(task_id)
    if builder is None:
        raise ValueError(f"Unknown task_id: {task_id}")
    return builder(provenance).broken_patch_py
