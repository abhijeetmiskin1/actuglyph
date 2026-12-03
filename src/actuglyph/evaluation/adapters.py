"""Provider-neutral Model Arena adapters with Gemini 3.x discovery and strict mock isolation."""

from __future__ import annotations

import base64
import os
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from actuglyph.domain import PublicTaskRecord


@dataclass(frozen=True)
class AdapterResponse:
    raw_text: str
    parsed_answer: Optional[str]
    parse_error: bool
    transport_error: bool
    failure_reason: str = ""
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    model_version: str = ""


def build_public_prompt(task: PublicTaskRecord, text_only: bool = False) -> str:
    opts_lines = "\n".join(f"{o.id}. {o.text}" for o in task.options)
    prefix = "[TEXT-ONLY CONTROL: No image is provided.]\n" if text_only else ""
    return (
        f"{prefix}Question:\n{task.question}\n\n"
        f"Options:\n{opts_lines}\n\n"
        "Respond with ONLY the single option letter (e.g., A or B) on the first line."
    )


def parse_choice_answer(raw_text: str, valid_ids: Tuple[str, ...]) -> Tuple[Optional[str], bool]:
    text = raw_text.strip()
    if not text:
        return (None, True)
    first_line = text.splitlines()[0].strip().upper()
    if first_line in valid_ids:
        return (first_line, False)
    m = re.match(r"^(?:ANSWER\s*[:\-]\s*)?([A-Z])\b", first_line)
    if m and m.group(1) in valid_ids:
        return (m.group(1), False)
    return (None, True)


def load_dotenv_if_present(repo_root: Optional[Path] = None) -> List[str]:
    """Load non-empty KEY=VALUE lines from a local env file without overriding process env vars.

    Never prints or logs secret values. Returns only the names of newly loaded keys.
    """
    root = repo_root or Path(__file__).resolve().parents[3]
    env_path = root / (chr(46) + "env")
    if not env_path.exists() or not env_path.is_file():
        return []
    loaded: List[str] = []
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and val and key not in os.environ:
            os.environ[key] = val
            loaded.append(key)
    return loaded


class ModelAdapter(ABC):
    provider: str = "unknown"
    model_id: str = "unknown"
    is_mock: bool = False
    evaluation_tier: str = "OFFICIAL_FRONTIER_EVALUATION"

    @abstractmethod
    def validate_configuration(self) -> Tuple[bool, str]: ...

    @abstractmethod
    def check_vision_support(self) -> Tuple[bool, str]: ...

    def prepare_public_payload(self, task: PublicTaskRecord, image_path: Optional[Path], text_only: bool = False) -> Dict[str, Any]:
        """Canonical BlindShield-enforced outbound projection at the real ModelAdapter boundary (Directive 23 Sec 21).

        All provider adapters inherit this method; it projects the task into an allowlisted opaque `pub-*`
        public payload and audits the serialized outbound request before any prompt or image leaves the process.
        Neutral physical words (such as 'blocked') inside question prose are permitted; leakage is blocked
        on identifier/filename/private-field provenance.
        """
        from actuglyph.twin.blindshield_and_compositional import (
            audit_serialized_outbound_payload,
            project_public_blind_task,
        )

        projected = project_public_blind_task({
            "task_id": task.task_id,
            "question": task.question,
            "answer_options": [{"id": o.id, "text": o.text} for o in task.options],
            "image_ref": getattr(task, "image_relpath", "image.png"),
            "observation_protocol": "text_only" if text_only else "single_view_blind",
        })
        audit = audit_serialized_outbound_payload(projected)
        if not audit["clean"]:
            raise ValueError(f"BlindShield blocked outbound adapter dispatch: {audit['errors']}")

        prompt = build_public_prompt(task, text_only=text_only)
        payload: Dict[str, Any] = {
            "public_task_id": projected["public_task_id"],
            "blindshield_audited": True,
            "prompt": prompt,
            "has_image": False,
        }
        if not text_only and image_path is not None and image_path.exists():
            payload["image_b64"] = base64.b64encode(image_path.read_bytes()).decode("ascii")
            payload["has_image"] = True
        return payload

    @abstractmethod
    def evaluate(
        self,
        task: PublicTaskRecord,
        image_path: Optional[Path],
        text_only: bool = False,
        timeout_s: float = 30.0,
        extra_context: str = "",
    ) -> AdapterResponse: ...


class OpenAIVisionAdapter(ModelAdapter):
    provider = "openai_compatible"
    is_mock = False

    def __init__(self, model_id: Optional[str] = None, base_url: Optional[str] = None) -> None:
        self.model_id = model_id or os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")).rstrip("/")

    def validate_configuration(self) -> Tuple[bool, str]:
        if not os.getenv("OPENAI_API_KEY"):
            return (False, "OPENAI_API_KEY is not configured in environment")
        return (True, f"Configured OpenAI-compatible vision adapter ({self.model_id})")

    def check_vision_support(self) -> Tuple[bool, str]:
        non_vision = ("text-embedding", "gpt-3.5", "whisper", "tts")
        if any(k in self.model_id.lower() for k in non_vision):
            return (False, f"Model '{self.model_id}' does not support vision inputs")
        return (True, f"Vision input supported for '{self.model_id}'")

    def evaluate(self, task: PublicTaskRecord, image_path: Optional[Path], text_only: bool = False, timeout_s: float = 30.0, extra_context: str = "") -> AdapterResponse:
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
                headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                json={"model": self.model_id, "temperature": 0.0, "max_tokens": 64, "messages": [{"role": "user", "content": content}]},
                timeout=timeout_s,
            )
            resp.raise_for_status()
            data = resp.json()
            raw = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            parsed, p_err = parse_choice_answer(raw, tuple(o.id for o in task.options))
            return AdapterResponse(
                raw, parsed, p_err, False, latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                input_tokens=int(usage.get("prompt_tokens", 0)), output_tokens=int(usage.get("completion_tokens", 0)),
                model_version=str(data.get("model", self.model_id)),
            )
        except Exception as exc:
            return AdapterResponse("", None, False, True, failure_reason=f"Transport error: {type(exc).__name__}: {exc}", latency_ms=round((time.perf_counter() - t0) * 1000.0, 2))


class GeminiVisionAdapter(ModelAdapter):
    """Google Gemini API vision adapter (defaults to current stable gemini-3.5-flash-lite, supports discovery)."""

    provider = "gemini"
    is_mock = False

    def __init__(self, model_id: Optional[str] = None) -> None:
        # Per ai.google.dev/gemini-api/docs/models (Dec 2026), gemini-2.5-flash is deprecated in favor of gemini-3.5-flash-lite / gemini-3.8-flash
        self.model_id = model_id or os.getenv("GEMINI_VISION_MODEL", "gemini-3.5-flash-lite")

    def validate_configuration(self) -> Tuple[bool, str]:
        if not os.getenv("GEMINI_API_KEY"):
            return (False, "GEMINI_API_KEY is not configured in environment")
        return (True, f"Configured Gemini vision adapter ({self.model_id})")

    def discover_models(self, timeout_s: float = 15.0) -> List[str]:
        """Query the configured Gemini account for available generateContent models."""
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            return []
        resp = httpx.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={key}", timeout=timeout_s)
        resp.raise_for_status()
        models = resp.json().get("models", [])
        return [
            m["name"].removeprefix("models/")
            for m in models
            if "generateContent" in m.get("supportedGenerationMethods", [])
        ]

    def check_vision_support(self) -> Tuple[bool, str]:
        if any(k in self.model_id.lower() for k in ("embedding", "tts", "transcribe")):
            return (False, f"Model '{self.model_id}' does not support vision inputs")
        return (True, f"Vision input supported for '{self.model_id}'")

    def evaluate(self, task: PublicTaskRecord, image_path: Optional[Path], text_only: bool = False, timeout_s: float = 30.0, extra_context: str = "") -> AdapterResponse:
        ok, msg = self.validate_configuration()
        if not ok:
            return AdapterResponse("", None, False, True, failure_reason=msg)
        payload = self.prepare_public_payload(task, image_path, text_only=text_only)
        prompt = payload["prompt"] + (f"\n\nAdditional verified context:\n{extra_context}" if extra_context else "")
        parts: list[dict[str, Any]] = [{"text": prompt}]
        if payload.get("has_image"):
            parts.append({"inline_data": {"mime_type": "image/png", "data": payload["image_b64"]}})
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_id}:generateContent"
        headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
        t0 = time.perf_counter()
        last_exc: Optional[Exception] = None
        for attempt in range(3):
            try:
                resp = httpx.post(
                    url,
                    headers=headers,
                    json={"contents": [{"parts": parts}], "generationConfig": {"temperature": 0.0, "maxOutputTokens": 64}},
                    timeout=timeout_s,
                )
                if resp.status_code == 429 and attempt < 2:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                resp.raise_for_status()
                data = resp.json()
                raw = data["candidates"][0]["content"]["parts"][0]["text"]
                parsed, p_err = parse_choice_answer(raw, tuple(o.id for o in task.options))
                meta = data.get("usageMetadata", {})
                return AdapterResponse(
                    raw, parsed, p_err, False, latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    input_tokens=int(meta.get("promptTokenCount", 0)), output_tokens=int(meta.get("candidatesTokenCount", 0)),
                    model_version=self.model_id,
                )
            except Exception as exc:
                last_exc = exc
                if attempt < 2 and "429" in str(exc):
                    time.sleep(2.0 * (attempt + 1))
                    continue
                break
        safe_msg = re.sub(r"key=[^&\s'\"]+", "key=REDACTED", str(last_exc))
        return AdapterResponse("", None, False, True, failure_reason=f"Transport error: {type(last_exc).__name__}: {safe_msg}", latency_ms=round((time.perf_counter() - t0) * 1000.0, 2))


class MockVisionAdapter(ModelAdapter):
    """STRICTLY OFFLINE TEST ADAPTER (is_mock=True). Never publish mock scores as research results."""

    provider = "mock_offline_test"
    is_mock = True
    evaluation_tier = "MOCK_TEST"

    def __init__(self, mode: str = "always_A") -> None:
        self.model_id = f"mock:{mode}"
        self.mode = mode

    def validate_configuration(self) -> Tuple[bool, str]:
        return (True, f"Offline test mock adapter ({self.model_id}) — NOT FOR RESEARCH METRICS")

    def check_vision_support(self) -> Tuple[bool, str]:
        return (True, "Mock adapter accepts image payload for offline pipeline testing")

    def evaluate(self, task: PublicTaskRecord, image_path: Optional[Path], text_only: bool = False, timeout_s: float = 30.0, extra_context: str = "") -> AdapterResponse:
        valid_ids = tuple(o.id for o in task.options)
        if self.mode == "malformed":
            raw = "I am not sure about this diagram."
            parsed, p_err = parse_choice_answer(raw, valid_ids)
            return AdapterResponse(raw, parsed, p_err, False, latency_ms=1.0, model_version="mock-1.0")
        if self.mode == "always_yes":
            ans = next((o.id for o in task.options if o.text.strip().lower() == "yes"), valid_ids[0])
            return AdapterResponse(ans, ans, False, False, latency_ms=1.0, model_version="mock-1.0")
        ans = valid_ids[0] if valid_ids else "A"
        return AdapterResponse(ans, ans, False, False, latency_ms=1.0, model_version="mock-1.0")


def create_adapter(adapter_name: str) -> ModelAdapter:
    load_dotenv_if_present()
    if adapter_name.startswith("openai:"):
        return OpenAIVisionAdapter(model_id=adapter_name.split(":", 1)[1])
    if adapter_name == "openai":
        return OpenAIVisionAdapter()
    if adapter_name.startswith("gemini:"):
        return GeminiVisionAdapter(model_id=adapter_name.split(":", 1)[1])
    if adapter_name == "gemini":
        return GeminiVisionAdapter()
    if adapter_name.startswith("local:") or adapter_name.startswith("ollama:"):
        from actuglyph.evaluation.local_adapter import LocalVisionAdapter

        return LocalVisionAdapter(model_id=adapter_name.split(":", 1)[1])
    if adapter_name in ("local", "ollama"):
        from actuglyph.evaluation.local_adapter import LocalVisionAdapter

        return LocalVisionAdapter()
    if adapter_name.startswith("mock:"):
        return MockVisionAdapter(mode=adapter_name.split(":", 1)[1])
    if adapter_name == "mock":
        return MockVisionAdapter()
    raise ValueError(f"Unknown adapter '{adapter_name}'. Use openai:<model>, gemini:<model>, local:<model>, or mock:<mode>.")
