"""Finalise Google Flow prompts with Claude (PRIVATE edition only).

PUBLIC edition  : the app runs as-is (prompts come from Gemini/OpenRouter).
PRIVATE edition : the raw Gemini scene prompts are refined again by Claude through
                  the Claude Code CLI (`claude -p`), logged in with the laptop
                  owner's Claude Pro/Max subscription. No API key is used.

The default edition is PRIVATE and can be switched with a toggle in the UI.
Setting the env var `APP_MODE=public` locks the app to PUBLIC and hides the
toggle (use this on Streamlit Cloud or any shared server). The private edition
is for personal use on a laptop where Claude Code is installed and logged in.
User-facing messages stay in Indonesian.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel, Field, ValidationError

from src.blueprint_engine import count_words
from src.config import REPO_ROOT, get_secret_or_env
from src.llm_client import extract_json_object

AppMode = Literal["public", "private"]
VoiceMode = Literal["ai_character", "own_voice"]

VOICE_MODE_INSTRUCTIONS: dict[str, str] = {
    "ai_character": (
        "## VOICE MODE: AI CHARACTER VOICE IN THE PROMPT\n"
        "Every scene prompt carries its VO line in the Audio sentence spoken by the @Talent Character voice, "
        "exactly as described in the skill."
    ),
    "own_voice": (
        "## VOICE MODE: CREATOR RECORDS THEIR OWN VOICE\n"
        "Do NOT put any spoken line in the prompts. Every prompt's Audio sentence is ambience only, e.g. "
        "'Audio: soft outdoor breeze ambience only.' Still fill vo_id with the line the creator will record "
        "for that scene (same word budget), and in capcut_steps_id explain recording the full VO in one take "
        "on the phone and splitting it per scene. Visual mouths stay closed or the talent is filmed from the side."
    ),
}

SKILL_PATH = REPO_ROOT / "src" / "skills" / "flow_prompt_enhancer.md"
# Director references shared with the Gemini pipeline; sent as extra context for higher-quality rewrites.
REFERENCE_DIR = REPO_ROOT / ".agents" / "skills" / "affiliate-video-director-pro" / "references"
REFERENCE_FILES = ("category-playbook.md", "veo-flow-production.md", "policy-antiban.md")
DEFAULT_CLAUDE_MODEL = "claude-opus-5-5"
WORDS_PER_SEC = 2.3
TAIL_SEC = 0.7
VEO_DURATIONS = {4, 6, 8}
OMNI_MIN_SEC, OMNI_MAX_SEC = 3, 15
DEFAULT_TIMEOUT_SEC = 600

PUBLIC_NOTICE_ID = (
    "Anda memakai **versi PUBLIC**. Prompt per scene dibuat oleh Gemini (dengan cadangan OpenRouter) "
    "dan ditampilkan apa adanya. Fitur **Finalisasi dengan Claude** hanya ada di versi PRIVATE, "
    "yang berjalan di laptop pemilik dan memakai langganan Claude pribadinya."
)
PUBLIC_LOCKED_NOTICE_ID = "Versi dikunci ke PUBLIC oleh pengaturan server (`APP_MODE=public`)."
PRIVATE_NOTICE_ID = (
    "Anda memakai **versi PRIVATE**. Setelah prompt Gemini jadi, tombol **Finalisasi dengan Claude** "
    "mengirim naskah scene ke Claude Code di laptop ini. Setiap finalisasi **memakai kuota langganan Claude Anda**. "
    "Versi ini hanya untuk dipakai sendiri. Jangan di-deploy atau dibagikan ke orang lain."
)


# ── Edition & CLI status ─────────────────────────────────────────────────────


def _app_mode_setting() -> str:
    return (get_secret_or_env("APP_MODE", "") or "").strip().lower()


def is_app_mode_locked_public() -> bool:
    """True when the server explicitly sets APP_MODE=public (e.g. Streamlit Cloud): no toggle is offered."""
    return _app_mode_setting() == "public"


def get_app_mode() -> AppMode:
    """Default edition: 'private', unless the server locks it with APP_MODE=public."""
    return "public" if is_app_mode_locked_public() else "private"


def resolve_app_mode(private_toggle: bool | None) -> AppMode:
    """Apply the UI toggle on top of the default. A public lock always wins."""
    if is_app_mode_locked_public():
        return "public"
    if private_toggle is None:
        return get_app_mode()
    return "private" if private_toggle else "public"


@dataclass(frozen=True)
class ClaudeCliStatus:
    available: bool
    path: str
    message_id: str


def get_claude_cli_status(which: Callable[[str], str | None] = shutil.which) -> ClaudeCliStatus:
    """Locate the Claude Code CLI (env CLAUDE_CLI_PATH overrides PATH lookup)."""
    custom = (get_secret_or_env("CLAUDE_CLI_PATH", "") or "").strip()
    if custom:
        if Path(custom).is_file():
            return ClaudeCliStatus(True, custom, f"Claude Code ditemukan: `{custom}`")
        return ClaudeCliStatus(False, "", f"CLAUDE_CLI_PATH=`{custom}` tidak ditemukan.")
    found = which("claude")
    if found:
        return ClaudeCliStatus(True, found, f"Claude Code ditemukan: `{found}`")
    return ClaudeCliStatus(
        False,
        "",
        "Claude Code belum terinstal di laptop ini. Jalankan `npm install -g @anthropic-ai/claude-code`, "
        "lalu ketik `claude` sekali di terminal dan login dengan akun Claude Anda.",
    )


# ── Result schema ────────────────────────────────────────────────────────────


class EnhancedSetupStep(BaseModel):
    title_id: str = Field(..., min_length=1)
    instruction_id: str = Field(default="")
    prompt_en: str = Field(default="")


class EnhancedScene(BaseModel):
    scene_number: int = Field(..., ge=1)
    role: str = Field(..., min_length=1)
    model: str = Field(..., min_length=1, description="'Omni Flash 1.2', 'Veo 3.1', or 'Rekam HP' (real phone clip).")
    duration_sec: int = Field(..., ge=1, le=15)
    flow_step: str = Field(default="New")
    on_screen_text_id: str = Field(default="")
    prompt_en: str = Field(default="")
    vo_id: str = Field(default="")
    vo_word_count: int = Field(default=0, ge=0)


class EnhancedFlowPackage(BaseModel):
    notes_id: list[str] = Field(default_factory=list)
    setup: list[EnhancedSetupStep] = Field(default_factory=list)
    scenes: list[EnhancedScene] = Field(..., min_length=1)
    capcut_steps_id: list[str] = Field(default_factory=list)
    claims_to_check_id: list[str] = Field(default_factory=list)


@dataclass
class EnhanceResult:
    package: EnhancedFlowPackage
    issues: list[str]
    attempts: int
    model_label: str


class FlowEnhancerError(RuntimeError):
    """Raised when Claude finalisation cannot produce a usable package."""


# ── Automatic validation ─────────────────────────────────────────────────────


def max_vo_words(duration_sec: int) -> int:
    return max(0, math.floor((duration_sec - TAIL_SEC) * WORDS_PER_SEC))


def _is_veo(model: str) -> bool:
    return "veo" in model.lower()


def _is_phone(model: str) -> bool:
    low = model.lower()
    return "rekam" in low or "hp" in low.split() or "phone" in low


def validate_package(pkg: EnhancedFlowPackage, voice_mode: VoiceMode = "ai_character") -> list[str]:
    """Return human-readable issues (in Indonesian, shown in the UI). Empty list means it passed."""
    issues: list[str] = []
    expected = list(range(1, len(pkg.scenes) + 1))
    if [s.scene_number for s in pkg.scenes] != expected:
        issues.append("Nomor scene tidak berurutan mulai dari 1.")

    for sc in pkg.scenes:
        tag = f"Scene {sc.scene_number}"
        words = count_words(sc.vo_id)
        if sc.vo_id and words > max_vo_words(sc.duration_sec):
            issues.append(
                f"{tag}: VO {words} kata melebihi batas {max_vo_words(sc.duration_sec)} kata untuk {sc.duration_sec} detik."
            )
        if _is_veo(sc.model) and sc.duration_sec not in VEO_DURATIONS:
            issues.append(f"{tag}: Veo 3.1 hanya 4/6/8 detik, bukan {sc.duration_sec} detik.")
        if not _is_veo(sc.model) and not _is_phone(sc.model) and not (OMNI_MIN_SEC <= sc.duration_sec <= OMNI_MAX_SEC):
            issues.append(f"{tag}: Omni Flash hanya 3–15 detik.")
        if _is_phone(sc.model):
            continue
        prompt = sc.prompt_en
        if not prompt.strip():
            issues.append(f"{tag}: prompt kosong.")
            continue
        if "@ProductAuthority" not in prompt:
            issues.append(f"{tag}: prompt tidak men-tag @ProductAuthority.")
        if "[" in prompt or "]" in prompt:
            issues.append(f"{tag}: prompt masih berisi kurung siku/placeholder.")
        if re.search(r"\bjump to\b", prompt, re.IGNORECASE):
            issues.append(f"{tag}: prompt memakai 'Jump to' (fitur sudah tidak ada di Flow).")
        if voice_mode == "ai_character" and sc.vo_id and _normalize(sc.vo_id) not in _normalize(prompt):
            issues.append(f"{tag}: kalimat VO tidak sama persis dengan yang ada di dalam prompt.")
        if voice_mode == "own_voice" and re.search(r"\bsay(?:s|ing)\b", prompt, re.IGNORECASE):
            issues.append(f"{tag}: mode suara sendiri, tapi prompt masih berisi kalimat yang diucapkan.")
    return issues


def _normalize(text: str) -> str:
    return re.sub(r"[^\w@]+", " ", (text or "").lower()).strip()


def recount_words(pkg: EnhancedFlowPackage) -> EnhancedFlowPackage:
    scenes = [s.model_copy(update={"vo_word_count": count_words(s.vo_id)}) for s in pkg.scenes]
    return pkg.model_copy(update={"scenes": scenes})


# ── Prompt for Claude ────────────────────────────────────────────────────────


def load_skill_text(path: Path = SKILL_PATH) -> str:
    if not path.is_file():
        raise FlowEnhancerError(f"File skill tidak ditemukan: {path}")
    text = path.read_text(encoding="utf-8")
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4 :]
    return text.strip()


JSON_CONTRACT = """
## RESPONSE FORMAT (MANDATORY)
Reply with ONE valid JSON object only: no other text and no code fences. Do not use any tools.
Fields ending in `_id` are written in natural Indonesian; fields ending in `_en` are written in English.
{
  "notes_id": ["fixes made and assumptions, 3-6 items"],
  "setup": [{"title_id": "...", "instruction_id": "...", "prompt_en": "Nano Banana prompt if any, otherwise empty"}],
  "scenes": [{
    "scene_number": 1, "role": "Hook", "model": "Omni Flash 1.2 | Veo 3.1 | Rekam HP",
    "duration_sec": 4, "flow_step": "New | Save frame -> reference | First+Last frame | Rekam HP",
    "on_screen_text_id": "max 6 words", "prompt_en": "final paste-ready prompt (empty for Rekam HP)",
    "vo_id": "the VO line exactly as it appears inside prompt_en", "vo_word_count": 7
  }],
  "capcut_steps_id": ["CapCut assembly steps"],
  "claims_to_check_id": ["max 3 short items: objective claims marked * only"]
}
"""


def load_reference_text(ref_dir: Path = REFERENCE_DIR, names: tuple[str, ...] = REFERENCE_FILES) -> str:
    """Concatenate the director reference docs that exist; missing files are skipped."""
    blocks = []
    for name in names:
        path = ref_dir / name
        if path.is_file():
            blocks.append(f"### Reference: {name}\n{path.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(blocks)


def get_claude_model() -> str:
    """Model for Claude Code: CLAUDE_MODEL env/secret, else Claude Opus 5.5."""
    return (get_secret_or_env("CLAUDE_MODEL", "") or "").strip() or DEFAULT_CLAUDE_MODEL


def build_enhancer_prompt(
    raw_scenes_text: str,
    product_context: str,
    skill_text: str,
    reference_text: str = "",
    voice_mode: VoiceMode = "ai_character",
) -> str:
    refs = (
        "## DIRECTOR REFERENCES (category actions, Flow production limits, policy)\n"
        "Use these to choose safe actions for the product category and valid model durations.\n\n"
        f"{reference_text.strip()}\n\n"
        if reference_text.strip()
        else ""
    )
    return (
        "You are a senior affiliate video director. Think through every scene carefully before answering: "
        "check the setting, scale, actor, single action, continuity sentences, voice source, duration and "
        "word budget of each scene, then write the final prompts. Quality matters more than speed. "
        "The copy must be bold, playful and scroll-stopping for TikTok/Shopee: never stiff or over-cautious; "
        "only the hard policy lines in the skill limit it.\n\n"
        "Follow the skill below strictly.\n\n"
        f"{skill_text}\n\n{refs}{VOICE_MODE_INSTRUCTIONS[voice_mode]}\n\n{JSON_CONTRACT}\n"
        "## PRODUCT INFO\n"
        f"{product_context.strip() or '(none)'}\n\n"
        "## RAW SCENE SCRIPT (from Gemini)\n"
        f"{raw_scenes_text.strip()}\n"
    )


# ── Claude Code CLI invocation ───────────────────────────────────────────────

Runner = Callable[[list[str], str, int, dict[str, str]], tuple[int, str, str]]


def _default_runner(cmd: list[str], stdin_text: str, timeout: int, env: dict[str, str]) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory(prefix="flow_enhancer_") as cwd:
        proc = subprocess.run(
            cmd,
            input=stdin_text,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env=env,
        )
    return proc.returncode, proc.stdout, proc.stderr


def _subscription_env() -> dict[str, str]:
    """Remove API-key variables so the CLI uses the logged-in Claude subscription."""
    env = dict(os.environ)
    for key in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        env.pop(key, None)
    return env


def call_claude_cli(prompt: str, cli_path: str, model: str = "", timeout: int = DEFAULT_TIMEOUT_SEC, runner: Runner | None = None) -> str:
    cmd = [cli_path, "-p", "--output-format", "json"]
    if model:
        cmd += ["--model", model]
    run = runner or _default_runner
    try:
        code, out, err = run(cmd, prompt, timeout, _subscription_env())
    except subprocess.TimeoutExpired as exc:
        raise FlowEnhancerError(f"Claude tidak menjawab dalam {timeout} detik.") from exc
    except OSError as exc:
        raise FlowEnhancerError(f"Gagal menjalankan Claude Code: {exc}") from exc

    envelope: dict[str, Any] | None = None
    try:
        parsed = json.loads(out) if out.strip() else None
        envelope = parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        envelope = None

    if envelope is not None and envelope.get("is_error"):
        raise FlowEnhancerError(_friendly_cli_error(str(envelope.get("result") or envelope.get("subtype") or "")))
    if code != 0 and envelope is None:
        raise FlowEnhancerError(_friendly_cli_error(err or out))
    if envelope is not None:
        return str(envelope.get("result") or "")
    return out


def _friendly_cli_error(detail: str) -> str:
    low = detail.lower()
    if "credit balance" in low:
        return (
            "Claude Code sedang login dengan akun Console (saldo API), bukan langganan Claude Pro/Max. "
            "Buka terminal, ketik `claude`, jalankan `/logout`, lalu `/login` dan pilih akun Claude dengan langganan. "
            "Cek dengan `/status`. Tidak perlu isi saldo."
        )
    if "not available" in low and ("opus" in low or "model" in low):
        return (
            "Model Claude yang dipilih tidak tersedia untuk paket langganan Anda. "
            "Isi `CLAUDE_MODEL=sonnet` di `.env` lalu jalankan ulang app, atau pakai paket yang mendukung Opus."
        )
    if any(k in low for k in ("usage limit", "rate limit", "limit reached", "quota")):
        return "Kuota langganan Claude sedang habis. Coba lagi setelah kuota pulih; prompt Gemini tetap bisa dipakai."
    if any(k in low for k in ("login", "not logged", "authenticate", "unauthorized", "401")):
        return "Claude Code belum login. Buka terminal, ketik `claude`, lalu login dengan akun Claude Anda."
    short = detail.strip().splitlines()[-1][:300] if detail.strip() else "tanpa pesan"
    return f"Claude Code gagal: {short}"


def _parse_package(text: str) -> EnhancedFlowPackage:
    data = extract_json_object(text)
    return EnhancedFlowPackage.model_validate(data)


def enhance_flow_prompts(
    raw_scenes_text: str,
    product_context: str = "",
    *,
    cli_path: str | None = None,
    model: str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SEC,
    runner: Runner | None = None,
    skill_text: str | None = None,
    reference_text: str | None = None,
    voice_mode: VoiceMode = "ai_character",
) -> EnhanceResult:
    """Send raw scenes to Claude Code, parse & validate, retry once with feedback."""
    if not raw_scenes_text.strip():
        raise FlowEnhancerError("Naskah scene kosong.")
    path = cli_path or get_claude_cli_status().path
    if not path:
        raise FlowEnhancerError(get_claude_cli_status().message_id)
    chosen_model = model if model is not None else get_claude_model()
    base_prompt = build_enhancer_prompt(
        raw_scenes_text,
        product_context,
        skill_text or load_skill_text(),
        load_reference_text() if reference_text is None else reference_text,
        voice_mode,
    )

    prompt = base_prompt
    best: tuple[EnhancedFlowPackage, list[str]] | None = None
    last_error = ""
    for attempt in (1, 2):
        try:
            text = call_claude_cli(prompt, path, chosen_model, timeout, runner)
            pkg = recount_words(_parse_package(text))
        except (ValueError, ValidationError) as exc:
            last_error = f"Format jawaban Claude tidak valid: {str(exc)[:200]}"
            prompt = base_prompt + "\n\nYour previous reply was not valid JSON in the required format. Reply again with JSON ONLY."
            continue
        issues = validate_package(pkg, voice_mode)
        if best is None or len(issues) < len(best[1]):
            best = (pkg, issues)
        if not issues:
            break
        prompt = (
            base_prompt
            + "\n\nYour previous reply failed automatic validation. Fix every issue below and send the complete JSON again:\n- "
            + "\n- ".join(issues)
        )
    if best is None:
        raise FlowEnhancerError(last_error or "Claude tidak menghasilkan jawaban.")
    return EnhanceResult(
        package=best[0],
        issues=best[1],
        attempts=attempt,
        model_label=f"Claude Code ({chosen_model or 'model default'})",
    )


# ── Export ───────────────────────────────────────────────────────────────────


def render_package_markdown(pkg: EnhancedFlowPackage, title: str = "") -> str:
    lines = [f"# Prompt Final Google Flow (Claude){' — ' + title if title else ''}", ""]
    if pkg.notes_id:
        lines += ["## Catatan perbaikan", *[f"- {n}" for n in pkg.notes_id], ""]
    if pkg.setup:
        lines += ["## Setup sekali", ""]
        for i, st_ in enumerate(pkg.setup, start=1):
            lines.append(f"{i}. **{st_.title_id}** {st_.instruction_id}".rstrip())
            if st_.prompt_en:
                lines += ["", "```", st_.prompt_en, "```", ""]
        lines.append("")
    for sc in pkg.scenes:
        lines += [
            f"## Scene {sc.scene_number} · {sc.role} · {sc.model} · {sc.duration_sec} dtk · {sc.flow_step}",
            f"Teks layar: **{sc.on_screen_text_id}**",
            "",
        ]
        if sc.prompt_en:
            lines += ["```", sc.prompt_en, "```", ""]
        if sc.vo_id:
            lines += [f"VO ({sc.vo_word_count} kata): {sc.vo_id}", ""]
    if pkg.capcut_steps_id:
        lines += ["## CapCut", *[f"{i}. {s}" for i, s in enumerate(pkg.capcut_steps_id, start=1)], ""]
    if pkg.claims_to_check_id:
        lines += ["## Klaim yang perlu dicek", *[f"- {c}" for c in pkg.claims_to_check_id], ""]
    return "\n".join(lines).rstrip() + "\n"


def format_package_plain_text(pkg: EnhancedFlowPackage) -> str:
    blocks = []
    for sc in pkg.scenes:
        blocks.append(
            f"=== SCENE {sc.scene_number} · {sc.role} · {sc.model} · {sc.duration_sec} detik · {sc.flow_step} ===\n"
            f"{sc.prompt_en or '(Rekam HP — lihat instruksi)'}\n"
            f"VO ({sc.vo_word_count} kata): {sc.vo_id}\n"
            f"Teks layar: {sc.on_screen_text_id}"
        )
    return "\n\n".join(blocks)


def save_package(pkg: EnhancedFlowPackage, project_dir: Path, title: str = "") -> dict[str, Path]:
    project_dir.mkdir(parents=True, exist_ok=True)
    json_path = project_dir / "flow_prompts_claude.json"
    md_path = project_dir / "flow_prompts_claude.md"
    json_path.write_text(pkg.model_dump_json(indent=2), encoding="utf-8")
    md_path.write_text(render_package_markdown(pkg, title), encoding="utf-8")
    return {"json": json_path, "md": md_path}


def load_saved_package(project_dir: Path) -> EnhancedFlowPackage | None:
    path = project_dir / "flow_prompts_claude.json"
    if not path.is_file():
        return None
    try:
        return EnhancedFlowPackage.model_validate_json(path.read_text(encoding="utf-8"))
    except (ValidationError, ValueError):
        return None
