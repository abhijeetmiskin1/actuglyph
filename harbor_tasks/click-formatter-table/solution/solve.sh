#!/usr/bin/env bash
set -euo pipefail

# Oracle reference solution for click-formatter-table
REPO_DIR="${CLICK_REPO_DIR:-/workspace/click}"
PYTHON_BIN="${CLICK_PYTHON_BIN:-python3}"

export CLICK_REPO_DIR="$REPO_DIR"
"$PYTHON_BIN" - <<'PYEOF'
import os
from pathlib import Path

repo_dir = Path(os.environ["CLICK_REPO_DIR"]).resolve()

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

PYEOF
