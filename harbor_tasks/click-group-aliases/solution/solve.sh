#!/usr/bin/env bash
set -euo pipefail

# Oracle reference solution for click-group-aliases
REPO_DIR="${CLICK_REPO_DIR:-/workspace/click}"
PYTHON_BIN="${CLICK_PYTHON_BIN:-python3}"

export CLICK_REPO_DIR="$REPO_DIR"
"$PYTHON_BIN" - <<'PYEOF'
import os
from pathlib import Path

repo_dir = Path(os.environ["CLICK_REPO_DIR"]).resolve()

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

PYEOF
