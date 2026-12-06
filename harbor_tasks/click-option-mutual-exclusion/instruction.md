# Feature Request: Declarative Mutually Exclusive Options (`mutually_exclusive_with`)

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
