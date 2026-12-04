"""Headless UI behavior tests using st.testing.v1.AppTest (Mobile-First + Cloud PIN Gate + Deep Review)."""

import io
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_has_only_product_uploader_and_supports_deep_7_scene_product_knowledge(
    tmp_path: Path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)
    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not at.exception

    # Strictly 2 uploaders initially (product image + persistent avatar photo; grid splitter appears after generation)
    assert len(at.file_uploader) == 2
    assert at.get_by_key("device_mode_select").value == "laptop"
    assert at.get_by_key("workflow_mode_select").value == "storyboard_first"
    # Simple 4-step form: technical options default to "auto" and are derived from the simple answers
    assert at.get_by_key("video_style_select").value == "cepat"
    assert at.get_by_key("talent_mode_select").value == "wajah"
    assert at.get_by_key("platform_mode_select").value == "both"
    assert at.get_by_key("scene_structure_select").value == "auto"
    assert at.get_by_key("audio_strategy_select").value == "auto"

    # Switching between Laptop & Mobile layout modes works cleanly without widget collisions
    at.get_by_key("device_mode_select").set_value("mobile").run()
    assert not at.exception
    at.get_by_key("device_mode_select").set_value("laptop").run()
    assert not at.exception

    at.selectbox(key="engine_mode").select("offline_demo").run()
    assert not at.exception

    # Default avatar tag is Google Flow's native @me mention
    assert at.text_input(key="input_avatar_flow_tag").value == "@me"

    tall_img = io.BytesIO()
    Image.new("RGB", (540, 1200), (235, 225, 215)).save(tall_img, format="PNG")
    avatar_img = io.BytesIO()
    Image.new("RGB", (300, 400), (200, 170, 140)).save(avatar_img, format="PNG")

    at.file_uploader(key="product_uploader").upload("shopee_screen.png", tall_img.getvalue()).run()
    at.file_uploader(key="avatar_photo_uploader").upload("avatar_saya.png", avatar_img.getvalue()).run()
    assert (tmp_path / "profile" / "avatar_photo.jpg").is_file()

    at.text_area(key="input_raw_specs").set_value("5% Niacinamide + Ceramide NP, pH 5.5 water-based").run()

    at.get_by_key("video_style_select").set_value("detail").run()
    at.button(key="btn_generate_blueprint").click().run()
    assert not at.exception

    record_3 = at.session_state["record"]
    assert record_3 is not None
    # "Jelasin Detail" auto-derives 6 separate scenes (Hook, Pain, Detail, Solusi, Before-After, CTA)
    assert at.get_by_key("scene_structure_select").value == "auto"
    rendered_codes = [c.value for c in at.code]
    assert len(record_3.blueprint.scenes) == 6
    for sc in record_3.blueprint.scenes:
        assert sc.flow_voice_prompt_en in rendered_codes
        assert 3 <= sc.duration_sec <= 15
        assert f"{sc.duration_sec}-second" in sc.flow_voice_prompt_en
        assert sc.vo_script_id in sc.flow_voice_prompt_en
        assert "says in natural casual indonesian" in sc.flow_voice_prompt_en.lower()
    page_text = " ".join(str(m.value) for m in at.markdown) + " " + " ".join(rendered_codes)
    for banned in ("Omni", "Veo", "Nano Banana", "omni_1_2", "veo_3_1"):
        assert banned not in page_text, f"model name '{banned}' leaked into the UI"
    assert record_3.workflow_mode.value == "storyboard_first"
    assert record_3.blueprint.flow_setup.storyboard_grid_layout == "3x2"
    assert "@ProductAuthority" in record_3.blueprint.flow_setup.storyboard_grid_prompt_en
    for sc in record_3.blueprint.scenes:
        assert "@ProductAuthority" in sc.keyframe_image_prompt_en
        assert " @me " in sc.keyframe_image_prompt_en
        assert len(sc.keyframe_image_prompt_en.split()) <= 40
        p = sc.flow_prompt_en
        low = p.lower()
        assert "[" not in p and "]" not in p
        assert '"' not in p
        assert "@ProductAuthority" in p
        assert " @me " in p
        assert "(@me)" not in p
        assert "indonesian" in low
        assert "Clean unbranded background, plain surfaces, blank screens." in p
        assert len(p.split()) <= 45
    assert len(record_3.blueprint.product_knowledge.technical_specs_and_materials) >= 3
    assert "📌" in record_3.blueprint.product_knowledge.pinned_comment_faq_id
    assert "Deskripsi/Spesifikasi Toko" in record_3.knowledge_sources
    assert Path(record_3.cropped_ingredient_path).is_file()
    assert Path(at.session_state["artifacts"]["capcut_srt"]).is_file()

    # Regenerate Hook
    first_hook_vo = record_3.blueprint.scenes[0].vo_script_id
    at.button(key="btn_regenerate_hook").click().run()
    assert not at.exception
    assert at.session_state["record"].blueprint.scenes[0].vo_script_id != first_hook_vo

    # Blended 3-scene structure + TikTok Shop CTA still covers all six elements
    at.get_by_key("scene_structure_select").set_value("3_scene").run()
    at.get_by_key("platform_mode_select").set_value("tiktok").run()
    at.button(key="btn_generate_blueprint").click().run()
    assert not at.exception

    record_b = at.session_state["record"]
    assert len(record_b.blueprint.scenes) == 3
    assert [e for s in record_b.blueprint.scenes for e in s.elements] == [
        "hook", "pain", "detail", "solusi", "before_after", "cta"
    ]
    assert record_b.blueprint.scenes[0].role == "Hook + Pain Point"
    assert all(s.duration_sec <= 15 for s in record_b.blueprint.scenes)
    assert "keranjang kuning" in record_b.blueprint.scenes[-1].vo_script_id.lower()


def test_simple_talent_choice_derives_audio_and_hides_face_inputs(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)
    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not at.exception
    at.selectbox(key="engine_mode").select("offline_demo").run()

    # "Cuma tangan & produk": no face upload, no avatar tag, narrator dialogue stays in Flow
    at.get_by_key("talent_mode_select").set_value("tangan").run()
    assert not at.exception
    assert len(at.file_uploader) == 1
    assert at.session_state["talent_profile"].talent_presence.value.startswith("Tanpa Wajah")
    assert at.session_state["talent_profile"].avatar_flow_tag == ""

    # "Pakai video HP saya": Hybrid Real auto-switches to the user's own recorded voice
    at.get_by_key("talent_mode_select").set_value("hp").run()
    at.text_input(key="quick_product_name").set_value("LumiGlass Serum 30ml").run()
    at.button(key="btn_generate_blueprint").click().run()
    assert not at.exception
    rec = at.session_state["record"]
    assert rec.audio_strategy.value == "real_voice"
    assert len(rec.blueprint.scenes) == 3  # "Jualan Cepat" default


def test_cloud_pin_gate_blocks_until_correct_pin(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("APP_PIN", "998877")

    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not at.exception
    # Main uploader must NOT render while locked behind PIN
    assert len(at.file_uploader) == 0

    # Wrong PIN shows error and keeps app locked
    at.text_input(key="input_app_pin").set_value("000000").run()
    at.button(key="btn_unlock_pin").click().run()
    assert len(at.error) == 1
    assert len(at.file_uploader) == 0

    # Correct PIN unlocks main app
    at.text_input(key="input_app_pin").set_value("998877").run()
    at.button(key="btn_unlock_pin").click().run()
    assert not at.exception
    assert len(at.file_uploader) == 2


def test_web_byok_key_inputs_and_one_click_demo_mode(tmp_path: Path, monkeypatch):
    """Public open-source visitors can enter session Gemini/OpenRouter keys or switch 1-click to demo mode."""
    from types import SimpleNamespace
    import streamlit as st

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr("src.config.load_dotenv", lambda override=False: False)
    monkeypatch.setattr(st, "secrets", SimpleNamespace(to_dict=lambda: {}))

    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not at.exception

    # Both Gemini & OpenRouter BYOK inputs render directly on main page without saving .env
    at.text_input(key="override_gemini").set_value("AIzaSyVisitorSessionKey123456").run()
    at.text_input(key="override_or").set_value("sk-or-v1-visitor-session-key").run()
    assert not at.exception
    assert not (tmp_path / ".env").exists()

    # Clearing session keys resets both inputs cleanly
    at.button(key="btn_clear_session_keys").click().run()
    assert not at.exception
    assert at.text_input(key="override_gemini").value == ""
    assert at.text_input(key="override_or").value == ""

    # 1-click switch to free demo mode works cleanly from the BYOK panel
    at.button(key="btn_quick_demo_mode").click().run()
    assert not at.exception
    assert at.selectbox(key="engine_mode").value == "offline_demo"

