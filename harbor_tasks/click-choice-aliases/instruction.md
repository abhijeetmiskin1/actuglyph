# Feature Request: Alias Support for `click.Choice`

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
