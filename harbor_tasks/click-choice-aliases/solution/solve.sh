#!/usr/bin/env bash
set -euo pipefail

# Oracle reference solution for click-choice-aliases
REPO_DIR="${CLICK_REPO_DIR:-/workspace/click}"
PYTHON_BIN="${CLICK_PYTHON_BIN:-python3}"

export CLICK_REPO_DIR="$REPO_DIR"
"$PYTHON_BIN" - <<'PYEOF'
import os
from pathlib import Path

repo_dir = Path(os.environ["CLICK_REPO_DIR"]).resolve()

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

PYEOF
