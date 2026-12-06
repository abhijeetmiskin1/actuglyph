#!/usr/bin/env bash
set -euo pipefail

# Oracle reference solution for click-option-mutual-exclusion
REPO_DIR="${CLICK_REPO_DIR:-/workspace/click}"
PYTHON_BIN="${CLICK_PYTHON_BIN:-python3}"

export CLICK_REPO_DIR="$REPO_DIR"
"$PYTHON_BIN" - <<'PYEOF'
import os
from pathlib import Path

repo_dir = Path(os.environ["CLICK_REPO_DIR"]).resolve()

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

PYEOF
