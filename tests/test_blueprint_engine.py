"""Tests for V3 Commercial-Grade Mechanisms, Presets, Screenshot Cropper, SRT, History, & Positive Google Flow Prompts."""

import io
from pathlib import Path
import zipfile

from PIL import Image

from src.blueprint_engine import (
    apply_regenerated_hook,
    audit_commercial_story_pillars,
    compose_scene_prompts,
    count_words,
    detect_flow_prompt_hallucination_risks,
    enforce_commercial_mechanisms,
    estimate_spoken_duration_sec,
    normalize_indonesian_speech_orthography,
)
from src.history_store import append_product_hook, list_saved_blueprints, load_product_hooks
from src.image_prep import (
    build_frames_zip,
    parse_grid_layout,
    prepare_clean_product_ingredient,
    save_product_reference_images,
    split_storyboard_grid,
)
from src.prompts import (
    COMMERCIAL_DIRECTOR_SYSTEM_PROMPT,
    build_offline_demo_blueprint,
    build_offline_demo_regenerated_hook,
)
from src.schemas import PersonaStyle, PlatformMode, TalentPresence, TalentSavedProfile
from src.srt_export import build_srt_from_blueprint
from src.talent_store import (
    delete_avatar_photo,
    get_saved_avatar_photo_path,
    load_preset_collection,
    load_talent_profile,
    save_avatar_photo,
    save_talent_profile,
)
from src.taxonomy_and_formats import POSITIVE_CLEAN_FRAME_SUFFIX


def test_text_only_talent_presets_and_legacy_migration(tmp_path: Path):
    prof_dir = tmp_path / "profile"
    col = load_preset_collection(prof_dir)
    assert len(col.presets) >= 4
    default_prof = load_talent_profile(prof_dir)
    assert default_prof.is_faceless is False
    assert default_prof.talent_presence == TalentPresence.AVATAR_MALE_ID
    assert default_prof.avatar_flow_tag == "@me"

    legacy_dir = tmp_path / "legacy_profile"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    (legacy_dir / "talent_presets.json").write_text(
        '{"active_preset_id":"avatar_pria_id","presets":[{"preset_id":"avatar_pria_id","talent_name":"Pria","talent_presence":"Pria","avatar_flow_tag":""}]}',
        encoding="utf-8",
    )
    migrated_col = load_preset_collection(legacy_dir)
    assert migrated_col.presets[0].avatar_flow_tag == "@me"

    prof = TalentSavedProfile(
        preset_id="hijab_preset",
        talent_name="Hijab Antusias",
        talent_presence=TalentPresence.AVATAR_HIJAB_ID,
        persona=PersonaStyle.ANTUSIAS,
        avatar_flow_tag="@hijab_saya",
        visual_notes="Pashmina krem kasual",
    )
    save_talent_profile(prof, prof_dir)
    active = load_talent_profile(prof_dir)
    assert active.talent_name == "Hijab Antusias"
    assert active.avatar_flow_tag == "@hijab_saya"
    assert active.is_faceless is False

    migrated = TalentSavedProfile.model_validate({"talent_name": "Old", "is_faceless": True})
    assert migrated.talent_presence == TalentPresence.FACELESS_BROLL
    migrated_male = TalentSavedProfile.model_validate({"talent_name": "OldMale", "talent_presence": "Pria"})
    assert migrated_male.talent_presence == TalentPresence.AVATAR_MALE_ID


def test_smart_shopee_screenshot_cropper():
    tall_buf = io.BytesIO()
    Image.new("RGB", (540, 1200), (240, 240, 240)).save(tall_buf, format="PNG")
    cropped_bytes, was_cropped = prepare_clean_product_ingredient(tall_buf.getvalue())
    assert was_cropped is True
    with Image.open(io.BytesIO(cropped_bytes)) as out_im:
        assert out_im.height < 1200

    portrait_buf = io.BytesIO()
    Image.new("RGB", (720, 1280), (200, 210, 220)).save(portrait_buf, format="PNG")
    _, portrait_cropped = prepare_clean_product_ingredient(portrait_buf.getvalue())
    assert portrait_cropped is False


def test_anti_hallucination_product_leg_lock_and_indonesian_avatar_lock():
    avatar_prof = TalentSavedProfile(
        talent_presence=TalentPresence.AVATAR_MALE_ID,
        avatar_flow_tag="",
        visual_notes="Kaos polos hitam rapi",
    )
    raw = build_offline_demo_blueprint(avatar_prof, scene_structure="6_scene")
    raw.scenes[0].flow_prompt_en = (
        "A Caucasian man walks toward the table, picks up a red bottle with a black cap, "
        "opens the door and is unfolding the beige TrailTop chair on the bright green grass while "
        "smiling broadly into the camera in dramatic cinematic lighting with many intricate details "
        "and long background explanations that exceed thirty words easily."
    )
    raw.scenes[1].flow_prompt_en = (
        "Use @ProductAuthority red bottle with black cap and printed logo as @me Indonesian male presenter in morning light."
    )
    raw.scenes[2].flow_prompt_en = (
        "Wide pull-back shot as @me sits down on beige chair with tan legs."
    )

    enforced = enforce_commercial_mechanisms(
        raw,
        is_faceless=False,
        platform_mode=PlatformMode.SHOPEE,
        profile=avatar_prof,
    )
    enforced_twice = enforce_commercial_mechanisms(
        enforced,
        is_faceless=False,
        platform_mode=PlatformMode.SHOPEE,
        profile=avatar_prof,
    )

    assert enforced_twice == enforced

    s2e = enforced_twice.flow_setup.start_to_end_prompt_en
    assert "@ProductAuthority" in s2e
    assert POSITIVE_CLEAN_FRAME_SUFFIX in s2e
    assert s2e.count(POSITIVE_CLEAN_FRAME_SUFFIX) == 1
    assert detect_flow_prompt_hallucination_risks(s2e) == []

    assert enforced_twice.flow_setup.storyboard_grid_layout == "3x2"
    grid_p = enforced_twice.flow_setup.storyboard_grid_prompt_en
    assert "3x2" in grid_p
    assert "@ProductAuthority" in grid_p
    assert " @me " in grid_p
    assert POSITIVE_CLEAN_FRAME_SUFFIX in grid_p

    for s in enforced_twice.scenes:
        kp = s.keyframe_image_prompt_en
        assert "@ProductAuthority" in kp
        assert " @me " in kp
        assert "(@me)" not in kp
        assert POSITIVE_CLEAN_FRAME_SUFFIX in kp
        assert detect_flow_prompt_hallucination_risks(kp) == []

        p = s.flow_prompt_en
        low = p.lower()
        assert count_words(p) <= 45
        assert detect_flow_prompt_hallucination_risks(p) == []
        assert "[" not in p and "]" not in p
        assert '"' not in p
        assert "@ProductAuthority" in p
        assert " @me " in p
        assert "(@me)" not in p
        assert "indonesian" in low
        assert "caucasian" not in low
        for bad in ("walks toward", "picks up", "opens the door", "unfolding", "red bottle", "black cap", "printed logo", "tan legs"):
            assert bad not in low
        assert p.endswith(POSITIVE_CLEAN_FRAME_SUFFIX)
        assert p.count(POSITIVE_CLEAN_FRAME_SUFFIX) == 1

    traits_prof = TalentSavedProfile(
        talent_presence=TalentPresence.AVATAR_MALE_ID,
        avatar_flow_tag="@me, berkacamata, kaos hitam",
    )
    raw_traits = build_offline_demo_blueprint(traits_prof, scene_structure="6_scene")
    enforced_traits = enforce_commercial_mechanisms(
        raw_traits,
        is_faceless=False,
        platform_mode=PlatformMode.SHOPEE,
        profile=traits_prof,
    )
    assert enforce_commercial_mechanisms(
        enforced_traits, is_faceless=False, platform_mode=PlatformMode.SHOPEE, profile=traits_prof
    ) == enforced_traits
    for s in enforced_traits.scenes:
        p = s.flow_prompt_en
        assert "@ProductAuthority" in p
        assert " @me " in p
        assert "berkacamata, kaos hitam" in p
        assert detect_flow_prompt_hallucination_risks(p) == []


def test_enforces_visual_bible_specific_flow_actions_and_platform_terms():
    assert "DILARANG memvisualisasikan produk yang sedang dipromosikan dalam keadaan rusak" in COMMERCIAL_DIRECTOR_SYSTEM_PROMPT

    raw = build_offline_demo_blueprint(TalentSavedProfile(), scene_structure="6_scene")
    raw.scenes[0].flow_action = "WrongAction"
    raw.scenes[1].flow_action = "Extend"
    raw.scenes[1].flow_prompt_en = '[Visual Bible: Studio] Slow push-in shot with @ProductAuthority.'
    raw.scenes[2].flow_action = "Save frame -> Start frame"
    raw.scenes[2].flow_prompt_en = "Macro close-up shot focusing on material."
    raw.scenes[5].vo_script_id = "Detail lengkapnya ada di komentar, langsung cek Keranjang Kuning ya!"

    enforced = enforce_commercial_mechanisms(
        raw,
        is_faceless=True,
        platform_mode=PlatformMode.SHOPEE,
    )
    assert enforced.flow_setup.aspect_ratio == "9:16"
    assert enforced.scenes[0].flow_action == "New Scene"
    # Model-specific 'Extend' is gone: each scene is its own generation by default
    assert enforced.scenes[1].flow_action == "New Scene"
    assert enforced.scenes[2].flow_action == "Save frame -> Start frame"
    assert "Keranjang Oranye" in enforced.scenes[5].vo_script_id
    assert [s.elements for s in enforced.scenes] == [
        ["hook"], ["pain"], ["detail"], ["solusi"], ["before_after"], ["cta"]
    ]

    for s in enforced.scenes:
        assert "jump to" not in s.flow_action.lower()
        assert "@ProductAuthority" in s.flow_prompt_en
        assert detect_flow_prompt_hallucination_risks(s.flow_prompt_en) == []
        assert "[" not in s.flow_prompt_en and "]" not in s.flow_prompt_en
        assert '"' not in s.flow_prompt_en
        assert s.flow_prompt_en.endswith(POSITIVE_CLEAN_FRAME_SUFFIX)
        assert 3 <= s.duration_sec <= 15
        assert count_words(s.vo_script_id) <= round(s.duration_sec * 2.3)


def test_srt_builder_and_persistent_hook_history(tmp_path: Path):
    bp = enforce_commercial_mechanisms(build_offline_demo_blueprint(TalentSavedProfile(), scene_structure="6_scene"))
    srt_text = build_srt_from_blueprint(bp, max_words_per_cue=4)
    assert "00:00:00,000 -->" in srt_text
    assert "1\n" in srt_text

    proj_dir = tmp_path / "projects"
    hooks1 = append_product_hook("TrailTop Kursi Lipat Outdoor 150kg", "Hook pertama unik", proj_dir)
    hooks2 = append_product_hook("TrailTop Kursi Lipat Outdoor Promo", "Hook kedua berbeda", proj_dir)
    assert len(hooks1) == 1
    assert len(hooks2) == 2
    loaded = load_product_hooks("TrailTop Kursi Lipat Outdoor", proj_dir)
    assert "Hook pertama unik" in loaded and "Hook kedua berbeda" in loaded
    assert list_saved_blueprints(proj_dir) == []


def test_regenerate_hook_changes_scene_1_and_updates_full_vo():
    bp = enforce_commercial_mechanisms(
        build_offline_demo_blueprint(TalentSavedProfile(), scene_structure="6_scene", variation_index=0)
    )
    old_hook = bp.scenes[0].vo_script_id
    regen_payload = build_offline_demo_regenerated_hook(bp, variation_index=1)
    updated = apply_regenerated_hook(bp, regen_payload, is_faceless=True)

    assert updated.scenes[0].vo_script_id != old_hook
    assert updated.scenes[0].flow_action == "New Scene"
    assert updated.scenes[0].vo_script_id in updated.capcut_finishing.full_vo_script_id
    assert old_hook not in updated.capcut_finishing.full_vo_script_id


def test_split_storyboard_grid_and_zip_export():
    assert parse_grid_layout("3x2") == (3, 2)
    assert parse_grid_layout("invalid") == (2, 2)

    grid_img = Image.new("RGB", (400, 400))
    colors = [
        ((220, 40, 40), (0, 0, 200, 200)),
        ((40, 200, 40), (200, 0, 400, 200)),
        ((40, 40, 220), (0, 200, 200, 400)),
        ((220, 200, 40), (200, 200, 400, 400)),
    ]
    for col, box in colors:
        grid_img.paste(Image.new("RGB", (200, 200), col), box[:2])

    buf = io.BytesIO()
    grid_img.save(buf, format="PNG")
    frames = split_storyboard_grid(buf.getvalue(), cols=2, rows=2, trim_margin_pct=0.02)
    assert len(frames) == 4

    centers = []
    for f_bytes in frames:
        with Image.open(io.BytesIO(f_bytes)) as im:
            centers.append(im.getpixel((im.width // 2, im.height // 2)))
    assert centers[0][0] > 180 and centers[0][1] < 80
    assert centers[1][1] > 170 and centers[1][0] < 80
    assert centers[2][2] > 180 and centers[2][0] < 80

    zip_bytes = build_frames_zip(frames, prefix="keyframe")
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        assert zf.namelist() == [
            "keyframe_1.jpg",
            "keyframe_2.jpg",
            "keyframe_3.jpg",
            "keyframe_4.jpg",
        ]


def test_affiliate_video_director_pro_skill_and_system_prompt():
    pro_root = Path(".agents/skills/affiliate-video-director-pro")
    pro_md = pro_root / "SKILL.md"
    assert pro_md.exists()
    pro_text = pro_md.read_text(encoding="utf-8")
    assert pro_text.startswith("---\nname: affiliate-video-director-pro\n")

    for ref_name in (
        "formats-hooks-cta.md",
        "policy-antiban.md",
        "veo-flow-production.md",
        "qc-scorecard.md",
    ):
        ref_p = pro_root / "references" / ref_name
        assert ref_p.is_file() and len(ref_p.read_text(encoding="utf-8").strip()) > 200

    assert "Affiliate Video Director Pro" in COMMERCIAL_DIRECTOR_SYSTEM_PROMPT
    assert "maksimal 15 detik" in COMMERCIAL_DIRECTOR_SYSTEM_PROMPT
    for model_name in ("Omni", "Veo", "Nano Banana"):
        assert model_name not in COMMERCIAL_DIRECTOR_SYSTEM_PROMPT
    assert "Claim Ledger" in COMMERCIAL_DIRECTOR_SYSTEM_PROMPT
    assert POSITIVE_CLEAN_FRAME_SUFFIX in COMMERCIAL_DIRECTOR_SYSTEM_PROMPT


def test_avatar_photo_persistence_and_talking_voice_prompt(tmp_path: Path):
    assert (
        normalize_indonesian_speech_orthography("yg bgt tdk dgn utk krn tp")
        == "yang banget tidak dengan untuk karena tapi"
    )

    prof_dir = tmp_path / "profile"
    assert get_saved_avatar_photo_path(prof_dir) is None

    png_buf = io.BytesIO()
    Image.new("RGB", (320, 480), (210, 180, 150)).save(png_buf, format="PNG")
    saved_path = save_avatar_photo(png_buf.getvalue(), prof_dir)
    assert saved_path.is_file()
    assert get_saved_avatar_photo_path(prof_dir) == saved_path

    prof = TalentSavedProfile()
    bp = enforce_commercial_mechanisms(
        build_offline_demo_blueprint(prof, scene_structure="6_scene", variation_index=0),
        is_faceless=False,
        profile=prof,
    )
    for sc in bp.scenes:
        vp = sc.flow_voice_prompt_en
        assert vp.count("@ProductAuthority") == 1
        if sc.elements == ["before_after"] and bp.product_analysis.is_sensitive_category:
            # Sensitive categories: before-after is a situation contrast on hands & tabletop only, no face
            assert "@me" not in vp and "tabletop only" in vp
            continue
        assert vp.count("@me") == 1
        assert " @me " in vp
        assert "says in natural casual indonesian" in vp.lower()
        assert sc.vo_script_id in vp
        assert "[" not in vp and "]" not in vp and '"' not in vp
        assert vp.endswith(POSITIVE_CLEAN_FRAME_SUFFIX)
        assert vp.count(POSITIVE_CLEAN_FRAME_SUFFIX) == 1

    regen_payload = build_offline_demo_regenerated_hook(bp, variation_index=2)
    updated = apply_regenerated_hook(bp, regen_payload, is_faceless=False, profile=prof)
    assert updated.scenes[0].vo_script_id in updated.scenes[0].flow_voice_prompt_en

    scene_prompts = compose_scene_prompts(bp, profile=prof, include_voice=True)
    assert len(scene_prompts) == 6
    for sp in scene_prompts:
        prompt = sp["prompt_en"]
        assert f"{sp['duration_sec']}-second" in prompt
        assert 3 <= sp["duration_sec"] <= 15
        assert "before-and-after" not in prompt.lower()
        assert " @me " in prompt or sp["elements"] == ["before_after"]
        assert "says in natural casual indonesian" in prompt.lower()
        assert "[" not in prompt and "]" not in prompt and '"' not in prompt
        assert sp["flow_steps_id"], "every scene must come with Google Flow steps"

    delete_avatar_photo(prof_dir)
    assert get_saved_avatar_photo_path(prof_dir) is None


def test_commercial_story_pillars_cover_all_pillars():
    prof = TalentSavedProfile()
    for structure in ("6_scene", "4_scene", "3_scene"):
        bp = enforce_commercial_mechanisms(
            build_offline_demo_blueprint(prof, scene_structure=structure, variation_index=0),
            is_faceless=False,
            profile=prof,
        )
        pillars = audit_commercial_story_pillars(bp)
        assert all(pillars.values()), f"Structure {structure} missing pillar: {pillars}"
        covered = [e for s in bp.scenes for e in s.elements]
        assert covered == ["hook", "pain", "detail", "solusi", "before_after", "cta"]
        assert all(3 <= s.duration_sec <= 15 for s in bp.scenes)
        if structure != "6_scene":
            # Blended scenes time each element explicitly inside the single <=15 s prompt
            assert any(len(s.elements) == 2 for s in bp.scenes)
            blended = next(s for s in bp.scenes if len(s.elements) == 2)
            assert "-0s" not in blended.flow_voice_prompt_en
            assert "(0-" in blended.flow_voice_prompt_en and ", then " in blended.flow_voice_prompt_en


def test_clean_multi_reference_export(tmp_path: Path):
    def _make_angle(rgb_color: tuple[int, int, int], size: tuple[int, int] = (400, 500)) -> bytes:
        b = io.BytesIO()
        Image.new("RGB", size, rgb_color).save(b, format="PNG")
        return b.getvalue()

    saved_paths, _, _ = save_product_reference_images(
        [
            _make_angle((200, 80, 80)),
            _make_angle((80, 200, 80)),
            _make_angle((80, 80, 200)),
        ],
        output_dir=tmp_path / "input",
    )
    assert len(saved_paths) == 3
    assert saved_paths[0].name == "ProductAuthority.jpg"
    assert saved_paths[1].name == "ProductAuthority_angle_2.jpg"


def test_outdoor_chair_gets_medium_shot_physical_blocking_and_outdoor_ambience() -> None:
    profile = TalentSavedProfile()
    bp = build_offline_demo_blueprint(
        profile=profile,
        scene_structure="6_scene",
        extra_note="Kursi Lipat Outdoor Seekday Premium",
        platform_mode=PlatformMode.SHOPEE,
    )
    dup_claim = "Rangka baja kokoh menahan beban 150 kg."
    scenes = list(bp.scenes)
    scenes[0] = scenes[0].model_copy(
        update={"vo_script_id": "Sebelum beli kursi teras, cek rangka penopangnya dulu."}
    )
    scenes[2] = scenes[2].model_copy(update={"vo_script_id": f"Ini Seekday. {dup_claim}"})
    scenes[5] = scenes[5].model_copy(update={"vo_script_id": f"{dup_claim} Cek detailnya di Keranjang Oranye."})
    chair_bp = bp.model_copy(update={"scenes": scenes})

    fixed = enforce_commercial_mechanisms(chair_bp, platform_mode=PlatformMode.SHOPEE, profile=profile)
    prompts = compose_scene_prompts(fixed, profile=profile)
    by_elem = {sp["elements"][0]: sp["prompt_en"] for sp in prompts}

    assert "medium shot" in by_elem["detail"].lower()
    assert "sits comfortably on @ProductAuthority" in by_elem["detail"]
    for sp in prompts:
        low = sp["prompt_en"].lower()
        assert "subtle natural outdoor breeze ambience" in low
        assert "before-and-after" not in low
        assert sp["prompt_en"].count("@me") == 1
        assert sp["prompt_en"].count("@ProductAuthority") == 1
        assert detect_flow_prompt_hallucination_risks(sp["prompt_en"]) == []
    assert "Keranjang Oranye" in by_elem["cta"]
    assert fixed.capcut_finishing.full_vo_script_id.count("150 kg") == 1


def test_speech_orthography_units_pacing_and_override_vo() -> None:
    assert (
        normalize_indonesian_speech_orthography("Kuat 150kg, isi 30ml dengan 5% Niacinamide")
        == "Kuat 150 kg, isi 30 ml dengan 5 persen Niacinamide"
    )
    wc, secs, status = estimate_spoken_duration_sec(" ".join(["kata"] * 32))
    assert wc == 32
    assert 13.0 <= secs <= 14.5
    assert status == "pas"

    assert estimate_spoken_duration_sec(" ".join(["kata"] * 39))[2] == "terlalu_panjang"

    # Flow reference tags never leak into spoken VO
    assert normalize_indonesian_speech_orthography("Sesuai foto @ProductAuthority asli") == "Sesuai foto asli"


def test_resolve_default_tts_settings_matches_avatar_and_persona() -> None:
    from src.voiceover import resolve_default_tts_settings

    male_antusias = TalentSavedProfile(
        talent_presence=TalentPresence.AVATAR_MALE_ID,
        persona=PersonaStyle.ANTUSIAS,
    )
    assert resolve_default_tts_settings(male_antusias) == ("id-ID-ArdiNeural", "+10%")

    hijab_elegan = TalentSavedProfile(
        talent_presence=TalentPresence.AVATAR_HIJAB_ID,
        persona=PersonaStyle.ELEGAN,
    )
    assert resolve_default_tts_settings(hijab_elegan) == ("id-ID-GadisNeural", "+0%")


def test_google_flow_6_part_formula_order_and_separate_audio_sentence() -> None:
    prof = TalentSavedProfile()
    bp = enforce_commercial_mechanisms(
        build_offline_demo_blueprint(prof, scene_structure="6_scene"),
        profile=prof,
    )
    for prompt in (sp["prompt_en"] for sp in compose_scene_prompts(bp, profile=prof)):
        low = prompt.lower()
        idx_subj_action = low.index("featuring ")
        idx_prod = low.index("@productauthority")
        idx_setting = low.index("set in ")
        idx_camera = low.index("9:16 vertical")
        idx_style = low.index("photorealistic ugc smartphone style.")
        idx_audio = low.index("audio:")

        assert idx_subj_action < idx_prod < idx_setting < idx_camera < idx_style < idx_audio
        assert prompt.endswith(POSITIVE_CLEAN_FRAME_SUFFIX)
        assert prompt.count(POSITIVE_CLEAN_FRAME_SUFFIX) == 1
        assert detect_flow_prompt_hallucination_risks(prompt) == []
