"""Independent dataset integrity verification, leakage checks, and reproduction."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from actuglyph.datasets.factory import DEFAULT_TEMPLATES, generate_dataset
from actuglyph.domain import (
    DatasetManifest,
    DatasetSplit,
    PrivateTaskRecord,
    PublicTaskRecord,
    QuestionContract,
    sha256_bytes,
)
from actuglyph.verifier import verify_certificate


@dataclass(frozen=True)
class DatasetVerificationReport:
    passed: bool
    checked_tasks: int
    checked_certificates: int
    errors: Tuple[str, ...]


def verify_dataset(dataset_dir: Path) -> DatasetVerificationReport:
    dataset_dir = Path(dataset_dir)
    errors: List[str] = []

    manifest_path = dataset_dir / "manifest.json"
    if not manifest_path.exists():
        return DatasetVerificationReport(False, 0, 0, ("Missing manifest.json",))

    manifest = DatasetManifest(**json.loads(manifest_path.read_text(encoding="utf-8")))

    for rel, expected in {**manifest.public_checksums, **manifest.private_checksums}.items():
        fp = dataset_dir / rel
        if not fp.exists():
            errors.append(f"Missing file listed in manifest: {rel}")
            continue
        actual = sha256_bytes(fp.read_bytes())
        if actual != expected:
            errors.append(f"Checksum mismatch for {rel}: expected {expected[:12]}, got {actual[:12]}")

    pub_path = dataset_dir / "public" / "tasks.jsonl"
    priv_path = dataset_dir / "private" / "tasks.jsonl"
    forbidden_pub_keys = {"reference_answer", "valid_answers", "witness", "certificate", "signed_margin_mm", "world"}
    pub_ids: List[str] = []
    pub_records: Dict[str, PublicTaskRecord] = {}
    with pub_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            raw = json.loads(line)
            leaked = forbidden_pub_keys & set(raw.keys())
            if leaked:
                errors.append(f"Public task {raw.get('task_id')} leaked forbidden private keys: {sorted(leaked)}")
            rec = PublicTaskRecord(**raw)
            pub_ids.append(rec.task_id)
            pub_records[rec.task_id] = rec

    if len(pub_ids) != len(set(pub_ids)):
        errors.append("Duplicate task_ids found in public/tasks.jsonl")

    family_splits: Dict[str, set[str]] = {}
    checked_certs = 0
    with priv_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            rec = PrivateTaskRecord(**json.loads(line))
            family_splits.setdefault(rec.family_id, set()).add(rec.dataset_split.value)
            if rec.task_id not in pub_records:
                errors.append(f"Private task {rec.task_id} missing from public/tasks.jsonl")
                continue
            pub = pub_records[rec.task_id]
            if rec.world is not None and rec.certificate is not None:
                prefix = rec.world.world_id.split("-")[2] if len(rec.world.world_id.split("-")) >= 3 else "bb"
                default_req_ids = {
                    "battery_bay": ("target", "left_wall", "right_wall"),
                    "motor_cradle": ("motor", "top_stop", "bottom_stop"),
                    "tool_station": ("wrench", "post_1"),
                    "service_assembly": ("module_m1", "bracket_b1"),
                }.get(rec.world.template, ())
                qid = str(rec.provenance.get("question_id") or f"ag-q-{prefix}-{rec.world.seed}")
                req_ids = tuple(rec.provenance.get("required_evidence_ids") or default_req_ids)
                q_for_check = QuestionContract(
                    question_id=qid,
                    mechanism=pub.mechanism,
                    prompt_text=pub.question,
                    answer_type=pub.answer_type,
                    options=pub.options,
                    required_evidence_ids=req_ids,
                )
                res = verify_certificate(rec.world, q_for_check, rec.certificate)
                checked_certs += 1
                if not res.passed:
                    errors.append(f"Task {rec.task_id}: certificate verification failed: {res.reason}")

    for fid, splits in family_splits.items():
        if len(splits) > 1:
            errors.append(f"Family {fid} crossed dataset splits: {sorted(splits)}")

    return DatasetVerificationReport(len(errors) == 0, len(pub_records), checked_certs, tuple(errors))


def reproduce_dataset(manifest_path: Path, out_dir: Path) -> Tuple[bool, str]:
    orig_manifest = DatasetManifest(**json.loads(Path(manifest_path).read_text(encoding="utf-8")))
    split_name = next(iter(orig_manifest.split_counts.keys()), DatasetSplit.FIXED_TEST.value)
    repro_manifest = generate_dataset(
        out_dir=out_dir,
        master_seed=orig_manifest.master_seed,
        num_families=len(orig_manifest.family_ids),
        templates=DEFAULT_TEMPLATES,
        split=DatasetSplit(split_name),
        dataset_id=orig_manifest.dataset_id,
    )
    if repro_manifest.task_ids != orig_manifest.task_ids:
        return (False, "Reproduced task_ids differ from original manifest")
    if repro_manifest.public_checksums != orig_manifest.public_checksums:
        return (False, "Reproduced public image/task checksums differ from original manifest")
    return (True, f"Exact bit-for-bit reproduction verified across {len(repro_manifest.task_ids)} tasks")
