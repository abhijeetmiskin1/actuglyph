# Feature Request: First-Class Subcommand Aliases on `click.Group`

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
