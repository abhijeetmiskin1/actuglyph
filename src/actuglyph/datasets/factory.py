"""ProofPack dataset factory: streaming JSONL, indexed SQLite batch transactions, and strict isolation."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from actuglyph import __version__
from actuglyph.domain import (
    DatasetManifest,
    DatasetSplit,
    PrivateTaskRecord,
    PublicTaskRecord,
    TaskFamily,
    TaskLifecycleStatus,
    sha256_bytes,
    sha256_canonical,
    sha256_text,
    to_jsonable,
)
from actuglyph.evidence import validate_visual_evidence
from actuglyph.mutations import build_factorial_family
from actuglyph.render import render_proof_overlay_png, render_public_png
from actuglyph.verifier import build_certificate, verify_certificate

MARGIN_SCHEDULE_MM = (3.5, 5.5, 8.0, 11.0)
DEFAULT_TEMPLATES = ("battery_bay", "tool_station", "motor_cradle", "service_assembly")


def _init_sqlite(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS families (
                family_id TEXT PRIMARY KEY,
                template TEXT NOT NULL,
                mechanism TEXT NOT NULL,
                dataset_split TEXT NOT NULL,
                seed INTEGER NOT NULL,
                verified INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                family_id TEXT NOT NULL,
                dataset_split TEXT NOT NULL,
                cell_label TEXT NOT NULL,
                mechanism TEXT NOT NULL,
                structural_signature TEXT NOT NULL,
                reference_answer TEXT NOT NULL,
                scene_sha256 TEXT NOT NULL,
                geometry_sha256 TEXT NOT NULL,
                image_sha256 TEXT NOT NULL,
                signed_margin_mm REAL,
                lifecycle_status TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_tasks_family ON tasks(family_id);
            CREATE INDEX IF NOT EXISTS idx_tasks_mech ON tasks(mechanism);
            CREATE INDEX IF NOT EXISTS idx_tasks_sig ON tasks(structural_signature);
            """
        )
        conn.commit()
    finally:
        conn.close()


def generate_dataset(
    out_dir: Path,
    master_seed: int = 42,
    num_families: int = 12,
    templates: Tuple[str, ...] = DEFAULT_TEMPLATES,
    split: DatasetSplit = DatasetSplit.FIXED_TEST,
    dataset_id: Optional[str] = None,
) -> DatasetManifest:
    """Generate a verified, reproducible dataset with streaming JSONL & transactional SQLite writes."""
    out_dir = Path(out_dir)
    pub_dir = out_dir / "public"
    pub_img_dir = pub_dir / "images"
    priv_dir = out_dir / "private"
    priv_wit_dir = priv_dir / "witnesses"
    priv_ovl_dir = priv_dir / "proof_overlays"
    for d in (pub_img_dir, priv_wit_dir, priv_ovl_dir):
        d.mkdir(parents=True, exist_ok=True)

    db_path = out_dir / "actuglyph.sqlite3"
    if db_path.exists():
        db_path.unlink()
    _init_sqlite(db_path)

    pub_jsonl = pub_dir / "tasks.jsonl"
    priv_jsonl = priv_dir / "tasks.jsonl"
    fam_jsonl = priv_dir / "families.jsonl"
    rej_jsonl = priv_dir / "rejections.jsonl"

    rejection_counts: Dict[str, int] = {}
    mechanism_counts: Dict[str, int] = {}
    seen_geometry_hashes: set[str] = set()
    unique_struct_sigs: set[str] = set()
    pub_checksums: Dict[str, str] = {}
    family_ids: List[str] = []
    task_ids: List[str] = []
    sql_families: List[tuple] = []
    sql_tasks: List[tuple] = []

    total_candidates = 0
    accepted_families = 0
    attempt_idx = 0
    max_attempts = max(num_families * 4, 20)

    with (
        pub_jsonl.open("w", encoding="utf-8") as fh_pub,
        priv_jsonl.open("w", encoding="utf-8") as fh_priv,
        fam_jsonl.open("w", encoding="utf-8") as fh_fam,
        rej_jsonl.open("w", encoding="utf-8") as fh_rej,
    ):
        while accepted_families < num_families and attempt_idx < max_attempts:
            template = templates[attempt_idx % len(templates)]
            seed = master_seed * 1000 + attempt_idx + 1
            margin_mag = MARGIN_SCHEDULE_MM[attempt_idx % len(MARGIN_SCHEDULE_MM)]
            attempt_idx += 1
            total_candidates += 4

            specs, status_msg = build_factorial_family(template=template, seed=seed, margin_magnitude_mm=margin_mag)
            if specs is None:
                rejection_counts[status_msg] = rejection_counts.get(status_msg, 0) + 4
                fh_rej.write(json.dumps({"seed": seed, "template": template, "reason": status_msg}, sort_keys=True) + "\n")
                continue

            family_geom_sig = sha256_canonical(sorted({s.world.geometry_hash() for s in specs}))
            if family_geom_sig in seen_geometry_hashes:
                reason = "duplicate_family_geometry"
                rejection_counts[reason] = rejection_counts.get(reason, 0) + 4
                fh_rej.write(json.dumps({"seed": seed, "template": template, "reason": reason}, sort_keys=True) + "\n")
                continue

            family_id = f"ag-fam-{master_seed}-{accepted_families + 1:04d}"
            fam_pub: List[PublicTaskRecord] = []
            fam_priv: List[PrivateTaskRecord] = []
            fam_failed_reason: Optional[str] = None

            for spec in specs:
                neutral_digest = sha256_text(f"{family_id}:{spec.cell_label}:{spec.world.canonical_hash()}")[:12]
                task_id = f"ag-{neutral_digest}"
                img_rel = f"images/{task_id}.png"
                img_path = pub_dir / img_rel

                action_id = spec.world.goal_action_id or spec.world.allowed_actions[0].id
                cert = build_certificate(
                    world=spec.world,
                    question=spec.question,
                    reference_answer=spec.reference_answer,
                    action_id=action_id,
                    primary_result=spec.primary_result,
                    independent_result=spec.independent_result,
                )
                cert_check = verify_certificate(spec.world, spec.question, cert)
                if not cert_check.passed:
                    fam_failed_reason = f"certificate_check_failed:{cert_check.reason}"
                    break

                img_sha = render_public_png(spec.world, spec.question, img_path)
                vis_res = validate_visual_evidence(
                    world=spec.world,
                    question=spec.question,
                    public_image_path=img_path,
                    signed_margin_mm=spec.signed_margin_mm,
                )
                if not vis_res.passed:
                    fam_failed_reason = f"vision_guard_failed:{'; '.join(vis_res.rejection_reasons)}"
                    if img_path.exists():
                        img_path.unlink()
                    break

                witness = spec.independent_result.witness or spec.primary_result.witness
                if witness is not None:
                    render_proof_overlay_png(spec.world, witness, priv_ovl_dir / f"{task_id}_proof.png")
                    (priv_wit_dir / f"{task_id}.json").write_text(
                        json.dumps(to_jsonable(witness), indent=2, sort_keys=True), encoding="utf-8"
                    )

                sig = spec.world.structural_signature()
                pub_rec = PublicTaskRecord(
                    task_id=task_id,
                    image_relpath=img_rel,
                    question=spec.question.prompt_text,
                    answer_type=spec.question.answer_type,
                    options=spec.question.options,
                    mechanism=spec.world.mechanism,
                    image_sha256=img_sha,
                )
                priv_rec = PrivateTaskRecord(
                    task_id=task_id,
                    family_id=family_id,
                    dataset_split=split,
                    cell_label=spec.cell_label,
                    reference_answer=spec.reference_answer,
                    valid_answers=spec.valid_answers,
                    world_id=spec.world.world_id,
                    scene_sha256=spec.world.canonical_hash(),
                    geometry_sha256=spec.world.geometry_hash(),
                    structural_signature=sig,
                    question_sha256=spec.question.canonical_hash(),
                    image_sha256=img_sha,
                    signed_margin_mm=spec.signed_margin_mm,
                    lifecycle_status=TaskLifecycleStatus.ACCEPTED,
                    primary_validation=spec.primary_result,
                    independent_validation=spec.independent_result,
                    certificate=cert,
                    visual_validation=vis_res,
                    mutation=spec.mutation,
                    world=spec.world,
                    provenance={
                        "generator_version": __version__,
                        "template": template,
                        "seed": seed,
                        "margin_target_mm": margin_mag,
                    },
                )
                fam_pub.append(pub_rec)
                fam_priv.append(priv_rec)

            if fam_failed_reason is not None:
                for p in fam_pub:
                    fp = pub_dir / p.image_relpath
                    if fp.exists():
                        fp.unlink()
                rejection_counts[fam_failed_reason] = rejection_counts.get(fam_failed_reason, 0) + 4
                fh_rej.write(json.dumps({"seed": seed, "template": template, "reason": fam_failed_reason}, sort_keys=True) + "\n")
                continue

            seen_geometry_hashes.add(family_geom_sig)
            accepted_families += 1

            for r in fam_pub:
                fh_pub.write(json.dumps(to_jsonable(r), sort_keys=True) + "\n")
                pub_checksums[f"public/{r.image_relpath}"] = r.image_sha256
                task_ids.append(r.task_id)

            for r in fam_priv:
                fh_priv.write(json.dumps(to_jsonable(r), sort_keys=True) + "\n")
                unique_struct_sigs.add(r.structural_signature)
                sql_tasks.append(
                    (
                        r.task_id,
                        r.family_id,
                        r.dataset_split.value,
                        r.cell_label,
                        r.world.mechanism.value if r.world else "",
                        r.structural_signature,
                        r.reference_answer,
                        r.scene_sha256,
                        r.geometry_sha256,
                        r.image_sha256,
                        r.signed_margin_mm,
                        r.lifecycle_status.value,
                    )
                )

            by_cell = {r.cell_label: r.task_id for r in fam_priv}
            fam_obj = TaskFamily(
                family_id=family_id,
                template=template,
                mechanism=specs[0].world.mechanism,
                dataset_split=split,
                seed=seed,
                member_task_ids=tuple(r.task_id for r in fam_priv),
                physical_flip_pairs=((by_cell["A1"], by_cell["A2"]), (by_cell["B1"], by_cell["B2"])),
                appearance_invariant_pairs=((by_cell["A1"], by_cell["B1"]), (by_cell["A2"], by_cell["B2"])),
                verified=True,
            )
            fh_fam.write(json.dumps(to_jsonable(fam_obj), sort_keys=True) + "\n")
            family_ids.append(family_id)
            sql_families.append((fam_obj.family_id, fam_obj.template, fam_obj.mechanism.value, fam_obj.dataset_split.value, fam_obj.seed, 1))
            mech = specs[0].world.mechanism.value
            mechanism_counts[mech] = mechanism_counts.get(mech, 0) + len(fam_pub)

    # Transactional batch SQLite insert
    conn = sqlite3.connect(str(db_path))
    try:
        with conn:
            conn.executemany("INSERT INTO families VALUES (?, ?, ?, ?, ?, ?)", sql_families)
            conn.executemany("INSERT INTO tasks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", sql_tasks)
    finally:
        conn.close()

    pub_checksums["public/tasks.jsonl"] = sha256_bytes(pub_jsonl.read_bytes())
    priv_checksums = {
        "private/tasks.jsonl": sha256_bytes(priv_jsonl.read_bytes()),
        "private/families.jsonl": sha256_bytes(fam_jsonl.read_bytes()),
    }

    ds_id = dataset_id or f"actuglyph-{split.value}-s{master_seed}-f{accepted_families}"
    manifest = DatasetManifest(
        dataset_id=ds_id,
        generator_version=__version__,
        created_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        master_seed=master_seed,
        split_counts={split.value: len(task_ids)},
        mechanism_counts=mechanism_counts,
        unique_structural_signatures=len(unique_struct_sigs),
        total_candidates=total_candidates,
        accepted_tasks=len(task_ids),
        rejected_tasks=total_candidates - len(task_ids),
        rejection_summary=rejection_counts,
        family_ids=tuple(family_ids),
        task_ids=tuple(task_ids),
        public_checksums=pub_checksums,
        private_checksums=priv_checksums,
    )
    manifest = manifest.with_updates(manifest_sha256=sha256_canonical(manifest))
    tmp_manifest = out_dir / "manifest.json.tmp"
    tmp_manifest.write_text(json.dumps(to_jsonable(manifest), indent=2, sort_keys=True), encoding="utf-8")
    tmp_manifest.replace(out_dir / "manifest.json")
    return manifest
