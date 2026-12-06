"""Persistent JSON task registry and ZIP exporter for the Coding Task Factory."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Dict, List, Optional

from .harbor_builder import sanitize_task_id
from .models import FactoryTaskRecord


class TaskRegistry:
    def __init__(self, registry_path: Path) -> None:
        self.registry_path = registry_path.resolve()
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)

    def _load_raw(self) -> Dict[str, dict]:
        if not self.registry_path.exists():
            return {}
        try:
            data = json.loads(self.registry_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return {}

    def _save_raw(self, data: Dict[str, dict]) -> None:
        tmp = self.registry_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        tmp.replace(self.registry_path)

    def upsert(self, record: FactoryTaskRecord) -> FactoryTaskRecord:
        tid = sanitize_task_id(record.task_id)
        data = self._load_raw()
        data[tid] = record.model_dump()
        self._save_raw(data)
        return record

    def get(self, task_id: str) -> Optional[FactoryTaskRecord]:
        tid = sanitize_task_id(task_id)
        raw = self._load_raw().get(tid)
        if raw is None:
            return None
        return FactoryTaskRecord.model_validate(raw)

    def list_all(self) -> List[FactoryTaskRecord]:
        data = self._load_raw()
        return [FactoryTaskRecord.model_validate(data[k]) for k in sorted(data)]


def export_tasks_zip(tasks_root: Path, out_zip: Path, task_ids: Optional[List[str]] = None) -> Path:
    """Export one or all generated Harbor task directories to a clean ZIP bundle."""
    tasks_root = tasks_root.resolve()
    out_zip = out_zip.resolve()
    out_zip.parent.mkdir(parents=True, exist_ok=True)

    selected = (
        [sanitize_task_id(tid) for tid in task_ids]
        if task_ids
        else sorted(p.name for p in tasks_root.iterdir() if p.is_dir() and (p / "task.toml").exists())
    )

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for tid in selected:
            tdir = (tasks_root / tid).resolve()
            if not tdir.is_relative_to(tasks_root) or not tdir.is_dir():
                continue
            for path in sorted(p for p in tdir.rglob("*") if p.is_file()):
                if "__pycache__" in path.parts or path.suffix == ".pyc":
                    continue
                arcname = f"{tid}/{path.relative_to(tdir).as_posix()}"
                zf.write(path, arcname)
    return out_zip
