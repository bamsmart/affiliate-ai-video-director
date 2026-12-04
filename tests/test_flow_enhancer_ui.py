"""UI tests: PUBLIC vs PRIVATE banners and the Claude finaliser section."""

import io
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

from src import flow_enhancer as fe

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _generate_demo(at: AppTest) -> AppTest:
    at.selectbox(key="engine_mode").select("offline_demo").run()
    img = io.BytesIO()
    Image.new("RGB", (540, 1200), (235, 225, 215)).save(img, format="PNG")
    at.file_uploader(key="product_uploader").upload("produk.png", img.getvalue()).run()
    at.button(key="btn_generate_blueprint").click().run()
    assert not at.exception
    return at


def _texts(at: AppTest, kind: str) -> str:
    return " ".join(str(el.value) for el in getattr(at, kind))


def test_locked_public_mode_hides_toggle_and_claude_button(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)
    monkeypatch.setenv("APP_MODE", "public")
    at = _generate_demo(AppTest.from_file(APP_PATH, default_timeout=20).run())
    assert "versi PUBLIC" in _texts(at, "info")
    assert not any(t.key == "app_mode_private_toggle" for t in at.toggle)
    assert not any(b.key == "btn_claude_finalize" for b in at.button)


def test_default_is_private_and_toggle_switches_to_public(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)
    monkeypatch.delenv("APP_MODE", raising=False)
    fake_cli = tmp_path / "claude"
    fake_cli.write_text("#!/bin/sh\n", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CLI_PATH", str(fake_cli))
    at = _generate_demo(AppTest.from_file(APP_PATH, default_timeout=20).run())
    assert at.toggle(key="app_mode_private_toggle").value is True
    assert "versi PRIVATE" in _texts(at, "success")
    assert any(b.key == "btn_claude_finalize" for b in at.button)

    at.toggle(key="app_mode_private_toggle").set_value(False).run()
    assert not at.exception
    assert "versi PUBLIC" in _texts(at, "info")
    assert not any(b.key == "btn_claude_finalize" for b in at.button)


def test_private_mode_without_cli_explains_setup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)
    monkeypatch.delenv("APP_MODE", raising=False)
    monkeypatch.setenv("CLAUDE_CLI_PATH", str(tmp_path / "tidak-ada" / "claude"))
    at = _generate_demo(AppTest.from_file(APP_PATH, default_timeout=20).run())
    assert "versi PRIVATE" in _texts(at, "success")
    assert "tidak ditemukan" in _texts(at, "warning")
    assert not any(b.key == "btn_claude_finalize" for b in at.button)


def test_private_mode_with_cli_shows_finalize_button(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)
    monkeypatch.delenv("APP_MODE", raising=False)
    fake_cli = tmp_path / "claude"
    fake_cli.write_text("#!/bin/sh\n", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CLI_PATH", str(fake_cli))
    at = _generate_demo(AppTest.from_file(APP_PATH, default_timeout=20).run())
    assert any(b.key == "btn_claude_finalize" for b in at.button)
    assert fe.get_app_mode() == "private"


def test_private_mode_click_finalize_with_fake_cli(tmp_path, monkeypatch):
    import json as _json

    from test_flow_enhancer import _envelope, _pkg

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)
    monkeypatch.delenv("APP_MODE", raising=False)
    payload = tmp_path / "out.json"
    payload.write_text(_envelope(_pkg()), encoding="utf-8")
    fake_cli = tmp_path / "claude"
    fake_cli.write_text(f"#!/bin/sh\ncat >/dev/null\ncat {payload}\n", encoding="utf-8")
    fake_cli.chmod(0o755)
    monkeypatch.setenv("CLAUDE_CLI_PATH", str(fake_cli))
    at = _generate_demo(AppTest.from_file(APP_PATH, default_timeout=30).run())
    at.button(key="btn_claude_finalize").click().run()
    assert not at.exception
    assert "lolos validasi otomatis" in _texts(at, "success")
    proj = Path(at.session_state["project_dir"])
    saved = _json.loads((proj / "flow_prompts_claude.json").read_text(encoding="utf-8"))
    assert saved["scenes"][0]["vo_word_count"] == 7
