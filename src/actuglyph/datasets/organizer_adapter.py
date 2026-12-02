"""Configurable organizer adapter and blind human-review export (zero ground-truth leakage)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from actuglyph.domain import HumanAuditItem, PublicTaskRecord, to_jsonable


def export_organizer_jsonl(dataset_dir: Path, out_path: Path, include_private_answers: bool = False) -> int:
    dataset_dir = Path(dataset_dir)
    priv_map: Dict[str, Dict[str, Any]] = {}
    if include_private_answers and (dataset_dir / "private" / "tasks.jsonl").exists():
        with (dataset_dir / "private" / "tasks.jsonl").open("r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    rec = json.loads(line)
                    priv_map[rec["task_id"]] = rec

    count = 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with (dataset_dir / "public" / "tasks.jsonl").open("r", encoding="utf-8") as fin, out_path.open("w", encoding="utf-8") as fout:
        for line in fin:
            if not line.strip():
                continue
            pub = PublicTaskRecord(**json.loads(line))
            item: Dict[str, Any] = {
                "id": pub.task_id,
                "image_path": pub.image_relpath,
                "image_sha256": pub.image_sha256,
                "question": pub.question,
                "answer_type": pub.answer_type.value,
                "choices": [{"id": o.id, "text": o.text} for o in pub.options],
                "category": pub.mechanism.value,
            }
            if include_private_answers and pub.task_id in priv_map:
                item["reference_answer"] = priv_map[pub.task_id]["reference_answer"]
                item["family_id"] = priv_map[pub.task_id]["family_id"]
            fout.write(json.dumps(item, sort_keys=True) + "\n")
            count += 1
    return count


def export_blind_human_audit(dataset_dir: Path, out_path: Path, max_items: int = 50) -> int:
    """Export stratified blind human-review sheet with ZERO ground-truth answers."""
    dataset_dir = Path(dataset_dir)
    by_mech: Dict[str, List[PublicTaskRecord]] = {}
    with (dataset_dir / "public" / "tasks.jsonl").open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                pub = PublicTaskRecord(**json.loads(line))
                by_mech.setdefault(pub.mechanism.value, []).append(pub)

    # Round-robin stratified selection across mechanisms
    selected: List[PublicTaskRecord] = []
    mech_keys = sorted(by_mech.keys())
    idx = 0
    while len(selected) < max_items and mech_keys:
        added_any = False
        for mk in mech_keys:
            if idx < len(by_mech[mk]) and len(selected) < max_items:
                selected.append(by_mech[mk][idx])
                added_any = True
        if not added_any:
            break
        idx += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fout:
        for pub in selected:
            item = HumanAuditItem(
                public_task_id=pub.task_id,
                image=f"public/{pub.image_relpath}",
                question=pub.question,
                answer_options=pub.options,
                mechanism=pub.mechanism,
            )
            fout.write(json.dumps(to_jsonable(item), sort_keys=True) + "\n")
    return len(selected)
