# Feature Request: Structured Assertion & Parsing Helpers on `click.testing.Result`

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
