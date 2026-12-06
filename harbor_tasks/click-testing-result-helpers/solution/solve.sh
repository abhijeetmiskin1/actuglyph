#!/usr/bin/env bash
set -euo pipefail

# Oracle reference solution for click-testing-result-helpers
REPO_DIR="${CLICK_REPO_DIR:-/workspace/click}"
PYTHON_BIN="${CLICK_PYTHON_BIN:-python3}"

export CLICK_REPO_DIR="$REPO_DIR"
"$PYTHON_BIN" - <<'PYEOF'
import os
from pathlib import Path

repo_dir = Path(os.environ["CLICK_REPO_DIR"]).resolve()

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

PYEOF
