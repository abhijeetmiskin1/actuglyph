"""Regression guard: public sample exports must never carry evaluator-only ground truth.

A previously published `submission_pack/samples/evaluator_private/` directory leaked
reference answers, certificates, and witnesses into the public tree. This test fails if
any JSONL sample under a public-facing sample directory regains those fields, and if a
public sample references an image that does not exist next to it.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PUBLIC_SAMPLE_DIRS = (
    REPO_ROOT / "submission_pack" / "samples" / "public",
    REPO_ROOT / "samples" / "public",
)

# Fields that disclose the hidden answer or the proof of it.
FORBIDDEN_PUBLIC_KEYS = frozenset(
    {
        "reference_answer",
        "valid_answers",
        "witness",
        "certificate",
        "primary_validation",
        "independent_validation",
        "signed_margin_mm",
        "world",
        "geometry_sha256",
        "question_sha256",
        "scene_sha256",
        "structural_signature",
    }
)


def _public_jsonl_files() -> list[Path]:
    files: list[Path] = []
    for d in PUBLIC_SAMPLE_DIRS:
        if d.is_dir():
            files.extend(sorted(d.glob("*.jsonl")))
    return files


def test_public_samples_have_no_ground_truth_fields() -> None:
    files = _public_jsonl_files()
    assert files, "expected at least one public sample JSONL to exist"
    for path in files:
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            leaked = FORBIDDEN_PUBLIC_KEYS & set(record)
            assert not leaked, f"{path.name}:{lineno} leaks ground-truth keys {sorted(leaked)}"


def test_public_sample_image_paths_resolve() -> None:
    for path in _public_jsonl_files():
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            relpath = record.get("image_relpath")
            assert relpath, f"{path.name}:{lineno} missing image_relpath"
            assert (path.parent / relpath).exists(), (
                f"{path.name}:{lineno} references missing image {relpath!r}"
            )


def test_no_evaluator_private_directory_is_published() -> None:
    leaked_dirs = sorted(REPO_ROOT.rglob("evaluator_private"))
    # Ignore virtualenvs / build dirs that may vendor unrelated content.
    leaked_dirs = [d for d in leaked_dirs if ".venv" not in d.parts and "node_modules" not in d.parts]
    assert not leaked_dirs, f"evaluator_private directory must not ship publicly: {leaked_dirs}"