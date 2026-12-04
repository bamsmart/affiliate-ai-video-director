"""Tests for the PRIVATE Claude finalisation step (no real Claude calls)."""

import json
from pathlib import Path

import pytest

from src import flow_enhancer as fe

GOOD_PROMPT = (
    "@Talent, a natural adult Indonesian man wearing a plain olive t-shirt, sets @ProductAuthority down on a terrace. "
    "Continuous 4-second 9:16 vertical medium-wide shot. Audio: @Talent's voice is heard as a calm off-screen voice-over, "
    "saying in natural casual Indonesian: Mau santai rebahan di teras, tanpa ribet? Soft outdoor breeze ambience underneath. "
    "Clean unbranded background, plain surfaces, blank screens."
)


def _pkg(**scene_overrides) -> dict:
    scene = {
        "scene_number": 1,
        "role": "Hook",
        "model": "Omni Flash 1.2",
        "duration_sec": 4,
        "flow_step": "New",
        "on_screen_text_id": "Rebahan di Teras, Tanpa Ribet?",
        "prompt_en": GOOD_PROMPT,
        "vo_id": "Mau santai rebahan di teras, tanpa ribet?",
        "vo_word_count": 99,
    }
    scene.update(scene_overrides)
    return {"notes_id": ["setting dipindah ke teras"], "setup": [], "scenes": [scene], "capcut_steps_id": [], "claims_to_check_id": []}


def _envelope(payload: dict) -> str:
    return json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": json.dumps(payload)})


class FakeRunner:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

    def __call__(self, cmd, stdin_text, timeout, env):
        self.calls.append({"cmd": cmd, "stdin": stdin_text, "env": env})
        return self.outputs.pop(0)


def test_app_mode_defaults_to_private_and_public_lock_wins(monkeypatch):
    monkeypatch.delenv("APP_MODE", raising=False)
    assert fe.get_app_mode() == "private"
    assert not fe.is_app_mode_locked_public()
    assert fe.resolve_app_mode(None) == "private"
    assert fe.resolve_app_mode(False) == "public"
    assert fe.resolve_app_mode(True) == "private"
    monkeypatch.setenv("APP_MODE", "PUBLIC")
    assert fe.is_app_mode_locked_public()
    assert fe.get_app_mode() == "public"
    assert fe.resolve_app_mode(True) == "public"


def test_cli_status_missing(monkeypatch):
    monkeypatch.delenv("CLAUDE_CLI_PATH", raising=False)
    status = fe.get_claude_cli_status(which=lambda _: None)
    assert not status.available
    assert "npm install -g @anthropic-ai/claude-code" in status.message_id


def test_word_budget_table_matches_skill():
    assert [fe.max_vo_words(d) for d in (3, 4, 5, 6, 7, 8, 10, 15)] == [5, 7, 9, 12, 14, 16, 21, 32]


def test_validator_flags_common_mistakes():
    pkg = fe.EnhancedFlowPackage.model_validate(
        _pkg(
            model="Veo 3.1",
            duration_sec=7,
            prompt_en="A [PLACEHOLDER] chair, Jump to next scene.",
            vo_id="satu dua tiga empat lima enam tujuh delapan sembilan sepuluh sebelas dua belas tiga belas empat belas lima belas",
        )
    )
    issues = " | ".join(fe.validate_package(pkg))
    assert "Veo 3.1 hanya 4/6/8" in issues
    assert "melebihi batas" in issues
    assert "@ProductAuthority" in issues
    assert "kurung siku" in issues
    assert "Jump to" in issues
    assert "VO tidak sama persis" in issues


def test_phone_scene_skips_prompt_checks():
    pkg = fe.EnhancedFlowPackage.model_validate(_pkg(model="Rekam HP", prompt_en="", duration_sec=8, vo_id="Tinggal buka rangkanya."))
    assert fe.validate_package(pkg) == []


def test_enhance_success_recounts_words_and_strips_api_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-should-not-leak")
    runner = FakeRunner([(0, _envelope(_pkg()), "")])
    res = fe.enhance_flow_prompts("=== SCENE 1 ===\nraw", "Product name: Kursi", cli_path="/bin/claude", model="", runner=runner, skill_text="SKILL")
    assert res.issues == []
    assert res.attempts == 1
    assert res.package.scenes[0].vo_word_count == 7
    call = runner.calls[0]
    assert call["cmd"][:4] == ["/bin/claude", "-p", "--output-format", "json"]
    assert "ANTHROPIC_API_KEY" not in call["env"]
    assert "Product name: Kursi" in call["stdin"] and "SKILL" in call["stdin"]


def test_enhance_retries_with_validation_feedback():
    bad = _pkg(duration_sec=3, vo_id="Mau santai rebahan di teras, tanpa ribet?")
    runner = FakeRunner([(0, _envelope(bad), ""), (0, _envelope(_pkg()), "")])
    res = fe.enhance_flow_prompts("raw", cli_path="/bin/claude", model="", runner=runner, skill_text="S")
    assert res.attempts == 2 and res.issues == []
    assert "failed automatic validation" in runner.calls[1]["stdin"]


def test_enhance_recovers_from_non_json_then_succeeds():
    runner = FakeRunner([(0, json.dumps({"is_error": False, "result": "maaf, ini bukan json"}), ""), (0, _envelope(_pkg()), "")])
    res = fe.enhance_flow_prompts("raw", cli_path="/bin/claude", model="", runner=runner, skill_text="S")
    assert res.package.scenes[0].role == "Hook"


def test_enhance_quota_error_is_friendly():
    runner = FakeRunner([(1, json.dumps({"is_error": True, "result": "Claude AI usage limit reached"}), "")])
    with pytest.raises(fe.FlowEnhancerError, match="Kuota langganan Claude"):
        fe.enhance_flow_prompts("raw", cli_path="/bin/claude", model="", runner=runner, skill_text="S")


def test_save_and_load_package(tmp_path: Path):
    pkg = fe.EnhancedFlowPackage.model_validate(_pkg())
    paths = fe.save_package(pkg, tmp_path, "Kursi SEEKDAY")
    assert paths["md"].read_text(encoding="utf-8").startswith("# Prompt Final Google Flow (Claude) — Kursi SEEKDAY")
    assert fe.load_saved_package(tmp_path) == pkg
    assert "=== SCENE 1 · Hook" in fe.format_package_plain_text(pkg)


def test_repo_skill_file_loads():
    text = fe.load_skill_text()
    assert text.startswith("# Flow Prompt Enhancer")
    assert "VO word budget" in text


def test_save_talent_profile_accepts_profile_from_reloaded_schema_module(tmp_path: Path):
    """Streamlit hot-reload leaves old-class instances in session_state; saving must still work."""
    import importlib.util
    import sys

    from src import talent_store
    from src.config import REPO_ROOT

    spec = importlib.util.spec_from_file_location("schemas_copy_for_test", REPO_ROOT / "src" / "schemas.py")
    copy_mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = copy_mod
    try:
        spec.loader.exec_module(copy_mod)
        foreign_profile = copy_mod.TalentSavedProfile(talent_name="Raka")
    finally:
        sys.modules.pop(spec.name, None)
    assert not isinstance(foreign_profile, talent_store.TalentSavedProfile)

    saved = talent_store.save_talent_profile(foreign_profile, tmp_path)
    assert saved.talent_name == "Raka"
    assert talent_store.load_talent_profile(tmp_path).talent_name == "Raka"


def test_credit_balance_error_explains_subscription_login():
    runner = FakeRunner([(1, json.dumps({"is_error": True, "result": "Credit balance is too low"}), "")])
    with pytest.raises(fe.FlowEnhancerError, match="/login"):
        fe.enhance_flow_prompts("raw", cli_path="/bin/claude", model="", runner=runner, skill_text="S")


def test_default_model_is_opus_and_references_are_sent(monkeypatch):
    monkeypatch.delenv("CLAUDE_MODEL", raising=False)
    assert fe.get_claude_model() == "claude-opus-5-5"
    runner = FakeRunner([(0, _envelope(_pkg()), "")])
    fe.enhance_flow_prompts("raw", cli_path="/bin/claude", runner=runner, skill_text="S")
    cmd = runner.calls[0]["cmd"]
    assert cmd[cmd.index("--model") + 1] == "claude-opus-5-5"
    assert "Reference: category-playbook.md" in runner.calls[0]["stdin"]
    monkeypatch.setenv("CLAUDE_MODEL", "sonnet")
    assert fe.get_claude_model() == "sonnet"


def test_model_not_available_error_is_friendly():
    runner = FakeRunner([(1, json.dumps({"is_error": True, "result": "Claude Opus is not available with the Claude Pro plan"}), "")])
    with pytest.raises(fe.FlowEnhancerError, match="CLAUDE_MODEL=sonnet"):
        fe.enhance_flow_prompts("raw", cli_path="/bin/claude", runner=runner, skill_text="S", reference_text="")


def test_own_voice_mode_sends_instruction_and_flags_spoken_lines():
    spoken = fe.EnhancedFlowPackage.model_validate(_pkg())
    assert any("suara sendiri" in i for i in fe.validate_package(spoken, "own_voice"))
    silent_prompt = GOOD_PROMPT.split("Audio:")[0] + "Audio: soft outdoor breeze ambience only. Clean unbranded background, plain surfaces, blank screens."
    silent = fe.EnhancedFlowPackage.model_validate(_pkg(prompt_en=silent_prompt))
    assert fe.validate_package(silent, "own_voice") == []
    runner = FakeRunner([(0, _envelope(_pkg(prompt_en=silent_prompt)), "")])
    res = fe.enhance_flow_prompts("raw", cli_path="/bin/claude", model="", runner=runner, skill_text="S", reference_text="", voice_mode="own_voice")
    assert res.issues == []
    assert "CREATOR RECORDS THEIR OWN VOICE" in runner.calls[0]["stdin"]
