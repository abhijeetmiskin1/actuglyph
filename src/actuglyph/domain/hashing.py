"""Deterministic canonical JSON serialization and SHA-256 hashing."""

from __future__ import annotations

import hashlib
import json
from enum import Enum
from typing import Any


def to_jsonable(obj: Any) -> Any:
    """Recursively convert Pydantic v2/v1 models, enums, tuples, and dicts to JSONable primitives."""
    if hasattr(obj, "model_dump"):
        return to_jsonable(obj.model_dump(mode="json"))
    if hasattr(obj, "dict") and callable(obj.dict):
        return to_jsonable(obj.dict())
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, float):
        return 0.0 if obj == 0.0 else round(obj, 9)
    return obj


def canonical_json(obj: Any) -> str:
    return json.dumps(to_jsonable(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_canonical(obj: Any) -> str:
    return sha256_text(canonical_json(obj))
