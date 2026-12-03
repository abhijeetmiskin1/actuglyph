"""Model Arena evaluation runner with trial-aware content-addressed caching and resumability."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Literal, Optional

from actuglyph.domain import (
    DatasetManifest,
    EvaluationRecord,
    PrivateTaskRecord,
    PublicTaskRecord,
    sha256_text,
    to_jsonable,
)
from actuglyph.evaluation.adapters import ModelAdapter, build_public_prompt
from actuglyph.twin.blindshield_and_compositional import (
    audit_serialized_outbound_payload,
    project_public_blind_task,
)


def run_evaluation(
    dataset_dir: Path,
    adapter: ModelAdapter,
    out_jsonl: Path,
    budget_requests: int = 100,
    max_spend_usd: float = 5.0,
    control_mode: Literal["standard", "text_only", "swapped_image", "masked_critical"] = "standard",
    trial_id: str = "trial-0",
    run_id: Optional[str] = None,
    enforce_blindshield: bool = True,
) -> List[EvaluationRecord]:
    """Execute budgeted, crash-safe resumable evaluation with explicit trial_id cache isolation and BlindShield audit."""
    dataset_dir = Path(dataset_dir)
    out_jsonl = Path(out_jsonl)
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    manifest = DatasetManifest(**json.loads((dataset_dir / "manifest.json").read_text(encoding="utf-8")))
    pub_records = [
        PublicTaskRecord(**json.loads(line))
        for line in (dataset_dir / "public" / "tasks.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    priv_map: Dict[str, PrivateTaskRecord] = {
        rec.task_id: rec
        for rec in (
            PrivateTaskRecord(**json.loads(line))
            for line in (dataset_dir / "private" / "tasks.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }

    # Content-addressed cache keyed by (provider, model, prompt_hash, image_hash, control_mode, trial_id)
    completed_keys: set[str] = set()
    existing_records: List[EvaluationRecord] = []
    if out_jsonl.exists():
        for line in out_jsonl.read_text(encoding="utf-8").splitlines():
            if line.strip():
                ev = EvaluationRecord(**json.loads(line))
                existing_records.append(ev)
                completed_keys.add(f"{ev.provider}:{ev.model_id}:{ev.prompt_hash}:{ev.image_hash}:{ev.control_mode}:{ev.trial_id}")

    actual_run_id = run_id or f"eval-{adapter.provider}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    requests_made = 0
    spend_usd = sum(r.estimated_cost_usd for r in existing_records)
    new_records: List[EvaluationRecord] = []

    with out_jsonl.open("a", encoding="utf-8") as fh:
        for idx, pub in enumerate(pub_records):
            priv = priv_map[pub.task_id]
            img_path: Optional[Path] = dataset_dir / "public" / pub.image_relpath
            ref_answer = priv.reference_answer
            eff_img_hash = pub.image_sha256

            if control_mode == "text_only":
                img_path = None
                eff_img_hash = "none"
            elif control_mode == "swapped_image" and len(pub_records) > 1:
                swapped_pub = pub_records[(idx + 1) % len(pub_records)]
                img_path = dataset_dir / "public" / swapped_pub.image_relpath
                eff_img_hash = swapped_pub.image_sha256
                ref_answer = priv_map[swapped_pub.task_id].reference_answer

            blind_pub_id: Optional[str] = None
            if enforce_blindshield:
                projected = project_public_blind_task({
                    "task_id": pub.task_id,
                    "question": pub.question,
                    "answer_options": [{"id": o.id, "text": o.text} for o in pub.options],
                    "image_ref": pub.image_relpath,
                    "observation_protocol": control_mode,
                })
                audit = audit_serialized_outbound_payload(projected)
                if not audit["clean"]:
                    raise ValueError(f"BlindShield rejected outbound payload for {pub.task_id}: {audit['errors']}")
                blind_pub_id = projected["public_task_id"]

            prompt_text = build_public_prompt(pub, text_only=(control_mode == "text_only"))
            p_hash = sha256_text(prompt_text)
            cache_key = f"{adapter.provider}:{adapter.model_id}:{p_hash}:{eff_img_hash}:{control_mode}:{trial_id}"
            if cache_key in completed_keys:
                continue
            if requests_made >= budget_requests or spend_usd >= max_spend_usd:
                break

            resp = adapter.evaluate(pub, image_path=img_path, text_only=(control_mode == "text_only"))
            requests_made += 1
            spend_usd += resp.estimated_cost_usd

            is_correct = (not resp.transport_error) and (not resp.parse_error) and (resp.parsed_answer == ref_answer)
            req_cfg = {"temperature": 0.0, "control_mode": control_mode, "trial_id": trial_id}
            if enforce_blindshield:
                req_cfg["blindshield_verified"] = True
                req_cfg["blindshield_public_id"] = blind_pub_id
            ev = EvaluationRecord(
                run_id=actual_run_id,
                trial_id=trial_id,
                task_id=pub.task_id,
                family_id=priv.family_id,
                dataset_hash=manifest.manifest_sha256,
                task_hash=priv.scene_sha256,
                image_hash=eff_img_hash,
                prompt_hash=p_hash,
                provider=adapter.provider,
                model_id=adapter.model_id,
                model_version=resp.model_version,
                is_mock=adapter.is_mock,
                control_mode=control_mode,
                timestamp_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                raw_response=resp.raw_text,
                parsed_answer=resp.parsed_answer,
                reference_answer=ref_answer,
                is_correct=is_correct,
                parse_error=resp.parse_error,
                transport_error=resp.transport_error,
                failure_reason=resp.failure_reason,
                latency_ms=resp.latency_ms,
                input_tokens=resp.input_tokens,
                output_tokens=resp.output_tokens,
                estimated_cost_usd=resp.estimated_cost_usd,
                request_config=req_cfg,
            )
            fh.write(json.dumps(to_jsonable(ev), sort_keys=True) + "\n")
            fh.flush()
            completed_keys.add(cache_key)
            new_records.append(ev)

    return existing_records + new_records
