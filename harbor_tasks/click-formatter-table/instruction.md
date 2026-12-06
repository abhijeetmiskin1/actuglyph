# Feature Request: Multi-Column Table Writer on `click.HelpFormatter`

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
   - Strip trailing spaces from each emitted line and terminate with `"\n"`.
   - If `header_separator` is not `None` and non-empty, emit a separator row immediately beneath the header row where each column contains `(header_separator * width)[:width]`.
   - If `header_separator` is `None` or `""`, omit the separator row.
