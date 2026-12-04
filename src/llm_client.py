"""Multimodal LLM Router (Gemini 3.8 Flash + OpenRouter) with Structured Output, Quality Tiering, & Health Check (T02, T10)."""

from __future__ import annotations

import base64
import io
import json
import time
from typing import Any, Literal, Type, TypeVar

from openai import OpenAI
from PIL import Image
from pydantic import BaseModel

from src.config import redact_secrets

T = TypeVar("T", bound=BaseModel)


class LLMClientError(RuntimeError):
    """Raised when LLM call or JSON schema parsing fails after retries."""


def assess_model_quality_tier(used_model: str) -> tuple[Literal["high", "low_fallback"], str]:
    """Evaluate actual model used and return `(quality_tier, human_badge_id)` (T02)."""
    low = (used_model or "").lower()
    if low == "offline-demo":
        return "high", "Mode Demo Komersial (Deterministik)"
    if any(
        tok in low
        for tok in (
            ":free",
            "openrouter/free",
            "llama-3.2-11b",
            "gemma-3-27b-it:free",
            "fallback dari gemini",
        )
    ):
        return (
            "low_fallback",
            f"Kualitas Rendah / Fallback Gratis ({used_model}) — disarankan ulangi dengan Gemini 3.8 Flash untuk analisis lebih tajam.",
        )
    return "high", f"Kualitas Tinggi ({used_model})"


def image_bytes_to_data_url(img_bytes: bytes, max_dim: int = 1280) -> str:
    """Downscale image bytes safely and return a base64 JPEG data URL."""
    with Image.open(io.BytesIO(img_bytes)) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
            rgb = rgb.resize(new_size, Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=88, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract a JSON object from raw LLM text (handles fences and surrounding prose)."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Respons LLM kosong.")

    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start_idx = cleaned.find("{")
    if start_idx == -1:
        raise ValueError("Tidak ditemukan objek JSON ('{...}') di respons model.")

    depth = 0
    in_string = False
    escape = False
    for idx in range(start_idx, len(cleaned)):
        ch = cleaned[idx]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start_idx : idx + 1]
                    parsed = json.loads(candidate)
                    if isinstance(parsed, dict):
                        return parsed
                    break

    raise ValueError("Gagal mengekstrak JSON valid dari respons model.")


def _build_json_schema_response_format(pydantic_model: Type[BaseModel]) -> dict[str, Any]:
    return {
        "type": "json_schema",
        "json_schema": {
            "name": pydantic_model.__name__,
            "schema": pydantic_model.model_json_schema(),
        },
    }


class OpenRouterClient:
    """Resilient OpenRouter wrapper supporting structured output & fallback."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://openrouter.ai/api/v1",
        timeout_sec: float = 90.0,
        max_retries: int = 2,
        client: Any | None = None,
    ) -> None:
        if not api_key and client is None:
            raise LLMClientError("OPENROUTER_API_KEY belum diisi.")
        self.api_key = api_key
        self.base_url = base_url
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries
        self.client = client or OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout_sec,
            default_headers={
                "HTTP-Referer": "http://localhost:8501",
                "X-Title": "Affiliate AI Video Director",
            },
        )

    def _call_once(
        self,
        messages: list[dict[str, Any]],
        model: str,
        fallback_models: list[str] | None,
        format_mode: Literal["json_schema", "json_object", "none"],
        pydantic_model: Type[BaseModel],
        temperature: float = 0.3,
    ) -> tuple[str, str]:
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if fallback_models:
            kwargs["extra_body"] = {"models": fallback_models}
        if format_mode == "json_schema":
            kwargs["response_format"] = _build_json_schema_response_format(pydantic_model)
        elif format_mode == "json_object":
            kwargs["response_format"] = {"type": "json_object"}

        resp = self.client.chat.completions.create(**kwargs)
        content = resp.choices[0].message.content or ""
        actual_model = getattr(resp, "model", None) or model
        return content, str(actual_model)

    @staticmethod
    def _is_fail_fast_error(err_str: str) -> bool:
        lower = err_str.lower()
        return any(
            kw in lower
            for kw in (
                "429",
                "rate limit",
                "quota",
                "resource_exhausted",
                "404",
                "not found",
                "402",
                "401",
                "403",
                "model not available",
            )
        )

    def chat_json(
        self,
        messages: list[dict[str, Any]],
        primary_model: str,
        fallback_models: list[str] | None,
        pydantic_model: Type[T],
        temperature: float = 0.3,
        prefer_json_schema: bool = False,
    ) -> tuple[T, str]:
        """Execute chat completion and validate JSON against a Pydantic model."""
        candidates = [primary_model] + [m for m in (fallback_models or []) if m != primary_model]
        last_error: Exception | None = None

        for idx, current_model in enumerate(candidates):
            remaining_fallbacks = [m for m in candidates if m != current_model]
            format_mode: Literal["json_schema", "json_object", "none"] = (
                "json_schema" if prefer_json_schema else "json_object"
            )

            for attempt in range(self.max_retries + 2):
                try:
                    raw_text, actual_model = self._call_once(
                        messages=messages,
                        model=current_model,
                        fallback_models=remaining_fallbacks if idx == 0 else None,
                        format_mode=format_mode,
                        pydantic_model=pydantic_model,
                        temperature=temperature,
                    )
                    data = extract_json_object(raw_text)
                    validated = pydantic_model.model_validate(data)
                    return validated, actual_model
                except Exception as exc:
                    last_error = exc
                    err_str = str(exc)
                    err_lower = err_str.lower()
                    if format_mode != "none" and (
                        "response_format" in err_lower
                        or "json_object" in err_lower
                        or "json_schema" in err_lower
                        or "400" in err_str
                    ):
                        format_mode = "json_object" if format_mode == "json_schema" else "none"
                        continue
                    if self._is_fail_fast_error(err_str):
                        break

                    if attempt < self.max_retries:
                        time.sleep(1.5 * (attempt + 1))

        safe_msg = redact_secrets(str(last_error or "Unknown OpenRouter error"), [self.api_key])
        raise LLMClientError(f"Gagal memanggil OpenRouter setelah fallback/retry: {safe_msg}")


class GeminiClient:
    """Google Gemini client supporting structured JSON schema output & fast 404/429 failover (T02)."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/",
        timeout_sec: float = 60.0,
        max_retries: int = 1,
        client: Any | None = None,
    ) -> None:
        if not api_key and client is None:
            raise LLMClientError("GEMINI_API_KEY belum diisi.")
        self.api_key = api_key
        self.base_url = base_url
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries
        self.client = client or OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout_sec,
        )

    def _call_once(
        self,
        messages: list[dict[str, Any]],
        model: str,
        format_mode: Literal["json_schema", "json_object", "none"],
        pydantic_model: Type[BaseModel],
        temperature: float = 0.3,
    ) -> tuple[str, str]:
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if format_mode == "json_schema":
            kwargs["response_format"] = _build_json_schema_response_format(pydantic_model)
        elif format_mode == "json_object":
            kwargs["response_format"] = {"type": "json_object"}

        resp = self.client.chat.completions.create(**kwargs)
        content = resp.choices[0].message.content or ""
        actual_model = getattr(resp, "model", None) or model
        return content, str(actual_model)

    @staticmethod
    def _is_quota_error(err_str: str) -> bool:
        lower = err_str.lower()
        return any(
            kw in lower
            for kw in ("429", "quota", "resource_exhausted", "exceeded", "rate limit")
        )

    def chat_json(
        self,
        messages: list[dict[str, Any]],
        primary_model: str,
        fallback_models: list[str] | None,
        pydantic_model: Type[T],
        temperature: float = 0.3,
        prefer_json_schema: bool = True,
    ) -> tuple[T, str]:
        """Call Gemini models with structured schema output and fail fast on 404/429."""
        candidates = [primary_model] + [m for m in (fallback_models or []) if m != primary_model]
        last_error: Exception | None = None
        quota_error: Exception | None = None

        for current_model in candidates:
            format_mode: Literal["json_schema", "json_object", "none"] = (
                "json_schema" if prefer_json_schema else "json_object"
            )
            for attempt in range(self.max_retries + 2):
                try:
                    raw_text, actual_model = self._call_once(
                        messages=messages,
                        model=current_model,
                        format_mode=format_mode,
                        pydantic_model=pydantic_model,
                        temperature=temperature,
                    )
                    data = extract_json_object(raw_text)
                    validated = pydantic_model.model_validate(data)
                    return validated, actual_model
                except Exception as exc:
                    last_error = exc
                    err_str = str(exc)
                    err_lower = err_str.lower()
                    if format_mode != "none" and (
                        "response_format" in err_lower
                        or "json_object" in err_lower
                        or "json_schema" in err_lower
                        or "400" in err_str
                    ):
                        format_mode = "json_object" if format_mode == "json_schema" else "none"
                        continue
                    if self._is_quota_error(err_str):
                        quota_error = quota_error or exc
                        break
                    if "404" in err_str or "not found" in err_lower:
                        break
                    if attempt < self.max_retries:
                        time.sleep(1.0)

        chosen_err = quota_error or last_error
        safe_msg = redact_secrets(str(chosen_err or "Unknown Gemini error"), [self.api_key])
        raise LLMClientError(f"Gemini gagal / limit tercapai: {safe_msg}")


class HybridLLMRouter:
    """Routes requests to Gemini 3.8 Flash first, with transparent fallback & quality tier tracking (T02)."""

    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
        openrouter_client: OpenRouterClient | None = None,
    ) -> None:
        if gemini_client is None and openrouter_client is None:
            raise LLMClientError("Minimal salah satu GEMINI_API_KEY atau OPENROUTER_API_KEY harus diisi.")
        self.gemini_client = gemini_client
        self.openrouter_client = openrouter_client
        self.last_fallback_reason: str = ""
        self.last_quality_tier: Literal["high", "low_fallback"] = "high"

    @staticmethod
    def _summarize_gemini_error(err_msg: str) -> str:
        low = err_msg.lower()
        if any(k in low for k in ("429", "quota", "resource_exhausted", "rate limit")):
            return "Kuota/RPM Gemini sedang penuh (429)"
        if "404" in low or "not found" in low:
            return "Model Gemini utama tidak ditemukan / sudah pensiun (404)"
        if "401" in low or "403" in low or "api_key_invalid" in low or "invalid api key" in low:
            return "GEMINI_API_KEY tidak valid atau ditolak (401/403)"
        return err_msg[:140]

    def chat_json(
        self,
        messages: list[dict[str, Any]],
        pydantic_model: Type[T],
        gemini_primary: str = "gemini-3.8-flash",
        gemini_fallbacks: list[str] | None = None,
        openrouter_primary: str = "google/gemma-3-27b-it:free",
        openrouter_fallbacks: list[str] | None = None,
        temperature: float = 0.3,
        require_high_quality: bool = False,
    ) -> tuple[T, str]:
        """Try Gemini first; on failure/404/429, fall back transparently or block if `require_high_quality=True`."""
        self.last_fallback_reason = ""
        self.last_quality_tier = "high"
        gemini_err: str | None = None

        if self.gemini_client is not None:
            try:
                res, used_model = self.gemini_client.chat_json(
                    messages=messages,
                    primary_model=gemini_primary,
                    fallback_models=gemini_fallbacks,
                    pydantic_model=pydantic_model,
                    temperature=temperature,
                )
                label = f"gemini:{used_model}"
                self.last_quality_tier, _ = assess_model_quality_tier(label)
                return res, label
            except Exception as exc:
                gemini_err = redact_secrets(str(exc), [self.gemini_client.api_key])
                self.last_fallback_reason = self._summarize_gemini_error(gemini_err)

        if require_high_quality and ":free" in (openrouter_primary or "").lower():
            raise LLMClientError(
                f"Mode Kualitas Tinggi menolak fallback ke model gratis kecil ({self.last_fallback_reason or 'Gemini tidak aktif'}). "
                "Periksa GEMINI_API_KEY / nama model Gemini atau matikan kunci Mode Kualitas Tinggi."
            )

        if self.openrouter_client is not None:
            try:
                res, used_model = self.openrouter_client.chat_json(
                    messages=messages,
                    primary_model=openrouter_primary,
                    fallback_models=openrouter_fallbacks,
                    pydantic_model=pydantic_model,
                    temperature=temperature,
                )
                label = (
                    f"openrouter:{used_model} (fallback dari Gemini)"
                    if gemini_err
                    else f"openrouter:{used_model}"
                )
                self.last_quality_tier, _ = assess_model_quality_tier(label)
                return res, label
            except Exception as exc:
                or_err = redact_secrets(str(exc), [self.openrouter_client.api_key])
                if gemini_err:
                    raise LLMClientError(
                        f"Gemini gagal ({gemini_err}) dan OpenRouter fallback juga gagal ({or_err})."
                    ) from exc
                raise LLMClientError(or_err) from exc

        raise LLMClientError(gemini_err or "Tidak ada provider LLM yang aktif.")
