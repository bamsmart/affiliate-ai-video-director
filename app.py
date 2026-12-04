"""Affiliate AI Video Director — per-scene Google Flow prompts & CapCut Studio powered by affiliate-video-director-pro."""

from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime
import hmac
from pathlib import Path

import streamlit as st

from src.blueprint_engine import (
    audit_commercial_story_pillars,
    compose_scene_prompts,
    count_words,
    enforce_commercial_mechanisms,
    format_all_scene_prompts_text,
)
from src.compliance import audit_blueprint, sanitize_blueprint
from src.config import (
    get_app_pin,
    get_gemini_api_key,
    get_openrouter_api_key,
    load_config,
    redact_secrets,
)
from src.exporter import save_blueprint_artifacts
from src.flow_enhancer import (
    PRIVATE_NOTICE_ID,
    PUBLIC_LOCKED_NOTICE_ID,
    PUBLIC_NOTICE_ID,
    FlowEnhancerError,
    enhance_flow_prompts,
    format_package_plain_text,
    get_app_mode,
    get_claude_cli_status,
    get_claude_model,
    is_app_mode_locked_public,
    load_saved_package,
    render_package_markdown,
    resolve_app_mode,
    save_package,
)
from src.history_store import list_saved_blueprints
from src.image_prep import (
    build_frames_zip,
    build_references_zip,
    parse_grid_layout,
    save_product_reference_images,
    split_storyboard_grid,
)
from src.llm_client import assess_model_quality_tier
from src.performance_store import (
    VideoPerformanceRecord,
    append_performance_record,
    import_performance_csv,
    summarize_scoreboard_and_commission_health,
)
from src.posting_planner import (
    PostingEntry,
    append_posting_entry,
    evaluate_account_posting_health,
)
from src.qc_engine import evaluate_qc_scorecard
from src.schemas import (
    AudioStrategy,
    BuyerSegment,
    LocationLockMode,
    PersonaStyle,
    PlatformMode,
    PromoData,
    SavedBlueprintRecord,
    TalentPresence,
    TalentSavedProfile,
    UGCFormat,
    VideoGoal,
    WorkflowMode,
)
from src.service import generate_blueprint_service, regenerate_hook_service
from src.talent_store import (
    delete_avatar_photo,
    get_saved_avatar_photo_path,
    load_talent_profile,
    save_avatar_photo,
    save_talent_profile,
)
from src.taxonomy_and_formats import (
    DEFAULT_SCENE_STRUCTURE,
    FORMAT_CATALOG,
    SCENE_STRUCTURES,
    WORDS_PER_SEC_TARGET,
    classify_product_taxonomy,
    recommend_formats_for_goal,
)
from src.voiceover import (
    resolve_default_tts_settings,
    synthesize_vo_mp3_with_meta,
)

MAX_UPLOAD_IMAGES = 7
MAX_IMAGE_BYTES = 10 * 1024 * 1024

st.set_page_config(
    page_title="Affiliate AI Studio",
    page_icon=":material/movie_edit:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

cfg = load_config()
profile_dir = Path(cfg.get("paths", {}).get("profile_dir", "profile"))
projects_base_dir = Path(cfg.get("paths", {}).get("projects_dir", "projects"))

# ── Optional Cloud PIN Protection Gate ────────────────────────────────────────
required_pin = get_app_pin()
if "pin_unlocked" not in st.session_state:
    st.session_state["pin_unlocked"] = False

if required_pin and not st.session_state["pin_unlocked"]:
    st.title("Affiliate AI video director")
    with st.container(border=True):
        st.subheader("Masukkan PIN akses")
        st.caption("Proteksi aktif agar kuota API Anda aman saat aplikasi dibuka dari cloud.")
        entered_pin = st.text_input(
            "PIN aplikasi",
            type="password",
            placeholder="Masukkan PIN...",
            key="input_app_pin",
        )
        if st.button(
            "Buka aplikasi",
            type="primary",
            icon=":material/lock_open:",
            width="stretch",
            key="btn_unlock_pin",
        ):
            if hmac.compare_digest(entered_pin.strip(), required_pin):
                st.session_state["pin_unlocked"] = True
                st.rerun()
            else:
                st.error("PIN tidak sesuai.", title="Akses ditolak", icon=":material/lock:")
    st.stop()

# ── Initialize Session State ──────────────────────────────────────────────────
if "talent_profile" not in st.session_state:
    st.session_state["talent_profile"] = load_talent_profile(profile_dir)
if "record" not in st.session_state:
    st.session_state["record"] = None
if "compliance_report" not in st.session_state:
    st.session_state["compliance_report"] = None
if "project_dir" not in st.session_state:
    st.session_state["project_dir"] = None
if "artifacts" not in st.session_state:
    st.session_state["artifacts"] = {}
if "knowledge_warnings" not in st.session_state:
    st.session_state["knowledge_warnings"] = []
if "variation_counter" not in st.session_state:
    st.session_state["variation_counter"] = 0
if "previous_hooks" not in st.session_state:
    st.session_state["previous_hooks"] = []
if "cached_product_images" not in st.session_state:
    st.session_state["cached_product_images"] = []
if "generated_vo_mp3" not in st.session_state:
    st.session_state["generated_vo_mp3"] = None
if "generated_vo_srt" not in st.session_state:
    st.session_state["generated_vo_srt"] = None
if "generated_vo_duration" not in st.session_state:
    st.session_state["generated_vo_duration"] = None


def _activate_demo_mode() -> None:
    st.session_state["engine_mode"] = "offline_demo"


def _activate_live_mode() -> None:
    st.session_state["engine_mode"] = "gemini_then_openrouter"


def _clear_session_keys() -> None:
    st.session_state["override_gemini"] = ""
    st.session_state["override_or"] = ""


current_profile: TalentSavedProfile = st.session_state["talent_profile"]

# ── Sidebar: Reset, Saved History, & Technical Settings ──────────────────────
with st.sidebar:
    if st.button(
        "Mulai produk baru",
        icon=":material/restart_alt:",
        width="stretch",
        key="btn_reset_project",
    ):
        st.session_state["record"] = None
        st.session_state["compliance_report"] = None
        st.session_state["project_dir"] = None
        st.session_state["artifacts"] = {}
        st.session_state["knowledge_warnings"] = []
        st.session_state["variation_counter"] = 0
        st.session_state["previous_hooks"] = []
        st.session_state["cached_product_images"] = []
        st.session_state["generated_vo_mp3"] = None
        st.session_state["generated_vo_srt"] = None
        st.session_state["generated_vo_duration"] = None
        st.rerun()

    saved_history = list_saved_blueprints(projects_base_dir)
    if saved_history:
        st.divider()
        st.subheader("Riwayat produk")
        history_options = list(range(len(saved_history)))
        selected_hist_idx = st.selectbox(
            "Pilih produk tersimpan",
            options=history_options,
            format_func=lambda idx: (
                f"{saved_history[idx][1].blueprint.product_analysis.product_name[:32]} "
                f"({saved_history[idx][1].created_at[5:16].replace('T', ' ')})"
            ),
            key="history_select_idx",
        )
        if st.button(
            "Buka riwayat terpilih",
            icon=":material/history:",
            width="stretch",
            key="btn_load_history",
        ):
            hist_dir, hist_rec = saved_history[selected_hist_idx]
            hist_comp = audit_blueprint(hist_rec.blueprint, promo_data=hist_rec.promo_data)
            hist_arts = save_blueprint_artifacts(hist_rec, hist_comp, hist_dir)
            st.session_state["record"] = hist_rec
            st.session_state["compliance_report"] = hist_comp
            st.session_state["project_dir"] = str(hist_dir)
            st.session_state["artifacts"] = {k: str(v) for k, v in hist_arts.items()}
            st.session_state["previous_hooks"] = list(hist_rec.previous_hooks)
            st.session_state["knowledge_warnings"] = []
            hist_cached_imgs: list[bytes] = []
            if hist_rec.reference_image_paths:
                for rp in hist_rec.reference_image_paths:
                    p = Path(rp)
                    if p.is_file():
                        hist_cached_imgs.append(p.read_bytes())
            elif hist_rec.cropped_ingredient_path:
                hist_img_p = Path(hist_rec.cropped_ingredient_path)
                if hist_img_p.is_file():
                    hist_cached_imgs = [hist_img_p.read_bytes()]
            st.session_state["cached_product_images"] = hist_cached_imgs
            st.session_state["generated_vo_mp3"] = None
            st.session_state["generated_vo_srt"] = None
            st.session_state["generated_vo_duration"] = None
            st.rerun()

    st.divider()
    with st.expander("Pengaturan aplikasi & koneksi AI (opsional)", icon=":material/settings:"):
        device_labels = {
            "laptop": "Laptop (2-Kolom)",
            "mobile": "Mobile / HP (1-Kolom)",
        }
        device_mode = st.segmented_control(
            "Tata letak layar",
            options=list(device_labels.keys()),
            format_func=lambda k: device_labels[k],
            default="laptop",
            required=True,
            wrap=True,
            key="device_mode_select",
        )

        mode_labels = {
            "gemini_then_openrouter": "Gemini API -> cadangan OpenRouter",
            "budget_pro": "OpenRouter berbayar (kualitas tinggi)",
            "free_router": "OpenRouter Gratis (Fallback Kecil)",
            "offline_demo": "Mode demo offline (tanpa API key)",
        }
        engine_mode = st.selectbox(
            "Mode koneksi AI",
            options=list(mode_labels.keys()),
            format_func=lambda k: mode_labels[k],
            index=0,
            key="engine_mode",
        )

        require_high_quality = st.toggle(
            "Kunci Mode Kualitas Tinggi (tolak fallback ke model gratis kecil)",
            value=False,
            key="toggle_require_high_quality",
        )

        auto_web_enrich = st.toggle(
            "Riset nama produk dari web (dikarantina di luar VO)",
            value=True,
            key="toggle_auto_web_enrich",
        )
        auto_tts_label = "Otomatis sesuai Avatar"
        tts_voices = [
            auto_tts_label,
            *cfg.get("tts", {}).get("voices", ["id-ID-GadisNeural", "id-ID-ArdiNeural"]),
        ]
        selected_tts_voice = st.selectbox(
            "Suara TTS bantuan CapCut",
            options=tts_voices,
            index=0,
            key="selected_tts_voice",
        )

    is_laptop_mode = (device_mode or "laptop") == "laptop"
    sidebar_gem = get_gemini_api_key(str(st.session_state.get("override_gemini", "")))
    sidebar_or = get_openrouter_api_key(str(st.session_state.get("override_or", "")))

    if engine_mode == "offline_demo":
        st.info(
            "Berjalan tanpa kuota API menggunakan contoh blueprint komersial.",
            title="Mode demo aktif",
            icon=":material/science:",
        )
    elif (engine_mode == "gemini_then_openrouter" and not sidebar_gem and not sidebar_or) or (
        engine_mode in ("free_router", "budget_pro") and not sidebar_or
    ):
        st.info(
            "Isi Gemini / OpenRouter API key Anda di panel **Koneksi API Key** pada halaman utama.",
            title="Siap untuk API key Anda (BYOK)",
            icon=":material/key:",
        )

# ── Main Header ──────────────────────────────────────────────────────────────
st.title("Affiliate AI Studio")
st.caption(
    "Studio Direktur Video Affiliate — prompt Google Flow per scene (maks 15 detik/scene: Hook, Pain Point, Detail Produk, Solusi, Before-After, CTA), Aman Kebijakan Indonesia, Claim Ledger Jujur, & Skor QC Otomatis."
)

# ── App edition: PUBLIC (as-is) vs PRIVATE (Claude finalisation) ─────────────
if is_app_mode_locked_public():
    app_mode = resolve_app_mode(None)
    st.caption(PUBLIC_LOCKED_NOTICE_ID)
else:
    private_on = st.toggle(
        "Versi PRIVATE (Finalisasi dengan Claude)",
        value=(get_app_mode() == "private"),
        key="app_mode_private_toggle",
        help="Aktif: setelah prompt Gemini jadi, ada tombol Finalisasi dengan Claude (memakai kuota langganan Claude Anda). "
        "Nonaktif: versi PUBLIC, prompt Gemini ditampilkan apa adanya.",
    )
    app_mode = resolve_app_mode(private_on)
if app_mode == "private":
    st.success(PRIVATE_NOTICE_ID, title="Versi PRIVATE — Finalisasi Claude aktif", icon=":material/lock_person:")
else:
    st.info(PUBLIC_NOTICE_ID, title="Versi PUBLIC", icon=":material/public:")

# ── Open-Source BYOK Key Panel ───────────────────────────────────────────────
pre_gem = get_gemini_api_key(str(st.session_state.get("override_gemini", "")))
pre_or = get_openrouter_api_key(str(st.session_state.get("override_or", "")))
needs_key_setup = (
    (engine_mode == "gemini_then_openrouter" and not pre_gem and not pre_or)
    or (engine_mode in ("free_router", "budget_pro") and not pre_or)
)
active_providers: list[str] = []
if pre_gem and engine_mode == "gemini_then_openrouter":
    active_providers.append("Gemini API")
if pre_or:
    active_providers.append("OpenRouter")

if engine_mode == "offline_demo":
    byok_title = "Mode demo gratis aktif — klik untuk pasang Gemini / OpenRouter API key Anda"
elif needs_key_setup:
    byok_title = "Hubungkan Gemini / OpenRouter API key gratis Anda (BYOK — privat di sesi browser)"
else:
    byok_title = f"Koneksi AI siap ({' + '.join(active_providers)}) — klik untuk ganti atau hapus API key"

with st.expander(byok_title, expanded=needs_key_setup, icon=":material/key:"):
    st.caption(
        "Key hanya tersimpan di memori sesi browser Anda. Ambil gratis di "
        "[Google AI Studio (Gemini)](https://aistudio.google.com/apikey) atau "
        "[OpenRouter Keys](https://openrouter.ai/keys)."
    )
    if is_laptop_mode:
        key_col_gem, key_col_or = st.columns(2, gap="medium")
    else:
        key_col_gem = nullcontext()
        key_col_or = nullcontext()

    with key_col_gem:
        override_gemini = st.text_input(
            "Gemini API key (utama — gratis)",
            type="password",
            placeholder="AIza...",
            key="override_gemini",
        )
    with key_col_or:
        override_or = st.text_input(
            "OpenRouter API key (cadangan — gratis)",
            type="password",
            placeholder="sk-or-v1-...",
            key="override_or",
        )

    with st.container(horizontal=True):
        if engine_mode != "offline_demo":
            st.button(
                "Coba mode demo gratis (tanpa API key)",
                icon=":material/science:",
                width="stretch",
                on_click=_activate_demo_mode,
                key="btn_quick_demo_mode",
            )
        else:
            st.button(
                "Aktifkan mode AI dengan API key saya",
                icon=":material/bolt:",
                width="stretch",
                on_click=_activate_live_mode,
                key="btn_quick_live_mode",
            )
        if override_gemini.strip() or override_or.strip():
            st.button(
                "Hapus key sesi",
                icon=":material/delete_outline:",
                width="stretch",
                on_click=_clear_session_keys,
                key="btn_clear_session_keys",
            )

active_gemini_key = get_gemini_api_key(override_gemini)
active_or_key = get_openrouter_api_key(override_or)

# ── Simple 4-Step Input Card ─────────────────────────────────────────────────
# Non-technical users only answer 4 questions. Every technical setting (scene structure,
# UGC format, speaking style, audio strategy, workflow mode) is derived automatically
# from those answers and can only be overridden manually under "Pengaturan lanjutan".
AUTO_OPT = "auto"

VIDEO_STYLES: dict[str, dict] = {
    "cepat": {
        "label": "Jualan Cepat",
        "desc": "Singkat & langsung ajak beli (3 scene)",
        "goal": VideoGoal.FAST_SALES,
        "structure": "3_scene",
        "persona": PersonaStyle.ENTHUSIASTIC,
    },
    "detail": {
        "label": "Jelasin Detail",
        "desc": "Bedah fitur & bahan lengkap (6 scene)",
        "goal": VideoGoal.EXPLAIN_DETAILS,
        "structure": "6_scene",
        "persona": PersonaStyle.ELEGANT,
    },
    "santai": {
        "label": "Review Santai",
        "desc": "Gaya ngobrol natural ala UGC (4 scene)",
        "goal": VideoGoal.AWARENESS_UGC,
        "structure": "4_scene",
        "persona": PersonaStyle.CASUAL,
    },
}

TALENT_MODES: dict[str, str] = {
    "wajah": "Wajah saya",
    "tangan": "Cuma tangan & produk",
    "hp": "Pakai video HP saya",
}
FACE_PRESENCES: dict[str, str] = {
    TalentPresence.AVATAR_MALE_ID.value: "Pria",
    TalentPresence.AVATAR_FEMALE_ID.value: "Wanita",
    TalentPresence.AVATAR_HIJAB_ID.value: "Wanita berhijab",
}


def _talent_mode_from_presence(presence: TalentPresence) -> str:
    if presence == TalentPresence.FACELESS_BROLL:
        return "tangan"
    if presence == TalentPresence.HYBRID_REAL:
        return "hp"
    return "wajah"


with st.container(border=True):
    # ── Step 1: Product ──────────────────────────────────────────────────────
    st.markdown("#### 1. Produk apa yang mau dijual?")
    product_files = st.file_uploader(
        "Foto produk (boleh lebih dari 1 sudut, tanpa watermark toko)",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        key="product_uploader",
    )
    valid_uploads: list[tuple[str, bytes]] = []
    if product_files:
        if len(product_files) > MAX_UPLOAD_IMAGES:
            st.warning(
                f"Maksimal {MAX_UPLOAD_IMAGES} foto produk yang diproses sekaligus.",
                title="Batas jumlah foto",
                icon=":material/photo_library:",
            )
        for pf in product_files[:MAX_UPLOAD_IMAGES]:
            data = pf.getvalue()
            if len(data) > MAX_IMAGE_BYTES:
                st.warning(
                    f"File `{pf.name}` melebihi 10 MB dan dilewati.",
                    title="Ukuran file terlalu besar",
                    icon=":material/warning:",
                )
                continue
            valid_uploads.append((pf.name, data))

        if valid_uploads:
            prev_cols = st.columns(min(4, len(valid_uploads)))
            for idx, (_, img_data) in enumerate(valid_uploads[:4]):
                try:
                    prev_cols[idx].image(
                        img_data,
                        width=88,
                        alt=f"Gambar produk unggahan {idx + 1}",
                    )
                except Exception:
                    prev_cols[idx].caption("Pratinjau tidak tersedia")

    quick_product_name = st.text_input(
        "Nama produk & merek",
        placeholder="Contoh: LumiGlass Serum 30ml",
        key="quick_product_name",
    )

    detected_tax = None
    if quick_product_name.strip():
        detected_tax = classify_product_taxonomy(
            quick_product_name.strip(), "", str(st.session_state.get("quick_key_features", "")).strip()
        )

    # ── Step 2: Video type ───────────────────────────────────────────────────
    st.markdown("#### 2. Mau video seperti apa?")
    video_style_key = st.segmented_control(
        "Jenis video",
        options=list(VIDEO_STYLES.keys()),
        format_func=lambda k: VIDEO_STYLES[k]["label"],
        default="cepat",
        required=True,
        key="video_style_select",
        label_visibility="collapsed",
    ) or "cepat"
    active_style = VIDEO_STYLES[video_style_key]
    st.caption(active_style["desc"])

    # ── Step 3: Who appears on screen ────────────────────────────────────────
    st.markdown("#### 3. Siapa yang tampil di video?")
    talent_mode_key = st.segmented_control(
        "Siapa yang tampil",
        options=list(TALENT_MODES.keys()),
        format_func=lambda k: TALENT_MODES[k],
        default=_talent_mode_from_presence(current_profile.talent_presence),
        required=True,
        key="talent_mode_select",
        label_visibility="collapsed",
    ) or "wajah"

    avatar_consent_checked = current_profile.avatar_consent_verified
    if talent_mode_key == "wajah":
        default_face = (
            current_profile.talent_presence.value
            if current_profile.talent_presence.value in FACE_PRESENCES
            else TalentPresence.AVATAR_MALE_ID.value
        )
        face_presence_val = st.segmented_control(
            "Penampilan",
            options=list(FACE_PRESENCES.keys()),
            format_func=lambda k: FACE_PRESENCES[k],
            default=default_face,
            required=True,
            key="face_presence_select",
        ) or default_face

        st.session_state.setdefault("saved_avatar_upload_sig", None)
        avatar_upload = st.file_uploader(
            "Foto wajah Anda (dewasa, 18+ tahun)",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=False,
            key="avatar_photo_uploader",
        )
        if avatar_upload is not None:
            av_bytes = avatar_upload.getvalue()
            if len(av_bytes) > MAX_IMAGE_BYTES:
                st.warning(
                    "Foto wajah melebihi 10 MB dan dilewati.",
                    title="Ukuran foto terlalu besar",
                    icon=":material/warning:",
                )
            else:
                av_sig = f"{avatar_upload.name}:{len(av_bytes)}"
                if av_sig != st.session_state.get("saved_avatar_upload_sig"):
                    save_avatar_photo(av_bytes, profile_dir)
                    st.session_state["saved_avatar_upload_sig"] = av_sig

        saved_avatar_path = get_saved_avatar_photo_path(profile_dir)
        if saved_avatar_path is not None:
            st.image(
                saved_avatar_path.read_bytes(),
                width=88,
                caption="Foto wajah tersimpan",
                alt="Foto avatar tersimpan",
            )
            if st.button(
                "Hapus foto wajah",
                icon=":material/delete:",
                key="btn_delete_avatar_photo",
            ):
                delete_avatar_photo(profile_dir)
                st.rerun()

        avatar_consent_checked = st.checkbox(
            "Ini wajah saya sendiri, atau saya punya izin tertulis dari pemiliknya",
            value=current_profile.avatar_consent_verified,
            key="checkbox_avatar_consent",
        )
        quick_presence_val = face_presence_val
    elif talent_mode_key == "tangan":
        quick_presence_val = TalentPresence.FACELESS_BROLL.value
        st.caption("Video fokus ke produk, hanya tangan yang terlihat. Suara narator dibuat AI.")
    else:
        quick_presence_val = TalentPresence.HYBRID_REAL.value
        st.caption("Anda merekam 2–3 klip pakai HP (tangan + suara asli), sisanya dibuat AI. Paling aman.")

    if detected_tax is not None and detected_tax.recommend_hybrid_real and talent_mode_key != "hp":
        st.info(
            f"Produk kategori **{detected_tax.label_id}** lebih aman pakai pilihan **Pakai video HP saya**.",
            title="Saran",
            icon=":material/videocam:",
        )

    # ── Step 4: Platform ─────────────────────────────────────────────────────
    st.markdown("#### 4. Mau dijual di mana?")
    platform_labels = {
        PlatformMode.SHOPEE.value: "Shopee",
        PlatformMode.TIKTOK.value: "TikTok",
        PlatformMode.BOTH.value: "Keduanya",
    }
    selected_platform_str = st.segmented_control(
        "Platform",
        options=list(platform_labels.keys()),
        format_func=lambda k: platform_labels[k],
        default=PlatformMode.BOTH.value,
        required=True,
        key="platform_mode_select",
        label_visibility="collapsed",
    )

    # ── Opsional: info produk & promo ────────────────────────────────────────
    with st.expander("Info tambahan produk & promo (opsional, bikin hasil lebih akurat)", icon=":material/add_notes:"):
        quick_key_features = st.text_input(
            "Fitur / spesifikasi asli dari kemasan (pisahkan koma)",
            placeholder="Contoh: bahan katun combed 24s, lebar dada 58 cm",
            key="quick_key_features",
        )
        raw_specs_text = st.text_area(
            "Tempel deskripsi resmi dari halaman toko",
            placeholder="Bahan, ukuran, komposisi resmi dari toko...",
            height=85,
            key="input_raw_specs",
        )
        product_url = st.text_input(
            "Link halaman produk",
            placeholder="https://...",
            key="input_product_url",
        )
        extra_note = st.text_input(
            "Catatan lain",
            placeholder="Contoh: varian warna krem, garansi resmi toko",
            key="extra_note",
        )
        st.caption("Isi hanya kalau datanya benar-benar ada di toko. Kosongkan kalau tidak ada.")
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            promo_price_val = st.text_input("Harga promo", placeholder="Mis. Rp 89.000", key="promo_price_in")
            voucher_val = st.text_input("Voucher", placeholder="Mis. diskon 10rb", key="promo_voucher_in")
            promo_end_val = st.text_input("Promo berakhir", placeholder="Mis. Minggu ini", key="promo_end_in")
        with p_col2:
            rating_val = st.text_input("Rating toko", placeholder="Mis. 4.9/5", key="promo_rating_in")
            sold_val = st.text_input("Jumlah terjual", placeholder="Mis. 2.100 terjual", key="promo_sold_in")
            return_val = st.text_input("Retur / garansi", placeholder="Mis. retur 7 hari", key="promo_return_in")

    generate_clicked = st.button(
        "Buat Prompt Video",
        type="primary",
        icon=":material/auto_awesome:",
        width="stretch",
        key="btn_generate_blueprint",
    )

    # ── Advanced settings (every default = Automatic) ────────────────────────
    is_hybrid = quick_presence_val == TalentPresence.HYBRID_REAL.value
    auto_audio = AudioStrategy.REAL_VOICE if is_hybrid else AudioStrategy.FLOW_DIALOGUE
    rec_formats = recommend_formats_for_goal(active_style["goal"])

    with st.expander("Pengaturan lanjutan (untuk yang sudah paham — boleh dilewati)", icon=":material/tune:"):
        st.caption("Semua sudah diatur otomatis dari jawaban di atas. Ubah hanya kalau perlu.")

        scene_structure_key = st.selectbox(
            "Jumlah scene",
            options=[AUTO_OPT, *SCENE_STRUCTURES.keys()],
            format_func=lambda k: (
                f"Otomatis ({SCENE_STRUCTURES[active_style['structure']].label_id})"
                if k == AUTO_OPT
                else SCENE_STRUCTURES[k].label_id
            ),
            index=0,
            key="scene_structure_select",
        )

        goal_labels = {
            VideoGoal.FAST_SALES.value: "Jualan Cepat",
            VideoGoal.EXPLAIN_DETAILS.value: "Bedah Detail Spesifikasi",
            VideoGoal.WHY_BUY.value: "Kenapa Harus Pakai / Reason-to-Believe",
            VideoGoal.AWARENESS_UGC.value: "Awareness / UGC Natural",
        }
        selected_goal_str = st.selectbox(
            "Tujuan video",
            options=[AUTO_OPT, *goal_labels.keys()],
            format_func=lambda k: (
                f"Otomatis ({goal_labels[active_style['goal'].value]})" if k == AUTO_OPT else goal_labels[k]
            ),
            index=0,
            key="video_goal_select",
        )
        active_goal_enum = (
            active_style["goal"] if selected_goal_str in (None, AUTO_OPT) else VideoGoal(selected_goal_str)
        )
        rec_formats = recommend_formats_for_goal(active_goal_enum)

        format_options = ["auto_recommended", *[f.value for f in UGCFormat]]
        selected_format_str = st.selectbox(
            "Format UGC",
            options=format_options,
            format_func=lambda k: (
                f"Otomatis ({rec_formats[0].label_id})"
                if k == "auto_recommended"
                else FORMAT_CATALOG[UGCFormat(k)].label_id
            ),
            index=0,
            key="ugc_format_select",
        )

        persona_options = [AUTO_OPT, *[p.value for p in PersonaStyle]]
        selected_persona_val = st.selectbox(
            "Gaya bicara",
            options=persona_options,
            format_func=lambda k: f"Otomatis ({active_style['persona'].value})" if k == AUTO_OPT else k,
            index=0,
            key="persona_select",
        )

        audio_labels = {
            AudioStrategy.FLOW_DIALOGUE.value: "Dialog langsung di tiap scene Google Flow (`says:`)",
            AudioStrategy.FLOW_CHARACTER_VOICE.value: "Flow Character + suara konsisten antar-scene",
            AudioStrategy.FLOW_VOICE_REF.value: "@Voice reference (suara sama di tiap scene)",
            AudioStrategy.REAL_VOICE.value: "Rekam suara asli di HP",
            AudioStrategy.TTS_CAPCUT.value: "TTS MP3 + SRT di CapCut (wajib label AI)",
        }
        selected_audio_str = st.selectbox(
            "Sumber suara",
            options=[AUTO_OPT, *audio_labels.keys()],
            format_func=lambda k: f"Otomatis ({audio_labels[auto_audio.value]})" if k == AUTO_OPT else audio_labels[k],
            index=0,
            key="audio_strategy_select",
        )

        workflow_labels = {
            WorkflowMode.STORYBOARD_FIRST.value: "Storyboard dulu (Frames to Video — paling akurat)",
            WorkflowMode.DIRECT_INGREDIENTS.value: "Langsung Ingredients-to-Video (lebih cepat)",
        }
        selected_workflow_str = st.selectbox(
            "Alur kerja Google Flow",
            options=list(workflow_labels.keys()),
            format_func=lambda k: workflow_labels[k],
            index=0,
            key="workflow_mode_select",
        )

        segment_labels = {
            BuyerSegment.UMUM.value: "Umum",
            BuyerSegment.MAHASISWA.value: "Mahasiswa / Kos",
            BuyerSegment.IBU_RUMAH_TANGGA.value: "Ibu Rumah Tangga",
            BuyerSegment.PEKERJA_KANTORAN.value: "Pekerja Kantoran",
            BuyerSegment.OUTDOOR_HOBI.value: "Outdoor / Hobi",
        }
        selected_segment_str = st.selectbox(
            "Target pembeli",
            options=list(segment_labels.keys()),
            format_func=lambda k: segment_labels[k],
            index=0,
            key="buyer_segment_select",
        )

        avatar_tag_val = current_profile.avatar_flow_tag or "@me"
        t_notes = current_profile.visual_notes
        if talent_mode_key == "wajah":
            avatar_tag_val = st.text_input(
                "Tag Avatar Google Flow",
                value=current_profile.avatar_flow_tag or "@me",
                placeholder="@me (contoh: @me, berkacamata)",
                key="input_avatar_flow_tag",
            )
            t_notes = st.text_input(
                "Outfit tetap (kosongkan agar berganti otomatis)",
                value=current_profile.visual_notes,
                key="input_talent_notes",
            )

        loc_options = [m.value for m in LocationLockMode]
        selected_loc_mode = st.selectbox(
            "Lokasi latar",
            options=loc_options,
            index=loc_options.index(current_profile.location_mode.value),
            key="location_mode_select",
        )
        custom_loc_val = current_profile.custom_location
        if selected_loc_mode == LocationLockMode.LOCKED_CUSTOM.value:
            custom_loc_val = st.text_input(
                "Deskripsi lokasi tetap",
                value=current_profile.custom_location,
                placeholder="Contoh: Teras rumah Indonesia sore hari yang hangat",
                key="input_custom_location",
            )

active_platform_mode = PlatformMode(selected_platform_str or PlatformMode.BOTH.value)
active_workflow_mode = WorkflowMode(selected_workflow_str or WorkflowMode.STORYBOARD_FIRST.value)
active_scene_structure = (
    active_style["structure"] if scene_structure_key in (None, AUTO_OPT) else scene_structure_key
)
active_audio_strategy = auto_audio if selected_audio_str in (None, AUTO_OPT) else AudioStrategy(selected_audio_str)
# The audio strategy already decides whether prompts carry dialogue; no separate toggle needed.
include_native_voice = True
active_persona = (
    active_style["persona"] if selected_persona_val in (None, AUTO_OPT) else PersonaStyle(selected_persona_val)
)
active_ugc_format = (
    None if (not selected_format_str or selected_format_str == "auto_recommended") else UGCFormat(selected_format_str)
)
active_promo_data = PromoData(
    promo_price=promo_price_val.strip(),
    voucher_info=voucher_val.strip(),
    promo_end_date=promo_end_val.strip(),
    rating=rating_val.strip(),
    sold_count=sold_val.strip(),
    return_policy=return_val.strip(),
)

live_profile = current_profile.model_copy(
    update={
        "talent_presence": TalentPresence(quick_presence_val),
        "talent_name": quick_presence_val,
        "avatar_flow_tag": ((avatar_tag_val.strip() or "@me") if talent_mode_key == "wajah" else ""),
        "avatar_consent_verified": bool(avatar_consent_checked),
        "buyer_segment": BuyerSegment(selected_segment_str or BuyerSegment.UMUM.value),
        "persona": active_persona,
        "visual_notes": t_notes.strip(),
        "location_mode": LocationLockMode(
            selected_loc_mode or LocationLockMode.AUTO_CONTEXTUAL.value
        ),
        "custom_location": custom_loc_val.strip(),
    }
)
st.session_state["talent_profile"] = live_profile

effective_extra_note = " — ".join(
    p for p in [quick_product_name.strip(), extra_note.strip()] if p
)
effective_raw_specs = "\n\n".join(
    part
    for part in [
        f"KEY FEATURES TO BREAK DOWN (Feature -> Benefit): {quick_key_features.strip()}"
        if quick_key_features.strip()
        else "",
        raw_specs_text.strip(),
    ]
    if part
)

if generate_clicked:
    raw_images = [img_data for _, img_data in valid_uploads]
    has_any_text = bool(
        effective_extra_note
        or effective_raw_specs
        or product_url.strip()
    )
    if not raw_images and not has_any_text and engine_mode != "offline_demo":
        st.warning(
            "Pilih minimal 1 gambar produk terlebih dahulu (atau isi link/deskripsi di Info tambahan).",
            title="Foto produk belum diunggah",
            icon=":material/upload_file:",
        )
    else:
        with st.spinner("Menjalankan analisis produk, Claim Ledger, variasi shot, & juri QC..."):
            try:
                saved_prof = save_talent_profile(live_profile, profile_dir)
                st.session_state["talent_profile"] = saved_prof
                st.session_state["cached_product_images"] = raw_images
                st.session_state["generated_vo_mp3"] = None
                st.session_state["generated_vo_srt"] = None
                st.session_state["generated_vo_duration"] = None
                record, comp_rep, proj_dir, arts, k_warns = generate_blueprint_service(
                    product_images_bytes=raw_images,
                    profile=st.session_state["talent_profile"],
                    scene_structure=active_scene_structure,
                    extra_note=effective_extra_note,
                    engine_mode=engine_mode,
                    cfg=cfg,
                    gemini_key=active_gemini_key,
                    openrouter_key=active_or_key,
                    previous_hooks=st.session_state["previous_hooks"],
                    platform_mode=active_platform_mode,
                    product_url=product_url,
                    raw_specs_text=effective_raw_specs,
                    auto_web_enrich=auto_web_enrich,
                    variation_index=st.session_state["variation_counter"],
                    workflow_mode=active_workflow_mode,
                    audio_strategy=active_audio_strategy,
                    video_goal=active_goal_enum,
                    ugc_format=active_ugc_format,
                    promo_data=active_promo_data,
                    product_name_hint=quick_product_name.strip(),
                    require_high_quality=require_high_quality,
                    has_avatar_photo=(get_saved_avatar_photo_path(profile_dir) is not None),
                )
                st.session_state["record"] = record
                st.session_state["compliance_report"] = comp_rep
                st.session_state["project_dir"] = str(proj_dir)
                st.session_state["artifacts"] = {k: str(v) for k, v in arts.items()}
                st.session_state["knowledge_warnings"] = k_warns
                st.session_state["previous_hooks"] = list(record.previous_hooks)
                st.session_state["variation_counter"] += 1
                st.toast(f"Blueprint siap ({record.model_used})")
            except Exception as exc:
                safe_err = redact_secrets(str(exc), [active_gemini_key, active_or_key])
                st.error(safe_err, title="Gagal membuat prompt", icon=":material/error:")

# ── Output Cockpit ───────────────────────────────────────────────────────────
record_obj: SavedBlueprintRecord | None = st.session_state.get("record")
comp_obj = st.session_state.get("compliance_report")

def _claude_product_context(rec: SavedBlueprintRecord) -> str:
    """Product facts for Claude: name, category, verified vs unverified claims, platform."""
    bp_ = rec.blueprint
    pa_ = bp_.product_analysis
    lines = [
        f"Product name: {pa_.product_name}",
        f"Category: {pa_.category}",
        f"Platform: {rec.platform_mode.value}",
        f"Target buyer: {pa_.target_audience}",
    ]
    if pa_.usp:
        lines.append("Listing USPs: " + "; ".join(pa_.usp))
    if pa_.pain_points:
        lines.append("Buyer pain points: " + "; ".join(pa_.pain_points))
    pk_ = bp_.product_knowledge
    if pk_.technical_specs_and_materials:
        lines.append("Technical specs (check against the claim ledger): " + "; ".join(pk_.technical_specs_and_materials))
    if pk_.how_it_works_or_usage_tip:
        lines.append(f"How it is used: {pk_.how_it_works_or_usage_tip}")
    if pk_.top_buyer_objection_and_answer:
        lines.append(f"Top buyer objection: {pk_.top_buyer_objection_and_answer}")
    verified = [c.text for c in bp_.claim_ledger if c.verified]
    unverified = [c.text for c in bp_.claim_ledger if not c.verified]
    if verified:
        lines.append("VERIFIED claims (allowed): " + "; ".join(verified))
    if unverified:
        lines.append("UNVERIFIED claims (must be marked *): " + "; ".join(unverified))
    return "\n".join(lines)


def _render_claude_finalizer(rec: SavedBlueprintRecord, raw_scenes_text: str) -> None:
    """PRIVATE only: send Gemini scenes to Claude Code and show the final Flow prompts."""
    proj_dir_ = Path(st.session_state["project_dir"])
    state_key = f"claude_pkg_{rec.project_id}"
    if state_key not in st.session_state:
        st.session_state[state_key] = load_saved_package(proj_dir_)

    st.divider()
    st.subheader("Finalisasi dengan Claude")
    cli = get_claude_cli_status()
    if not cli.available:
        st.warning(
            cli.message_id + "\n\nSampai siap, pakai prompt Gemini di atas.",
            title="Claude Code belum siap",
            icon=":material/terminal:",
        )
        return

    st.caption(
        "Naskah scene di atas dikirim ke Claude Code di laptop ini, diperhalus dengan skill "
        "`flow-prompt-enhancer`, lalu dicek otomatis (budget kata, durasi, tag produk). "
        f"Model: `{get_claude_model()}`. Memakai kuota langganan Claude Anda, kira-kira 2–5 menit."
    )
    voice_choice = st.segmented_control(
        "Sumber suara VO",
        options=["ai_character", "own_voice"],
        format_func=lambda v: "Suara AI di dalam prompt" if v == "ai_character" else "Rekam suara sendiri (paling aman)",
        default="ai_character",
        key="claude_voice_mode",
    )
    voice_mode = voice_choice or "ai_character"
    if voice_mode == "ai_character":
        st.caption(
            "Catatan: TikTok Shop Amerika sudah melarang suara AI di video belanja. "
            "Aturan untuk Indonesia belum dipastikan, jadi cek Akademi TikTok Shop sebelum produksi besar."
        )
    if st.button(
        "Finalisasi dengan Claude",
        type="primary",
        icon=":material/auto_awesome:",
        width="stretch",
        key="btn_claude_finalize",
    ):
        with st.spinner("Claude sedang menyempurnakan prompt per scene..."):
            try:
                result = enhance_flow_prompts(
                    raw_scenes_text,
                    _claude_product_context(rec),
                    cli_path=cli.path,
                    voice_mode=voice_mode,
                )
            except FlowEnhancerError as exc:
                st.error(
                    f"{exc}\n\nPrompt Gemini di atas tetap bisa dipakai.",
                    title="Finalisasi Claude gagal",
                    icon=":material/error:",
                )
            else:
                save_package(result.package, proj_dir_, rec.blueprint.product_analysis.product_name)
                st.session_state[state_key] = result.package
                st.session_state[f"{state_key}_issues"] = result.issues

    pkg = st.session_state.get(state_key)
    if pkg is None:
        return

    issues = st.session_state.get(f"{state_key}_issues") or []
    if issues:
        st.warning(
            "Claude sudah mencoba memperbaiki, tapi masih ada catatan berikut. Cek sebelum render:\n"
            + "\n".join(f"- {i}" for i in issues),
            title="Catatan validasi otomatis",
            icon=":material/rule:",
        )
    else:
        st.success(
            "Hasil Claude lolos validasi otomatis. Tempel per scene ke Google Flow.",
            title="Prompt final siap pakai",
            icon=":material/task_alt:",
        )

    if pkg.notes_id:
        with st.expander("Catatan perbaikan dari Claude", icon=":material/edit_note:"):
            st.markdown("\n".join(f"- {n}" for n in pkg.notes_id))
    for step_idx, step in enumerate(pkg.setup, start=1):
        with st.container(border=True):
            st.markdown(f"**Setup {step_idx} · {step.title_id}**")
            if step.instruction_id:
                st.markdown(step.instruction_id)
            if step.prompt_en:
                st.code(step.prompt_en, language="text", wrap_lines=True)
    for sc_ in pkg.scenes:
        with st.container(border=True):
            st.markdown(
                f"**Scene {sc_.scene_number} · {sc_.role}** — {sc_.model} · {sc_.duration_sec} detik · `{sc_.flow_step}`"
            )
            if sc_.on_screen_text_id:
                st.caption(f"Teks layar: `{sc_.on_screen_text_id}`")
            if sc_.prompt_en:
                st.code(sc_.prompt_en, language="text", wrap_lines=True)
            if sc_.vo_id:
                st.caption(f"VO ({sc_.vo_word_count} kata): {sc_.vo_id}")
    if pkg.capcut_steps_id:
        with st.expander("Langkah merangkai di CapCut", icon=":material/content_cut:"):
            st.markdown("\n".join(f"{i}. {s_}" for i, s_ in enumerate(pkg.capcut_steps_id, start=1)))
    if pkg.claims_to_check_id:
        st.warning(
            "\n".join(f"- {c}" for c in pkg.claims_to_check_id),
            title="Klaim yang perlu dicek sebelum produksi",
            icon=":material/fact_check:",
        )
    with st.expander("Salin semua prompt Claude sekaligus", icon=":material/content_copy:"):
        st.code(format_package_plain_text(pkg), language="text", wrap_lines=True)
    st.download_button(
        "Download prompt final Claude (.md)",
        data=render_package_markdown(pkg, rec.blueprint.product_analysis.product_name).encode("utf-8"),
        file_name=f"{rec.project_id}_flow_prompts_claude.md",
        mime="text/markdown",
        icon=":material/download:",
        width="stretch",
        key="btn_dl_claude_prompts_md",
    )


if record_obj is not None and comp_obj is not None:
    bp = record_obj.blueprint
    pa = bp.product_analysis
    pk = bp.product_knowledge
    fs = bp.flow_setup
    cf = bp.capcut_finishing
    qc = bp.qc_scorecard

    st.divider()

    # T02: Model Quality Tier & Fallback Transparency Banner
    q_tier, q_badge = assess_model_quality_tier(record_obj.model_used)
    if q_tier == "low_fallback" or record_obj.fallback_reason:
        st.warning(
            f"**Model Aktual:** `{record_obj.model_used}` — {q_badge}"
            + (f"\n\n**Alasan Fallback:** {record_obj.fallback_reason}" if record_obj.fallback_reason else ""),
            title="Peringatan Kualitas Model Fallback",
            icon=":material/model_training:",
        )

    for kw in st.session_state.get("knowledge_warnings", []):
        st.info(kw, title="Catatan kualitas input & kepatuhan", icon=":material/info:")

    # T03: Hard Compliance Gate — BLOCKED locks copy access until resolved!
    is_blocked = comp_obj.status == "BLOCKED"
    if comp_obj.status != "SAFE":
        issue_lines = "\n".join(
            f"- **[{iss.severity}] {iss.field_name}**: `{iss.matched_phrase}` — {iss.suggestion}"
            for iss in comp_obj.issues
        )
        if is_blocked:
            st.error(
                f"Gerbang Kepatuhan **BLOCKED** — penyalinan prompt dikunci sampai pelanggaran berikut diperbaiki:\n{issue_lines}",
                title="Diblokir demi keamanan akun Shopee / TikTok",
                icon=":material/gpp_bad:",
            )
        else:
            st.warning(
                f"Catatan kehati-hatian kebijakan platform:\n{issue_lines}",
                title="Peringatan kepatuhan",
                icon=":material/policy:",
            )

        if st.button(
            "Perbaiki klaim & visual otomatis ke bahasa aman",
            icon=":material/auto_fix_high:",
            width="stretch",
            key="btn_sanitize",
        ):
            clean_bp = enforce_commercial_mechanisms(
                sanitize_blueprint(bp, promo_data=record_obj.promo_data),
                is_faceless=live_profile.is_faceless,
                platform_mode=record_obj.platform_mode,
                profile=live_profile,
                audio_strategy=bp.audio_strategy,
                video_goal=bp.video_goal,
                ugc_format=bp.ugc_format,
                promo_data=record_obj.promo_data,
                scene_structure=bp.scene_structure,
            )
            clean_comp = audit_blueprint(
                clean_bp,
                promo_data=record_obj.promo_data,
                profile=live_profile,
                has_avatar_photo=(get_saved_avatar_photo_path(profile_dir) is not None),
            )
            clean_qc = evaluate_qc_scorecard(
                clean_bp,
                clean_comp,
                promo_data=record_obj.promo_data,
                similarity_score=record_obj.similarity_score,
            )
            clean_bp = clean_bp.model_copy(update={"qc_scorecard": clean_qc})
            clean_rec = record_obj.model_copy(update={"blueprint": clean_bp})
            proj_dir = Path(st.session_state["project_dir"])
            new_arts = save_blueprint_artifacts(clean_rec, clean_comp, proj_dir)
            st.session_state["record"] = clean_rec
            st.session_state["compliance_report"] = clean_comp
            st.session_state["artifacts"] = {k: str(v) for k, v in new_arts.items()}
            st.rerun()

    ref_paths = [Path(p) for p in record_obj.reference_image_paths if Path(p).is_file()]
    if not ref_paths and record_obj.cropped_ingredient_path:
        cp = Path(record_obj.cropped_ingredient_path)
        if cp.is_file():
            ref_paths = [cp]
    saved_avatar_out = get_saved_avatar_photo_path(profile_dir)
    has_raw_upload = len(st.session_state.get("cached_product_images", [])) > 0
    arts = st.session_state.get("artifacts", {})
    default_srt_path = Path(arts.get("capcut_srt", "")) if arts.get("capcut_srt") else None

    with st.container(border=True):
        st.subheader(f"Siap pakai — {pa.product_name}")
        pillars = audit_commercial_story_pillars(bp)
        qc_badge_txt = f"Skor QC: {qc.total_score}/100" if qc else "Skor QC: -"
        pillar_marks = " · ".join(
            f"{label} {'✓' if pillars.get(key) else '•'}"
            for key, label in (
                ("hook", "Hook"),
                ("emotion_pain", "Pain"),
                ("detail_review", "Detail"),
                ("solution_usp", "Solusi"),
                ("before_after", "Before-After"),
                ("cta", "CTA"),
            )
        )
        st.caption(
            f"**{qc_badge_txt}** · {len(bp.scenes)} scene · ±{sum(s.duration_sec for s in bp.scenes)} detik total · "
            f"Format: `{bp.ugc_format.value}` · Suara: `{bp.audio_strategy.value}` · Unsur: {pillar_marks}"
        )

        if qc and not qc.passed_gate and not is_blocked:
            st.warning(
                f"Skor QC saat ini **{qc.total_score}/100** (< 70). Tinjau area perbaikan di bawah atau klik **Buat Ulang**.",
                title="Gerbang Kualitas QC di bawah 70",
                icon=":material/fact_check:",
            )

        # T11: Claim Ledger visible BEFORE copy button
        with st.expander(
            f"Claim Ledger ({len([c for c in bp.claim_ledger if c.verified])} klaim terverifikasi) & 3 Varian Hook A/B/C",
            expanded=False,
            icon=":material/verified:",
        ):
            if bp.claim_ledger:
                st.markdown("**Claim Ledger (Hanya klaim `VERIFIED` yang diizinkan masuk ke VO):**")
                st.table(
                    [
                        {
                            "Klaim / Spek": c.text,
                            "Sumber": c.source,
                            "Status": "VERIFIED" if c.verified else "KARANTINA (Cek Manual)",
                        }
                        for c in bp.claim_ledger
                    ]
                )
            for unv in bp.unverified_claims_notice:
                st.caption(f"⚠️ {unv}")

            if bp.hook_variants:
                st.markdown("**3 Varian Hook Berbeda Tipe (Render ketiganya dengan body yang sama untuk uji A/B):**")
                for hv_idx, hv in enumerate(bp.hook_variants, start=1):
                    st.markdown(
                        f"{hv_idx}. **`{hv.hook_type.value}`** — Teks Layar: `{hv.on_screen_text_id}` · "
                        f"VO: *{hv.verbal_hook_id}* · Visual 0–1d: {hv.visual_hook_0_1s}"
                    )

        scene_prompts = compose_scene_prompts(
            bp,
            profile=live_profile,
            include_voice=include_native_voice,
        )
        total_words = sum(sp["vo_word_count"] for sp in scene_prompts)
        total_sec = sum(sp["duration_sec"] for sp in scene_prompts)
        st.caption(
            f"Tempo VO: **{total_words} kata** untuk ±{total_sec} detik "
            f"(target <= {WORDS_PER_SEC_TARGET:.1f} kata/detik per scene) · "
            "Tiap scene di-generate terpisah di Google Flow (maks 15 detik), lalu disusun berurutan di CapCut."
        )

        if is_laptop_mode:
            assets_col, prompt_col = st.columns([1.0, 1.5], gap="medium")
        else:
            assets_col = nullcontext()
            prompt_col = nullcontext()

        with assets_col:
            if ref_paths:
                primary_bytes = ref_paths[0].read_bytes()
                st.image(
                    primary_bytes,
                    width=130,
                    alt="Foto produk bersih ProductAuthority.jpg siap upload ke Google Flow",
                )
                st.download_button(
                    "1. Download ProductAuthority.jpg",
                    data=primary_bytes,
                    file_name="ProductAuthority.jpg",
                    mime="image/jpeg",
                    icon=":material/download:",
                    width="stretch",
                    key="btn_dl_ing_clean",
                )
                if len(ref_paths) >= 2:
                    st.download_button(
                        f"Download semua {len(ref_paths)} sudut referensi (.zip)",
                        data=build_references_zip(ref_paths),
                        file_name=f"{record_obj.project_id}_references.zip",
                        mime="application/zip",
                        icon=":material/collections:",
                        width="stretch",
                        key="btn_dl_multi_refs_zip",
                    )

            if saved_avatar_out is not None and not live_profile.is_faceless:
                avatar_bytes = saved_avatar_out.read_bytes()
                st.image(
                    avatar_bytes,
                    width=110,
                    alt="Foto avatar berizin siap upload ke Google Flow",
                )
                st.download_button(
                    "Download avatar_photo.jpg",
                    data=avatar_bytes,
                    file_name="avatar_photo.jpg",
                    mime="image/jpeg",
                    icon=":material/face:",
                    width="stretch",
                    key="btn_dl_avatar_photo",
                )

            st.link_button(
                "2. Buka Google Flow",
                "https://labs.google/fx/tools/flow",
                type="primary",
                icon=":material/open_in_new:",
                width="stretch",
            )

        with prompt_col:
            if is_blocked:
                st.warning(
                    "Prompt disembunyikan sementara karena status kepatuhan **BLOCKED**. "
                    "Klik **Perbaiki klaim & visual otomatis** di atas (atau centang persetujuan izin wajah avatar) untuk membuka penyalinan.",
                    icon=":material/lock:",
                )
            else:
                st.markdown(
                    "**Cara pakai:** download referensi di samping -> buat tiap scene di Google Flow sesuai langkahnya "
                    "(ingredient sama di semua scene) -> susun Scene 1 sampai terakhir di CapCut."
                )
                for sp in scene_prompts:
                    with st.container(border=True):
                        st.markdown(
                            f"**Scene {sp['scene_number']} · {sp['role']}** — {sp['duration_sec']} detik · `{sp['flow_action']}`"
                        )
                        st.markdown("\n".join(f"{i}. {step}" for i, step in enumerate(sp["flow_steps_id"], start=1)))
                        st.code(sp["prompt_en"], language="text", wrap_lines=True)
                        st.caption(
                            f"VO ({sp['vo_word_count']} kata): {sp['vo_script_id']} · Teks layar: `{sp['on_screen_text_id']}`"
                        )
                        if sp["flow_action"] == "First + Last Frame" and sp["keyframe_image_prompt_en"]:
                            st.markdown("Prompt keyframe awal & akhir (mode Gambar):")
                            st.code(sp["keyframe_image_prompt_en"], language="text", wrap_lines=True)

                all_prompts_txt = format_all_scene_prompts_text(scene_prompts)
                with st.expander("Salin semua prompt sekaligus", icon=":material/content_copy:"):
                    st.code(all_prompts_txt, language="text", wrap_lines=True)
                st.download_button(
                    "Download semua prompt scene (.txt)",
                    data=all_prompts_txt.encode("utf-8"),
                    file_name=f"{record_obj.project_id}_prompt_per_scene.txt",
                    mime="text/plain",
                    icon=":material/download:",
                    width="stretch",
                    key="btn_dl_scene_prompts_txt",
                )

                if app_mode == "private":
                    _render_claude_finalizer(record_obj, all_prompts_txt)

            with st.container(horizontal=True):
                regen_hook_clicked = st.button(
                    "Ganti Hook",
                    icon=":material/refresh:",
                    width="stretch",
                    key="btn_regenerate_hook",
                )
                regen_all_clicked = st.button(
                    "Buat Ulang (Rotasi Variasi)",
                    icon=":material/shuffle:",
                    width="stretch",
                    key="btn_regenerate_all",
                )

    if regen_hook_clicked:
        with st.spinner("Meracik 3 variasi hook baru..."):
            try:
                proj_dir = Path(st.session_state["project_dir"])
                new_rec, new_comp, new_arts = regenerate_hook_service(
                    record=record_obj,
                    profile=st.session_state["talent_profile"],
                    engine_mode=engine_mode,
                    cfg=cfg,
                    gemini_key=active_gemini_key,
                    openrouter_key=active_or_key,
                    variation_index=st.session_state["variation_counter"],
                    project_dir=proj_dir,
                    product_images_bytes=st.session_state.get("cached_product_images", []),
                    has_avatar_photo=(get_saved_avatar_photo_path(profile_dir) is not None),
                )
                st.session_state["record"] = new_rec
                st.session_state["compliance_report"] = new_comp
                st.session_state["artifacts"] = {k: str(v) for k, v in new_arts.items()}
                st.session_state["previous_hooks"] = list(new_rec.previous_hooks)
                st.session_state["variation_counter"] += 1
                st.rerun()
            except Exception as exc:
                safe_err = redact_secrets(str(exc), [active_gemini_key, active_or_key])
                st.error(safe_err, title="Gagal me-regenerate hook", icon=":material/error:")

    if regen_all_clicked:
        with st.spinner("Merotasi format, kamera, lokasi & naskah baru..."):
            try:
                proj_dir = Path(st.session_state["project_dir"])
                new_rec, new_comp, _, new_arts, k_warns = generate_blueprint_service(
                    product_images_bytes=st.session_state.get("cached_product_images", []),
                    profile=st.session_state["talent_profile"],
                    scene_structure=active_scene_structure,
                    extra_note=effective_extra_note,
                    engine_mode=engine_mode,
                    cfg=cfg,
                    gemini_key=active_gemini_key,
                    openrouter_key=active_or_key,
                    previous_hooks=st.session_state["previous_hooks"],
                    platform_mode=active_platform_mode,
                    product_url=product_url,
                    raw_specs_text=effective_raw_specs,
                    auto_web_enrich=auto_web_enrich,
                    variation_index=st.session_state["variation_counter"],
                    existing_project_dir=proj_dir,
                    workflow_mode=active_workflow_mode,
                    audio_strategy=active_audio_strategy,
                    video_goal=active_goal_enum,
                    ugc_format=active_ugc_format,
                    promo_data=active_promo_data,
                    product_name_hint=quick_product_name.strip(),
                    require_high_quality=require_high_quality,
                    has_avatar_photo=(get_saved_avatar_photo_path(profile_dir) is not None),
                )
                st.session_state["record"] = new_rec
                st.session_state["compliance_report"] = new_comp
                st.session_state["artifacts"] = {k: str(v) for k, v in new_arts.items()}
                st.session_state["knowledge_warnings"] = k_warns
                st.session_state["previous_hooks"] = list(new_rec.previous_hooks)
                st.session_state["variation_counter"] += 1
                st.rerun()
            except Exception as exc:
                safe_err = redact_secrets(str(exc), [active_gemini_key, active_or_key])
                st.error(safe_err, title="Gagal membuat variasi baru", icon=":material/error:")

    # ── Studio Extras: Audio/Caption, Hybrid Real & QC, Posting & Performa ──
    with st.expander(
        "Studio Lengkap: Audio MP3, Hybrid Real, Skor QC, Jadwal Posting & Performa",
        icon=":material/widgets:",
    ):
        tab_vo, tab_scenes, tab_pro, tab_qc, tab_posting, tab_perf = st.tabs(
            [
                "Suara & Caption",
                "Hybrid Real & Rangkai Scene",
                "Mode Pro & Storyboard",
                "QC Scorecard",
                "Posting Anti-Ban",
                "Performa & Komisi",
            ]
        )

        with tab_vo:
            auto_voice, auto_rate = resolve_default_tts_settings(live_profile)
            effective_tts_voice = (
                auto_voice if selected_tts_voice == auto_tts_label else selected_tts_voice
            )
            st.markdown("**Naskah suara (VO) lengkap:**")
            st.code(cf.full_vo_script_id, language="text", wrap_lines=True)

            if bp.audio_strategy not in (AudioStrategy.TTS_CAPCUT, AudioStrategy.REAL_VOICE):
                st.caption(
                    "Catatan: Strategi suara saat ini memakai suara langsung dari Google Flow. "
                    "Jangan menumpuk MP3 TTS di bawah dengan suara klip Flow agar tidak terjadi suara ganda!"
                )

            if st.button(
                f"Buat audio MP3 gratis + SRT ({effective_tts_voice}, tempo {auto_rate})",
                icon=":material/graphic_eq:",
                width="stretch",
                key="btn_tts_mp3",
            ):
                with st.spinner("Menghasilkan vo_capcut.mp3 & subtitle SRT..."):
                    try:
                        proj_dir = Path(st.session_state["project_dir"])
                        mp3_out = proj_dir / "vo_capcut.mp3"
                        srt_out = proj_dir / "vo_capcut.srt"
                        _, vo_dur_sec = synthesize_vo_mp3_with_meta(
                            text=cf.full_vo_script_id,
                            output_mp3=mp3_out,
                            voice=effective_tts_voice,
                            rate=auto_rate,
                            output_srt=srt_out,
                        )
                        st.session_state["generated_vo_mp3"] = str(mp3_out)
                        st.session_state["generated_vo_srt"] = str(srt_out)
                        st.session_state["generated_vo_duration"] = vo_dur_sec
                    except Exception as exc:
                        st.error(str(exc), title="Gagal membuat audio MP3", icon=":material/error:")

            mp3_saved = st.session_state.get("generated_vo_mp3")
            srt_saved = st.session_state.get("generated_vo_srt")
            if mp3_saved and Path(mp3_saved).is_file():
                mp3_bytes = Path(mp3_saved).read_bytes()
                st.audio(mp3_bytes, format="audio/mp3")
                st.download_button(
                    "Download vo_capcut.mp3",
                    data=mp3_bytes,
                    file_name="vo_capcut.mp3",
                    mime="audio/mp3",
                    icon=":material/download:",
                    width="stretch",
                    key="btn_dl_vo_mp3",
                )
                if srt_saved and Path(srt_saved).is_file():
                    st.download_button(
                        "Download vo_capcut.srt",
                        data=Path(srt_saved).read_bytes(),
                        file_name="vo_capcut.srt",
                        mime="text/plain",
                        icon=":material/closed_caption:",
                        width="stretch",
                        key="btn_dl_vo_srt",
                    )

            if default_srt_path and default_srt_path.is_file():
                st.download_button(
                    "Download subtitle CapCut (.srt)",
                    data=default_srt_path.read_bytes(),
                    file_name="capcut_subtitles.srt",
                    mime="text/plain",
                    icon=":material/subtitles:",
                    width="stretch",
                    key="btn_dl_default_srt",
                )

            if record_obj.platform_mode in (PlatformMode.SHOPEE, PlatformMode.BOTH):
                st.markdown("**Caption & hashtag Shopee Video:**")
                st.code(cf.shopee_caption_and_hashtags, language="text", wrap_lines=True)

            if record_obj.platform_mode in (PlatformMode.TIKTOK, PlatformMode.BOTH) and cf.tiktok_caption_and_hashtags.strip():
                st.markdown("**Caption & hashtag TikTok Shop:**")
                st.code(cf.tiktok_caption_and_hashtags, language="text", wrap_lines=True)

            st.markdown("**Pinned comment (Spek Terverifikasi & FAQ):**")
            st.code(pk.pinned_comment_faq_id, language="text", wrap_lines=True)

            st.info(
                f"**BGM:** {cf.bgm_vibe_suggestion}\n\n**Finishing CapCut:** {cf.pacing_tips}",
                title="SOP Finishing CapCut",
                icon=":material/content_cut:",
            )

        with tab_scenes:
            if bp.hybrid_real_clips:
                st.markdown("### Shot List Rekam HP Asli (Mode Hybrid Real — Paling Otentik & Aman)")
                for hc in bp.hybrid_real_clips:
                    st.markdown(
                        f"- **Klip HP {hc.clip_number} ({hc.duration_sec} dtk):** {hc.shot_instruction_id}\n"
                        f"  *Tips sudut & cahaya:* {hc.lighting_and_angle_tip_id}"
                    )
                st.divider()

            st.info(
                "Setiap scene adalah 1 kali generate di **Google Flow** (maks 15 detik):\n"
                "- **`New Scene` (default):** generate terpisah dengan ingredient yang sama (`@ProductAuthority` + `@me`) agar produk & talent konsisten.\n"
                "- **`Save frame -> Start frame`:** pause scene sebelumnya di frame terakhir -> **Save frame** -> jadikan **Start frame** scene berikutnya (sambungan paling mulus).\n"
                "- **`First + Last Frame`:** kunci kondisi awal & akhir (cocok untuk Before-After atau perubahan posisi produk).\n"
                "- **`Real Phone Clip`:** rekam HP asli untuk bukti otentik.\n"
                "Susun Scene 1 sampai terakhir berurutan di CapCut, potong jeda awal/akhir tiap scene.",
                title="Cara Merangkai Scene",
                icon=":material/photo_camera:",
            )
            st.table(
                [
                    {
                        "Scene": sc.scene_number,
                        "Unsur": sc.role,
                        "Durasi": f"{sc.duration_sec} detik",
                        "Cara buat": sc.flow_action,
                        "Kata VO": count_words(sc.vo_script_id),
                    }
                    for sc in bp.scenes
                ]
            )

        with tab_pro:
            if has_raw_upload:
                st.markdown("**Atur ulang batas crop screenshot produk:**")
                top_crop = st.slider("Potong bar atas (%)", 0, 30, 8, key="slider_crop_top")
                bot_crop = st.slider("Potong bar bawah (%)", 0, 50, 24, key="slider_crop_bot")
                if st.button("Terapkan ulang crop", icon=":material/crop_free:", width="stretch", key="btn_recrop"):
                    proj_dir = Path(st.session_state["project_dir"])
                    new_refs, _, new_warns = save_product_reference_images(
                        st.session_state["cached_product_images"],
                        output_dir=proj_dir / "input",
                        top_crop_pct=top_crop / 100.0,
                        bottom_crop_pct=bot_crop / 100.0,
                    )
                    record_obj = record_obj.model_copy(
                        update={
                            "cropped_ingredient_path": str(new_refs[0]),
                            "reference_image_paths": [str(p) for p in new_refs],
                            "ingredient_warnings": new_warns,
                        }
                    )
                    st.session_state["record"] = record_obj
                    st.rerun()

            st.markdown("**Prompt mode Gambar untuk Membersihkan Packshot (bila foto asli berlatar ramai):**")
            st.code(fs.clean_packshot_image_prompt_en, language="text", wrap_lines=True)

            st.markdown(f"**Prompt Contact Sheet Grid Storyboard ({fs.storyboard_grid_layout} — mode Gambar):**")
            if not is_blocked:
                st.code(fs.storyboard_grid_prompt_en, language="text", wrap_lines=True)

            st.markdown("**Prompt Frames First + Last (perubahan kondisi):**")
            if not is_blocked:
                st.code(fs.start_to_end_prompt_en, language="text", wrap_lines=True)

            st.divider()
            st.markdown("**Auto-Splitter Gambar Grid Storyboard -> Keyframe 1..N:**")
            grid_options = ["2x2", "3x2", "2x3", "3x3"]
            default_grid_idx = grid_options.index(fs.storyboard_grid_layout) if fs.storyboard_grid_layout in grid_options else 0
            chosen_grid = st.selectbox("Tata letak panel grid", options=grid_options, index=default_grid_idx, key="select_grid_split_layout")
            trim_pct = st.slider("Buang garis pembatas panel (%)", 0.0, 5.0, 1.5, 0.5, key="slider_grid_trim_pct")
            grid_upload = st.file_uploader(
                "Upload gambar Contact Sheet Grid hasil mode Gambar",
                type=["png", "jpg", "jpeg", "webp"],
                key="grid_splitter_uploader",
            )
            if grid_upload is not None:
                try:
                    cols_n, rows_n = parse_grid_layout(chosen_grid)
                    split_imgs = split_storyboard_grid(
                        grid_upload.getvalue(),
                        cols=cols_n,
                        rows=rows_n,
                        trim_margin_pct=trim_pct / 100.0,
                    )
                    zip_bytes = build_frames_zip(split_imgs, prefix="keyframe")
                    st.download_button(
                        f"Download semua {len(split_imgs)} keyframe (.zip)",
                        data=zip_bytes,
                        file_name=f"{record_obj.project_id}_keyframes.zip",
                        mime="application/zip",
                        type="primary",
                        icon=":material/folder_zip:",
                        width="stretch",
                        key="btn_dl_keyframes_zip",
                    )
                except Exception as exc:
                    st.error(str(exc), title="Gagal memotong grid", icon=":material/error:")

            if arts and not is_blocked:
                st.divider()
                with st.container(horizontal=True):
                    md_file = Path(arts.get("blueprint_md", ""))
                    js_file = Path(arts.get("blueprint_json", ""))
                    if md_file.is_file():
                        st.download_button("Simpan .md", data=md_file.read_bytes(), file_name=md_file.name, width="stretch", key="btn_dl_md")
                    if js_file.is_file():
                        st.download_button("Simpan .json", data=js_file.read_bytes(), file_name=js_file.name, width="stretch", key="btn_dl_json")

        with tab_qc:
            if qc:
                st.subheader(f"Skor Kualitas QC: {qc.total_score}/100")
                st.table(
                    [
                        {
                            "Area": a.area,
                            "Skor": f"{a.score}/{a.max_score}",
                            "Alasan": a.reason,
                            "Saran Perbaikan": a.fix_hint or "-",
                        }
                        for a in qc.areas
                    ]
                )
                for rf in qc.red_flags:
                    st.error(rf, icon=":material/flag:")

        with tab_posting:
            st.markdown("### Checklist Wajib Upload & Anti-Ban")
            for idx_chk, chk in enumerate(bp.upload_checklist_id, start=1):
                st.checkbox(chk, value=False, key=f"chk_upload_{record_obj.project_id}_{idx_chk}")

            st.divider()
            st.markdown("### Perencana Posting Akun (Guard 5 Non-Interaktif / 7 Hari TikTok & Anti-Spam Shopee)")
            acct_name = st.text_input("Nama akun affiliate", value="akun_utama", key="posting_account_input")
            health = evaluate_account_posting_health(
                account_name=acct_name,
                platform=record_obj.platform_mode.value,
                candidate_duration_sec=sum(s.duration_sec for s in bp.scenes),
                candidate_product_name=pa.product_name,
                projects_dir=projects_base_dir,
            )
            st.caption(
                f"7 Hari Terakhir (`{acct_name}`): Total **{health['total_7d']}** video · "
                f"TikTok Non-Interaktif (AIGC): **{health['tiktok_non_interactive_7d']}/5** · "
                f"Interaktif (Real/Hybrid): **{health['tiktok_interactive_7d']}** · Hari ini: **{health['same_day_count']}**"
            )
            for pw in health["warnings"]:
                st.warning(pw, icon=":material/schedule:")

            if st.button("Catat rencana upload video ini ke log akun", icon=":material/event_available:", key="btn_log_post"):
                is_inter = live_profile.is_hybrid_real or bp.audio_strategy == AudioStrategy.REAL_VOICE
                append_posting_entry(
                    PostingEntry(
                        timestamp=datetime.now().isoformat(timespec="seconds"),
                        account_name=acct_name,
                        platform=record_obj.platform_mode.value,  # type: ignore[arg-type]
                        product_name=pa.product_name,
                        duration_sec=sum(s.duration_sec for s in bp.scenes),
                        ugc_format=bp.ugc_format.value,
                        interactivity="interactive_real_hybrid" if is_inter else "non_interactive_aigc",
                    ),
                    projects_dir=projects_base_dir,
                )
                st.success("Tercatat di log posting akun!")
                st.rerun()

        with tab_perf:
            st.markdown("### Feedback Loop Performa & Pantau Komisi AI vs Hybrid Real")
            perf_col1, perf_col2, perf_col3 = st.columns(3)
            with perf_col1:
                p_views = st.number_input("Views", min_value=0, value=0, step=100, key="perf_views")
                p_ret = st.number_input("Retensi 3 detik (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0, key="perf_ret")
            with perf_col2:
                p_clicks = st.number_input("Klik keranjang", min_value=0, value=0, step=5, key="perf_clicks")
                p_orders = st.number_input("Order terjual", min_value=0, value=0, step=1, key="perf_orders")
            with perf_col3:
                p_comm = st.number_input("Komisi cair (Rp)", min_value=0.0, value=0.0, step=5000.0, key="perf_comm")
                p_mode = st.selectbox(
                    "Jenis konten saat tayang",
                    options=["full_ai", "hybrid_real", "real_only"],
                    index=1 if live_profile.is_hybrid_real else 0,
                    key="perf_mode",
                )
            if st.button("Simpan metrik performa video ini", icon=":material/insights:", key="btn_save_perf"):
                append_performance_record(
                    VideoPerformanceRecord(
                        video_id=record_obj.project_id,
                        recorded_at=datetime.now().isoformat(timespec="seconds"),
                        platform=record_obj.platform_mode.value,  # type: ignore[arg-type]
                        product_name=pa.product_name,
                        category=pa.taxonomy_id,
                        ugc_format=bp.ugc_format.value,
                        hook_type=bp.hook_variants[0].hook_type.value if bp.hook_variants else "criteria_warning",
                        content_mode=p_mode,  # type: ignore[arg-type]
                        views=int(p_views),
                        retention_3s_pct=float(p_ret),
                        product_clicks=int(p_clicks),
                        orders=int(p_orders),
                        commission_idr=float(p_comm),
                    ),
                    projects_dir=projects_base_dir,
                )
                st.success("Metrik tersimpan dan bobot generator diperbarui (70% exploit / 30% explore)!")

            csv_upload = st.file_uploader("Atau impor CSV metrik dashboard affiliate", type=["csv"], key="perf_csv_uploader")
            if csv_upload is not None and st.button("Impor CSV Performa", key="btn_import_csv"):
                imported_rows = import_performance_csv(
                    csv_upload.getvalue().decode("utf-8", errors="replace"),
                    projects_dir=projects_base_dir,
                )
                st.success(f"Berhasil mengimpor {len(imported_rows)} baris data performa.")

            board = summarize_scoreboard_and_commission_health(projects_base_dir)
            for cw in board.get("commission_warnings", []):
                st.error(cw, title="Peringatan Risiko Komisi Konten AI", icon=":material/payments:")
            if board.get("combos"):
                st.markdown("**Scoreboard Kombinasi Pemenang (Format × Hook × Kategori):**")
                st.table(board["combos"][:10])
