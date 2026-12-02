"""Local OpenAI-compatible vision adapter (Ollama / LM Studio / vLLM).

Explicitly tagged as LOCAL_VISION_EVALUATION so local results are never conflated
with hosted frontier API evaluations or mock tests.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Optional, Tuple

import httpx

from actuglyph.domain import PublicTaskRecord
from actuglyph.evaluation.adapters import (
    AdapterResponse,
    ModelAdapter,
    load_dotenv_if_present,
    parse_choice_answer,
)


class LocalVisionAdapter(ModelAdapter):
    provider = "local_vision"
    is_mock = False
    evaluation_tier = "LOCAL_VISION_EVALUATION"

    def __init__(self, model_id: Optional[str] = None, base_url: Optional[str] = None) -> None:
        load_dotenv_if_present()
        self.model_id = model_id or os.getenv("LOCAL_VISION_MODEL") or os.getenv("OLLAMA_VISION_MODEL", "")
        default_url = os.getenv("LOCAL_VISION_BASE_URL", "http://localhost:11434/v1")
        self.base_url = (base_url or default_url).rstrip("/")

    def validate_configuration(self) -> Tuple[bool, str]:
        if not self.model_id:
            return (False, "LOCAL_VISION_MODEL / OLLAMA_VISION_MODEL is not configured")
        return (True, f"Configured local vision adapter ({self.model_id} @ {self.base_url})")

    def check_vision_support(self) -> Tuple[bool, str]:
        if not self.model_id:
            return (False, "No local vision model specified")
        return (True, f"Local vision model '{self.model_id}' configured")

    def evaluate(
        self,
        task: PublicTaskRecord,
        image_path: Optional[Path],
        text_only: bool = False,
        timeout_s: float = 60.0,
        extra_context: str = "",
    ) -> AdapterResponse:
        ok, msg = self.validate_configuration()
        if not ok:
            return AdapterResponse("", None, False, True, failure_reason=msg)
        payload = self.prepare_public_payload(task, image_path, text_only=text_only)
        prompt = payload["prompt"] + (f"\n\nAdditional verified context:\n{extra_context}" if extra_context else "")
        content: Any = [{"type": "text", "text": prompt}]
        if payload.get("has_image"):
            content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{payload['image_b64']}"}})
        t0 = time.perf_counter()
        try:
            resp = httpx.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": self.model_id,
                    "temperature": 0.0,
                    "max_tokens": 64,
                    "messages": [{"role": "user", "content": content}],
                },
                timeout=timeout_s,
            )
            resp.raise_for_status()
            data = resp.json()
            raw = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            parsed, p_err = parse_choice_answer(raw, tuple(o.id for o in task.options))
            return AdapterResponse(
                raw,
                parsed,
                p_err,
                False,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                input_tokens=int(usage.get("prompt_tokens", 0)),
                output_tokens=int(usage.get("completion_tokens", 0)),
                model_version=str(data.get("model", self.model_id)),
            )
        except Exception as exc:
            return AdapterResponse(
                "",
                None,
                False,
                True,
                failure_reason=f"Local transport error: {type(exc).__name__}: {exc}",
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )
