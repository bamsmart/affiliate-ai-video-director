"""Configuration loader, Google Flow model capability specs, & credit estimator."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "config.yaml"

DEFAULT_FLOW_MODELS: dict[str, dict[str, Any]] = {
    "omni_1_2": {
        "label": "Gemini Omni Flash 1.2 (Default Talking 3–15 dtk)",
        "valid_durations": list(range(3, 16)),
        "ingredients_duration_sec": None,
        "max_ingredients": 7,
        "supports_ingredients": True,
        "supports_characters_voice": True,
        "supports_voice_ref": True,
        "supports_first_last_frame": False,
        "supports_extend": False,
        "supports_conversational_edit": True,
        "free_account_max_sec": 10,
        "credits": {
            "p720_first_10s_per_sec": 3,
            "p720_after_10s_per_sec": 6,
            "p360_draft_per_sec": 1,
        },
    },
    "veo_3_1_fast": {
        "label": "Veo 3.1 Fast (Ingredients 8 dtk / First+Last 4/6/8 dtk)",
        "valid_durations": [4, 6, 8],
        "ingredients_duration_sec": 8,
        "max_ingredients": 3,
        "supports_ingredients": True,
        "supports_characters_voice": False,
        "supports_voice_ref": True,
        "supports_first_last_frame": True,
        "supports_extend": True,
        "extend_source_sec": 8,
        "extend_added_sec": 7,
        "extend_runs_on": "veo_3_1_lite",
        "supports_conversational_edit": False,
        "free_account_max_sec": 8,
        "credits": {"p720_per_clip": 20, "p360_draft_per_clip": 10},
    },
    "veo_3_1_quality": {
        "label": "Veo 3.1 Quality (Hero / Transisi Presisi 4/6/8 dtk)",
        "valid_durations": [4, 6, 8],
        "ingredients_duration_sec": 8,
        "max_ingredients": 3,
        "supports_ingredients": True,
        "supports_characters_voice": False,
        "supports_voice_ref": True,
        "supports_first_last_frame": True,
        "supports_extend": True,
        "extend_source_sec": 8,
        "extend_added_sec": 7,
        "extend_runs_on": "veo_3_1_lite",
        "supports_conversational_edit": False,
        "free_account_max_sec": 8,
        "credits": {"p720_per_clip": 100, "p360_draft_per_clip": 40},
    },
    "veo_3_1_lite": {
        "label": "Veo 3.1 Lite (Extend / Draft B-Roll Cepat 4/6/8 dtk)",
        "valid_durations": [4, 6, 8],
        "ingredients_duration_sec": None,
        "max_ingredients": 0,
        "supports_ingredients": False,
        "supports_characters_voice": False,
        "supports_voice_ref": False,
        "supports_first_last_frame": False,
        "supports_extend": True,
        "supports_conversational_edit": False,
        "free_account_max_sec": 8,
        "credits": {"p720_per_clip": 10, "p360_draft_per_clip": 5},
    },
}


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load YAML configuration and environment variables from .env."""
    load_dotenv(override=False)
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with cfg_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data


def get_flow_models_config(cfg: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    """Return merged Google Flow model profiles from config.yaml with safe defaults."""
    raw = (cfg or {}).get("flow_models")
    if not isinstance(raw, dict):
        return dict(DEFAULT_FLOW_MODELS)
    merged: dict[str, dict[str, Any]] = {}
    for key, default_spec in DEFAULT_FLOW_MODELS.items():
        override = raw.get(key)
        if isinstance(override, dict):
            merged[key] = {**default_spec, **override}
        else:
            merged[key] = dict(default_spec)
    for extra_k, extra_v in raw.items():
        if extra_k not in merged and isinstance(extra_v, dict):
            merged[extra_k] = dict(extra_v)
    return merged


def get_flow_model_spec(model_id: str, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return capability spec for a specific Flow model ID."""
    models = get_flow_models_config(cfg)
    return models.get(model_id, models["omni_1_2"])


def estimate_flow_credits(
    flow_model: str,
    durations_sec: list[int],
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Estimate Google Flow credit consumption (720p vs 360p draft) and free-tier warnings (T18)."""
    spec = get_flow_model_spec(flow_model, cfg)
    credits_cfg = spec.get("credits", {})
    clean_durs = [max(1, int(d)) for d in durations_sec if d and int(d) > 0] or [10]
    total_sec = sum(clean_durs)

    p720 = 0
    p360 = 0
    if "p720_first_10s_per_sec" in credits_cfg:
        r_first = int(credits_cfg.get("p720_first_10s_per_sec", 3))
        r_after = int(credits_cfg.get("p720_after_10s_per_sec", 6))
        r_360 = int(credits_cfg.get("p360_draft_per_sec", 1))
        for d in clean_durs:
            first_part = min(10, d)
            extra_part = max(0, d - 10)
            p720 += first_part * r_first + extra_part * r_after
            p360 += d * r_360
    else:
        per_720 = int(credits_cfg.get("p720_per_clip", 20))
        per_360 = int(credits_cfg.get("p360_draft_per_clip", 10))
        p720 = len(clean_durs) * per_720
        p360 = len(clean_durs) * per_360

    free_cap = int(spec.get("free_account_max_sec", 10) or 10)
    exceeds_free_cap = any(d > free_cap for d in clean_durs)
    tips: list[str] = [
        f"Render draft di 360p (~{p360} kredit) untuk cek bentuk produk & gerak bibir, lalu upscale hanya klip pemenang ke 720p (~{p720} kredit)."
    ]
    if flow_model == "omni_1_2" and exceeds_free_cap:
        tips.append(
            "Klip >10 detik di Omni 1.2 memakai tarif 2x setelah detik ke-10 (15 dtk ≈ 60 kredit) dan akun gratis dibatasi maks 10 detik — pilih durasi 10 detik bila ingin hemat 50% kredit."
        )
    return {
        "flow_model": flow_model,
        "clip_count": len(clean_durs),
        "total_duration_sec": total_sec,
        "credits_720p": p720,
        "credits_360p_draft": p360,
        "exceeds_free_account_cap": exceeds_free_cap,
        "tips": tips,
    }


def _clean_secret_value(raw: Any) -> str:
    """Normalize secret strings and strip accidental extra wrapping quotes."""
    if raw is None:
        return ""
    text = str(raw).strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ('"', "'"):
        text = text[1:-1].strip()
    return text


def get_secret_or_env(key: str, default: str = "") -> str:
    """Read a setting from environment/.env first, falling back safely to st.secrets on Cloud."""
    load_dotenv(override=False)
    env_val = _clean_secret_value(os.getenv(key, ""))
    if env_val:
        return env_val

    target_lower = key.lower()
    for env_k, env_v in os.environ.items():
        if env_k.lower() == target_lower:
            cleaned = _clean_secret_value(env_v)
            if cleaned:
                return cleaned

    try:
        import streamlit as st

        secrets_dict = st.secrets.to_dict() if hasattr(st.secrets, "to_dict") else dict(st.secrets)
        if key in secrets_dict:
            cleaned = _clean_secret_value(secrets_dict[key])
            if cleaned:
                return cleaned
        for k, v in secrets_dict.items():
            if isinstance(v, dict):
                for sub_k, sub_v in v.items():
                    if str(sub_k).lower() == target_lower:
                        cleaned = _clean_secret_value(sub_v)
                        if cleaned:
                            return cleaned
            elif str(k).lower() == target_lower:
                cleaned = _clean_secret_value(v)
                if cleaned:
                    return cleaned
    except Exception:
        pass

    return default


def format_env_as_streamlit_toml(values: dict[str, str]) -> str:
    """Format key-value pairs into valid Streamlit Cloud Secrets TOML."""
    ordered_keys = ["GEMINI_API_KEY", "GEMINI_MODEL", "OPENROUTER_API_KEY", "APP_PIN"]
    lines = ["# Tempelkan (Paste) seluruh isi ini ke Streamlit Cloud -> Settings -> Secrets"]
    for k in ordered_keys:
        val = _clean_secret_value(values.get(k, ""))
        if k == "GEMINI_MODEL" and not val:
            val = "gemini-3.8-flash"
        if val:
            escaped = val.replace("\\", "\\\\").replace('"', '\\"')
            lines.append(f'{k} = "{escaped}"')
    return "\n".join(lines) + "\n"


def get_gemini_api_key(override_key: str | None = None) -> str:
    """Return the Gemini API key from override, .env, or Streamlit Cloud secrets."""
    if override_key and override_key.strip():
        return override_key.strip()
    return get_secret_or_env("GEMINI_API_KEY")


def get_gemini_model_override() -> str:
    """Return optional GEMINI_MODEL override from .env or Streamlit Cloud secrets."""
    return get_secret_or_env("GEMINI_MODEL")


def get_openrouter_api_key(override_key: str | None = None) -> str:
    """Return the OpenRouter API key from override, .env, or Streamlit Cloud secrets."""
    if override_key and override_key.strip():
        return override_key.strip()
    return get_secret_or_env("OPENROUTER_API_KEY")


def get_app_pin() -> str:
    """Return optional APP_PIN passcode configured in .env or Streamlit Cloud secrets."""
    return get_secret_or_env("APP_PIN")


def redact_secrets(text: str, extra_secrets: list[str] | None = None) -> str:
    """Mask API keys, PINs, and bearer tokens from text before logging or displaying."""
    if not text:
        return text

    redacted = text
    candidates: list[str] = []
    for key_name in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "APP_PIN"):
        val = get_secret_or_env(key_name)
        if val:
            candidates.append(val)
    if extra_secrets:
        candidates.extend([s.strip() for s in extra_secrets if s and s.strip()])

    for secret in candidates:
        if len(secret) >= 6:
            redacted = redacted.replace(secret, "[REDACTED]")

    redacted = re.sub(r"AIza[0-9A-Za-z_-]{20,}", "[REDACTED]", redacted)
    redacted = re.sub(r"sk-or-v1-[A-Za-z0-9_-]{8,}", "[REDACTED]", redacted)
    redacted = re.sub(r"(Bearer\s+)[A-Za-z0-9._-]{8,}", r"\1[REDACTED]", redacted, flags=re.IGNORECASE)
    return redacted
