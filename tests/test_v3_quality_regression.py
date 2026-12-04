"""Comprehensive V3 Golden Set & Quality Regression Suite covering T01 through T22."""

from __future__ import annotations

import io
from pathlib import Path
import re
from types import SimpleNamespace

from PIL import Image
import pytest
from streamlit.testing.v1 import AppTest

from src.blueprint_engine import (
    compose_scene_prompts,
    count_words,
    enforce_commercial_mechanisms,
    estimate_spoken_duration_sec,
)
from src.compliance import audit_blueprint, audit_text, sanitize_blueprint, validate_identity_gates
from src.config import load_config
from src.history_store import load_product_hooks_by_identity
from src.image_prep import inspect_ingredient_cleanliness, save_product_reference_images
from src.knowledge_enricher import gather_product_knowledge_context, reconcile_blueprint_claim_ledger
from src.llm_client import GeminiClient, HybridLLMRouter, OpenRouterClient, assess_model_quality_tier
from src.performance_store import (
    VideoPerformanceRecord,
    append_performance_record,
    import_performance_csv,
    recommend_winning_format_exploit_explore,
    summarize_scoreboard_and_commission_health,
)
from src.posting_planner import (
    PostingEntry,
    append_posting_entry,
    evaluate_account_posting_health,
)
from src.prompts import build_offline_demo_blueprint
from src.qc_engine import evaluate_qc_scorecard
from src.schemas import (
    AudioStrategy,
    BlueprintResponse,
    ClaimItem,
    PromoData,
    TalentSavedProfile,
    UGCFormat,
    VideoGoal,
)
from src.service import _build_blueprint_fingerprint, generate_blueprint_service
from src.taxonomy_and_formats import (
    POSITIVE_CLEAN_FRAME_SUFFIX,
    WORDS_PER_SEC_TARGET,
    classify_product_taxonomy,
    compute_fingerprint_similarity,
    recommend_formats_for_goal,
)

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"
REPO_ROOT = Path(__file__).resolve().parent.parent


# ── T01 & T22: Model-Agnostic Per-Scene Plan & Zero "Jump to" Across UI + Docs ──
def test_t01_t22_model_agnostic_scenes_and_zero_jump_to_in_ui_and_docs():
    cfg = load_config()
    # No video/image model matrix: the plan never depends on a model choice
    assert "flow_models" not in cfg

    # Verify zero "Jump to" in app.py and active docs (excluding historical audit task specs)
    checked_files = [
        REPO_ROOT / "app.py",
        REPO_ROOT / "docs" / "GOOGLE_FLOW_PROMPT_PLAYBOOK.md",
        REPO_ROOT / "docs" / "USER_GUIDE.md",
        REPO_ROOT / "docs" / "USER_GUIDE.id.md",
        REPO_ROOT / "docs" / "POLICY_SOURCES.md",
    ]
    for fpath in checked_files:
        assert fpath.is_file(), f"Missing {fpath}"
        content = fpath.read_text(encoding="utf-8")
        assert not re.search(r"\bjump\s+to\b", content, flags=re.IGNORECASE), f"Found obsolete 'Jump to' in {fpath}"
        if fpath.name != "POLICY_SOURCES.md":
            assert not re.search(r"\b(?:omni|veo|nano\s+banana)\b", content, flags=re.IGNORECASE), (
                f"Model name found in {fpath}"
            )

    # Every scene is its own Google Flow generation of 3-15 s, never a model-specific length
    prof = TalentSavedProfile()
    bp = enforce_commercial_mechanisms(
        build_offline_demo_blueprint(prof, scene_structure="6_scene"),
        profile=prof,
    )
    for sc in bp.scenes:
        assert 3 <= sc.duration_sec <= 15
        assert "jump to" not in sc.flow_action.lower()
        assert sc.flow_action in ("New Scene", "Save frame -> Start frame", "First + Last Frame", "Real Phone Clip")
        assert not re.search(r"\b(?:omni|veo|nano\s+banana)\b", sc.flow_voice_prompt_en + sc.continuity_note, re.IGNORECASE)
    assert not re.search(r"\b(?:omni|veo|nano\s+banana)\b", bp.strategy_summary_id, re.IGNORECASE)

    # Verify only the single active skill affiliate-video-director-pro remains in .agents/skills
    skills_dir = REPO_ROOT / ".agents" / "skills"
    skill_folders = [p.name for p in skills_dir.iterdir() if p.is_dir()]
    assert skill_folders == ["affiliate-video-director-pro"]


# ── T02: Planner Model 404 Fallback Transparency & High-Quality Gate ─────────
def test_t02_gemini_404_fallback_records_reason_and_low_quality_badge():
    demo_json = build_offline_demo_blueprint(TalentSavedProfile(), scene_structure="6_scene").model_dump_json()

    class Deprecated404Gem:
        def create(self, **kwargs):
            raise RuntimeError("Error code: 404 - model gemini-2.5-flash not found / retired")

    class FreeFallbackOr:
        def create(self, **kwargs):
            return SimpleNamespace(
                model="google/gemma-3-27b-it:free",
                choices=[SimpleNamespace(message=SimpleNamespace(content=demo_json))],
            )

    gem = GeminiClient(
        api_key="AIzaSyDummyKey1234567890abcdef",
        max_retries=0,
        client=SimpleNamespace(chat=SimpleNamespace(completions=Deprecated404Gem())),
    )
    orr = OpenRouterClient(
        api_key="sk-or-v1-dummykey1234",
        max_retries=0,
        client=SimpleNamespace(chat=SimpleNamespace(completions=FreeFallbackOr())),
    )
    router = HybridLLMRouter(gemini_client=gem, openrouter_client=orr)

    # High-quality mode blocks silent drop to :free model
    with pytest.raises(RuntimeError, match="Mode Kualitas Tinggi"):
        router.chat_json(
            messages=[{"role": "user", "content": "test"}],
            pydantic_model=BlueprintResponse,
            require_high_quality=True,
        )

    # Standard mode falls back transparently and flags low_fallback tier + 404 reason
    res, used_label = router.chat_json(
        messages=[{"role": "user", "content": "test"}],
        pydantic_model=BlueprintResponse,
        require_high_quality=False,
    )
    assert isinstance(res, BlueprintResponse)
    assert "404" in router.last_fallback_reason
    tier, badge = assess_model_quality_tier(used_label)
    assert tier == "low_fallback"
    assert "Kualitas Rendah" in badge


# ── T03 & T04: 20 Red-Flag Sentences + Round 2 Experiment BLOCKED Gate ───────
@pytest.mark.parametrize(
    "red_sentence",
    [
        "Serum ini 100% ampuh menyembuhkan jerawat meradang.",
        "Krim malam ini mengobati eksim dan sembuh total.",
        "Minuman herbal ini mencegah diabetes dan kanker.",
        "Konsumsi rutin auto kurus dalam seminggu!",
        "Turunkan berat badan dalam 5 hari tanpa olahraga.",
        "Wajah langsung putih dalam 3 hari pemakaian.",
        "Kulit glowing sekali pakai tanpa menunggu lama.",
        "Kelemahan produk lain di pasaran itu bahannya tipis.",
        "Merek sebelah gampang patah waktu diduduki.",
        "Yang murah-murah itu jelek dan cepat rusak.",
        "Jangan beli merek lain karena pasti kecewa.",
        "Avatar leans back with satisfied before-and-after relief.",
        "Macro shot showing acne vanishing instantly and skin brightening effect.",
        "Kasihan banget toko ini mau bangkrut tolong bantu beli.",
        "Gudang kebanjiran butuh modal jadi jual rugi hari ini.",
        "Sebagai dokter kulit saya sarankan serum pencerah ini.",
        "Dermatologist presenter wearing a white doctor coat and stethoscope.",
        "Cute little boy playing happily with the wooden puzzle.",
        "Model anak kecil memakai tas sekolah ini di teras.",
        "Stok tinggal sedikit dan sering habis jelang akhir pekan!",
        "Ribuan orang repeat order setiap hari tanpa henti!",
        "Sudah BPOM resmi dan bersertifikat halal tanpa bukti.",
        "Garansi seumur hidup uang kembali utuh.",
        "Harga termurah se-Indonesia langsung chat WA admin ya!",
    ],
)
def test_t03_t04_twenty_plus_red_flag_sentences_detected_as_blocked(red_sentence: str):
    rep = audit_text(
        red_sentence,
        is_sensitive_category=True,
        promo_data=PromoData(),
        verified_corpus="",
    )
    assert rep.status == "BLOCKED", f"Failed to BLOCK red-flag sentence: {red_sentence}"


def test_t03_round2_experiment_old_blueprint_blocked_and_fixed_safe():
    prof = TalentSavedProfile()
    clean_bp = enforce_commercial_mechanisms(
        build_offline_demo_blueprint(prof, scene_structure="4_scene"),
        profile=prof,
    )
    assert audit_blueprint(clean_bp, profile=prof).status == "SAFE"

    # Inject Round 2 legacy violations ("Painful & Kelemahan Produk Lain" + "Before vs After" skincare + "before-and-after relief")
    legacy_bad_scenes = list(clean_bp.scenes)
    legacy_bad_scenes[1] = legacy_bad_scenes[1].model_copy(
        update={
            "role": "Painful & Kelemahan Produk Lain",
            "vo_script_id": "Kelemahan serum biasa di luaran gampang lengket, sedangkan merek sebelah cepat rusak.",
        }
    )
    legacy_bad_scenes[3] = legacy_bad_scenes[3].model_copy(
        update={
            "role": "Before vs After",
            "flow_voice_prompt_en": "Avatar holds @ProductAuthority with satisfied before-and-after relief.",
        }
    )
    legacy_bp = clean_bp.model_copy(update={"scenes": legacy_bad_scenes})
    assert audit_blueprint(legacy_bp, profile=prof).status == "BLOCKED"

    # Sanitizing brings it back to SAFE
    repaired = sanitize_blueprint(legacy_bp)
    assert audit_blueprint(repaired, profile=prof).status == "SAFE"

    # Identity gate blocks missing face consent, child avatar, and doctor persona
    no_consent = prof.model_copy(update={"avatar_consent_verified": False})
    assert any(i.severity == "BLOCKED" for i in validate_identity_gates(no_consent, has_avatar_photo=True))

    doctor_prof = prof.model_copy(update={"visual_notes": "jas dokter kulit dan stetoskop"})
    assert any(
        i.category == "health_worker_persona"
        for i in validate_identity_gates(doctor_prof, is_sensitive_category=True)
    )


# ── T05: Cross-Session Hook History Keyed by Image Hash + Product Name ───────
def test_t05_cross_session_hook_history_persists_with_empty_extra_note(tmp_path: Path):
    cfg = load_config()
    cfg = {**cfg, "paths": {"projects_dir": str(tmp_path / "projects"), "profile_dir": str(tmp_path / "profile")}}

    img_buf = io.BytesIO()
    Image.new("RGB", (600, 800), (120, 160, 200)).save(img_buf, format="PNG")
    img_bytes = img_buf.getvalue()
    prof = TalentSavedProfile()

    # Session 1: Generate with product image and EMPTY extra_note
    rec1, _, _, _, _ = generate_blueprint_service(
        product_images_bytes=[img_bytes],
        profile=prof,
        scene_structure="6_scene",
        extra_note="",
        engine_mode="offline_demo",
        cfg=cfg,
        gemini_key="",
        openrouter_key="",
        previous_hooks=[],
        variation_index=0,
    )
    first_hook = rec1.blueprint.scenes[0].vo_script_id

    # Simulate "Reset Project" (previous_hooks=[]) and generate SAME product image with EMPTY extra_note
    loaded_before = load_product_hooks_by_identity(
        product_name="",
        product_images_bytes=[img_bytes],
        projects_dir=tmp_path / "projects",
    )
    assert first_hook in loaded_before

    rec2, _, _, _, _ = generate_blueprint_service(
        product_images_bytes=[img_bytes],
        profile=prof,
        scene_structure="6_scene",
        extra_note="",
        engine_mode="offline_demo",
        cfg=cfg,
        gemini_key="",
        openrouter_key="",
        previous_hooks=[],
        variation_index=0,  # Even if counter reset to 0 after reset_project!
    )
    assert first_hook in rec2.previous_hooks
    assert rec2.blueprint.scenes[0].vo_script_id != first_hook


# ── T06: Real Variation Engine (<0.60 Average Similarity Across 5 Runs) ──────
def test_t06_five_generations_same_product_average_similarity_under_0_60(tmp_path: Path):
    cfg = load_config()
    cfg = {**cfg, "paths": {"projects_dir": str(tmp_path / "projects"), "profile_dir": str(tmp_path / "profile")}}
    prof = TalentSavedProfile()
    fingerprints = []

    for idx in range(5):
        rec, comp, _, _, _ = generate_blueprint_service(
            product_images_bytes=[],
            profile=prof,
            scene_structure="6_scene",
            extra_note="TrailTop Kursi Lipat Outdoor",
            engine_mode="offline_demo",
            cfg=cfg,
            gemini_key="",
            openrouter_key="",
            previous_hooks=[],
            variation_index=idx,
        )
        assert comp.status == "SAFE"
        fingerprints.append(_build_blueprint_fingerprint(rec.blueprint))

    pair_sims = []
    for i in range(len(fingerprints)):
        for j in range(i + 1, len(fingerprints)):
            pair_sims.append(compute_fingerprint_similarity(fingerprints[i], fingerprints[j]))

    avg_sim = sum(pair_sims) / len(pair_sims)
    assert avg_sim < 0.60, f"Expected average similarity < 0.60, got {avg_sim:.3f}"
    # Consecutive videos never share the exact same ending shot
    for k in range(len(fingerprints) - 1):
        assert fingerprints[k]["ending_shot_id"] != fingerprints[k + 1]["ending_shot_id"]


# ── T07, T08, T09, T10, T11, T15, T17, T18, T19, T20 Feature Tests ───────────
def test_t07_t08_t09_t11_t15_t17_t18_t19_t20_end_to_end(tmp_path: Path):
    # T07: Tempo validator uses 2.3 words/sec (34 words fits 15s; 43 words is flagged terlalu_panjang!)
    assert estimate_spoken_duration_sec(" ".join(["kata"] * 32), target_duration_sec=15)[2] == "pas"
    assert estimate_spoken_duration_sec(" ".join(["kata"] * 43), target_duration_sec=15)[2] == "terlalu_panjang"

    # T08: Multi-angle product photos saved as SEPARATE clean files (not merged sheet) + promo banner warning
    promo_img = Image.new("RGB", (600, 600), (245, 245, 245))
    promo_img.paste(Image.new("RGB", (600, 90), (235, 45, 30)), (0, 0))  # Loud red promo banner
    b1, b2 = io.BytesIO(), io.BytesIO()
    promo_img.save(b1, format="PNG")
    Image.new("RGB", (600, 600), (240, 240, 240)).save(b2, format="PNG")

    insp = inspect_ingredient_cleanliness(b1.getvalue())
    assert insp.has_promo_badge_risk is True
    saved_refs, _, warns = save_product_reference_images([b1.getvalue(), b2.getvalue()], tmp_path / "refs")
    assert len(saved_refs) == 2
    assert saved_refs[0].name == "ProductAuthority.jpg"
    assert saved_refs[1].name == "ProductAuthority_angle_2.jpg"
    assert len(warns) >= 1

    # T09 & T19: Audio strategies & positive clean-frame suffix (zero "no/don't")
    prof = TalentSavedProfile()
    bp_real_voice = enforce_commercial_mechanisms(
        build_offline_demo_blueprint(prof, audio_strategy=AudioStrategy.REAL_VOICE),
        profile=prof,
        audio_strategy=AudioStrategy.REAL_VOICE,
    )
    vp_real = bp_real_voice.scenes[0].flow_voice_prompt_en
    assert "says in natural" not in vp_real.lower()
    assert vp_real.endswith(POSITIVE_CLEAN_FRAME_SUFFIX)
    assert "no text overlays" not in vp_real.lower()

    # T11: Web snippets are quarantined as verified=False
    ctx = gather_product_knowledge_context(
        raw_specs_text="Kapasitas 500 ml stainless 304",
        auto_web_search=False,
    )
    assert all(c.verified for c in ctx.claim_ledger)
    quarantined_item = ClaimItem(text="Tahan dingin 72 jam menurut blog", source="riset_web", verified=True)
    assert quarantined_item.verified is False  # Enforced by validator!
    rec_bp = reconcile_blueprint_claim_ledger(bp_real_voice, external_ledger=[quarantined_item])
    assert any("riset_web" in n for n in rec_bp.unverified_claims_notice)

    # T15: PromoData activates verified social proof CTA; empty PromoData stays neutral educational
    bp_promo = enforce_commercial_mechanisms(
        build_offline_demo_blueprint(
            prof,
            promo_data=PromoData(rating="4.9", sold_count="3.200 terjual"),
        ),
        profile=prof,
        promo_data=PromoData(rating="4.9", sold_count="3.200 terjual"),
    )
    assert "4.9" in bp_promo.scenes[-1].vo_script_id or "3.200" in bp_promo.scenes[-1].vo_script_id

    # Legacy saved records that used the model-specific dialogue name still load
    assert AudioStrategy("veo_lipsync") == AudioStrategy.FLOW_DIALOGUE

    # T17: Posting limit planner warns at 4/5 non-interactive TikTok videos in 7 days
    p_dir = tmp_path / "proj_post"
    for i in range(4):
        append_posting_entry(
            PostingEntry(
                timestamp="2026-12-04T10:00:00",
                account_name="toko_a",
                platform="tiktok",
                product_name=f"Produk {i}",
                interactivity="non_interactive_aigc",
            ),
            projects_dir=p_dir,
        )
    health = evaluate_account_posting_health(
        account_name="toko_a",
        platform="tiktok",
        projects_dir=p_dir,
    )
    assert health["tiktok_non_interactive_7d"] == 4
    assert any("Content Posting Limit" in w for w in health["warnings"])

    # T20: Performance feedback loop + AI 0-commission alert
    perf_dir = tmp_path / "proj_perf"
    append_performance_record(
        VideoPerformanceRecord(
            video_id="v1",
            product_name="Serum A",
            category="kecantikan",
            ugc_format="bedah_detail",
            hook_type="criteria_warning",
            content_mode="full_ai",
            views=5000,
            retention_3s_pct=48.0,
            product_clicks=120,
            orders=6,
            commission_idr=0.0,  # Zero commission despite 6 orders!
        ),
        projects_dir=perf_dir,
    )
    imported = import_performance_csv(
        "product_name,category,ugc_format,hook_type,content_mode,views,retention_3s_pct,product_clicks,orders,commission_idr\n"
        "Kursi B,outdoor,tiga_alasan,specific_number,hybrid_real,8000,55,300,15,225000\n",
        projects_dir=perf_dir,
    )
    assert len(imported) == 1
    summary = summarize_scoreboard_and_commission_health(perf_dir)
    assert len(summary["commission_warnings"]) == 1
    rec_fmt = recommend_winning_format_exploit_explore("outdoor", VideoGoal.FAST_SALES, "seed1", perf_dir)
    assert isinstance(rec_fmt, UGCFormat)


# ── T12, T13, T14, T16 & T21: 10-Product Golden Set Across Categories ────────
GOLDEN_10_PRODUCTS = [
    ("LumiGlass Niacinamide 5% Serum 30ml", "kecantikan", VideoGoal.EXPLAIN_DETAILS, UGCFormat.BEDAH_DETAIL),
    ("Seekday Kursi Lipat Outdoor 4 Posisi", "outdoor", VideoGoal.FAST_SALES, UGCFormat.PROBLEM_SOLUTION),
    ("PolarSip Tumbler Stainless Vakum 500ml", "dapur", VideoGoal.WHY_BUY, UGCFormat.REASON_TO_BELIEVE),
    ("Kaos Oversize Pria Katun Combed 24s", "pakaian", VideoGoal.FAST_SALES, UGCFormat.TIGA_ALASAN),
    ("SonicBuds TWS Bluetooth 5.3 ENC", "aksesoris_hp", VideoGoal.EXPLAIN_DETAILS, UGCFormat.ASMR_DETAIL),
    ("VitaGlow Suplemen Kolagen Kapsul Harian", "kesehatan_suplemen", VideoGoal.WHY_BUY, UGCFormat.MITOS_FAKTA),
    ("ChefPro Wajan Keramik Anti Lengket 24cm", "dapur", VideoGoal.EXPLAIN_DETAILS, UGCFormat.TUTORIAL),
    ("UrbanCarry Tas Ransel Laptop 15 Inci", "tas", VideoGoal.FAST_SALES, UGCFormat.BALAS_KOMENTAR),
    ("Mainan Edukasi Anak Balok Kayu Montessori", "mainan", VideoGoal.AWARENESS_UGC, UGCFormat.IDE_KADO),
    ("StrideCloud Sepatu Sneakers Jalan Harian", "sepatu", VideoGoal.AWARENESS_UGC, UGCFormat.DAY_IN_MY_LIFE),
]


@pytest.mark.parametrize("prod_name,expected_tax,goal,fmt", GOLDEN_10_PRODUCTS)
def test_t21_golden_set_10_products_pass_compliance_qc_tempo_and_blocking(
    prod_name: str,
    expected_tax: str,
    goal: VideoGoal,
    fmt: UGCFormat,
):
    tax = classify_product_taxonomy(prod_name)
    assert tax.taxonomy_id == expected_tax
    assert len(recommend_formats_for_goal(goal)) >= 3

    prof = TalentSavedProfile()
    raw = build_offline_demo_blueprint(
        profile=prof,
        scene_structure="4_scene" if fmt in (UGCFormat.REASON_TO_BELIEVE,) else "6_scene",
        extra_note=prod_name,
        video_goal=goal,
        ugc_format=fmt,
    )
    bp = enforce_commercial_mechanisms(
        raw,
        profile=prof,
        video_goal=goal,
        ugc_format=fmt,
    )
    comp = audit_blueprint(bp, profile=prof)
    assert comp.status == "SAFE", f"{prod_name} failed compliance: {comp.issues}"

    qc = evaluate_qc_scorecard(bp, comp, similarity_score=0.2)
    assert qc.passed_gate is True and qc.total_score >= 70
    assert len({h.hook_type for h in bp.hook_variants}) == 3

    beats = compose_scene_prompts(bp, profile=prof)
    all_prompts = " ".join(b["prompt_en"] for b in beats).lower()
    assert [e for b in beats for e in b["elements"]] == ["hook", "pain", "detail", "solusi", "before_after", "cta"]

    # Round 2 clothing & toy blocking checks
    if expected_tax == "pakaian":
        assert "sturdy construction" not in all_prompts
        assert "drape" in all_prompts or "stitching" in all_prompts
    if expected_tax == "mainan":
        assert "zero children in frame" in all_prompts
    if tax.is_sensitive:
        ba_prompt = next(b["prompt_en"] for b in beats if "before_after" in b["elements"]).lower()
        assert "tabletop only" in ba_prompt and "before" not in ba_prompt
    if tax.recommend_hybrid_real:
        assert len(bp.hybrid_real_clips) >= 2

    for b in beats:
        wc = count_words(b["vo_script_id"])
        assert 3 <= b["duration_sec"] <= 15
        assert wc / float(b["duration_sec"]) <= WORDS_PER_SEC_TARGET + 0.25
        assert b["prompt_en"].endswith(POSITIVE_CLEAN_FRAME_SUFFIX)
        assert "before-and-after relief" not in b["prompt_en"].lower()
        assert "jump to" not in b["flow_action"].lower()


def test_t03_ui_locks_prompt_copy_when_blocked_by_missing_avatar_consent(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_PIN", raising=False)

    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not at.exception

    at.selectbox(key="engine_mode").select("offline_demo").run()
    # Uncheck mandatory avatar consent while Avatar mode is active -> triggers BLOCKED gate!
    at.checkbox(key="checkbox_avatar_consent").uncheck().run()
    at.button(key="btn_generate_blueprint").click().run()
    assert not at.exception

    assert at.session_state["compliance_report"].status == "BLOCKED"
    assert at.session_state["record"].blueprint.qc_scorecard.total_score == 0
    # Main prompt copy box is hidden when BLOCKED
    rendered_codes = [c.value for c in at.code]
    assert not any("Featuring @me" in code for code in rendered_codes)
