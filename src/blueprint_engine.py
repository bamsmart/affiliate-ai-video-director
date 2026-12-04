"""Core Director Engine: per-scene Google Flow prompts (Hook, Pain, Detail, Solusi, Before-After, CTA; each <=15 s), 15-Category Blocking, Audio Strategy, & Variation."""

from __future__ import annotations

import re
from typing import Any

from src.compliance import normalize_hashtags_in_caption, normalize_platform_terms
from src.knowledge_enricher import reconcile_blueprint_claim_ledger
from src.schemas import (
    AudioStrategy,
    BlueprintResponse,
    FlowScene,
    PlatformMode,
    PromoData,
    RegeneratedHookPayload,
    TalentPresence,
    TalentSavedProfile,
    UGCFormat,
    VideoGoal,
)
from src.taxonomy_and_formats import (
    FORMAT_CATALOG,
    POSITIVE_CLEAN_FRAME_SUFFIX,
    SCENE_ELEMENT_ORDER,
    SCENE_ELEMENTS,
    WORDS_PER_SEC_TARGET,
    CategorySpec,
    SceneStructureSpec,
    build_hybrid_real_clips,
    build_three_hook_variants,
    calibrate_scene_duration,
    classify_product_taxonomy,
    default_scene_duration,
    load_shot_library,
    max_words_for_duration,
    normalize_scene_elements,
    resolve_scene_structure,
    rewrite_negative_to_positive_prompt,
    scene_role_label,
    select_data_backed_cta,
    select_variation_recipe,
    structure_for_scene_count,
    trim_vo_to_word_budget,
)

MAX_CORE_PROMPT_WORDS = 36

_PRODUCT_REDESCRIPTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "product-part-redescription",
        re.compile(
            r"\b(?:red|blue|green|black|white|beige|khaki|tan|brown|silver|gold|frosted|matte|amber|clear|transparent)\s+"
            r"(?:bottle|chair|cap|legs?|frame|label|logo|fabric|canvas|glass|box|packaging|tube|zipper|pocket|handle|headrest|dropper)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "material-part-redescription",
        re.compile(
            r"\b(?:steel|metal|alumin(?:i)?um|plastic|tubular|rubber)\s+"
            r"(?:legs?|frame|cap|feet|posts?|bulb|collar)\b",
            re.IGNORECASE,
        ),
    ),
    ("structural-redescription", re.compile(r"\b(?:x-frame|foam\s+headrest)\b", re.IGNORECASE)),
    ("text-logo-redescription", re.compile(r"\bprinted\s+(?:logo|label|text|wordmark)\b", re.IGNORECASE)),
]

# T12: Risk-aware deformation patterns (low-risk micro-actions like tap, tilt, sit slowly, drop onto hand are SAFE!)
_HIGH_RISK_DEFORMATION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "high-risk-travel-verb",
        re.compile(
            r"\b(?:walks?\s+toward|walking\s+toward|picks?\s+up|picking\s+up|"
            r"opens?\s+the\s+door|opening\s+the\s+door|unpacks?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "deformation-verb",
        re.compile(
            r"\b(?:folds?|folding|unfolds?|unfolding|collaps(?:es?|ing|ed)|"
            r"assembl(?:es?|ing)|disassembl(?:es?|ing)|morph(?:s|ing))\b",
            re.IGNORECASE,
        ),
    ),
]

_WESTERN_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(blonde-haired|blue-eyed)\b", re.IGNORECASE), "dark-haired Indonesian"),
    (
        re.compile(
            r"\b(caucasian|western|european)\s+(man|woman|creator|person|talent|model|presenter|features)\b",
            re.IGNORECASE,
        ),
        r"Indonesian \2",
    ),
    (re.compile(r"\b(caucasian|western|european)\b", re.IGNORECASE), "Indonesian"),
]

_BRACKET_PREFIX_RE = re.compile(
    r"\[\s*(?:Visual Bible|STRICT PRODUCT LOCK[^:\]]*|INDONESIAN AVATAR LOCK|SUBJECT LOCK)\s*:?\s*",
    re.IGNORECASE,
)


_MODEL_NAME_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(?:gemini\s+)?omni(?:\s+flash)?(?:\s+\d+(?:\.\d+)?)?\b", re.IGNORECASE),
    re.compile(r"\bveo[\s_-]*\d+(?:[._]\d+)?(?:[\s_-]*(?:fast|quality|lite))?\b", re.IGNORECASE),
    re.compile(r"\bnano\s+banana(?:\s+pro)?\b", re.IGNORECASE),
    re.compile(r"\bomni_\d+_\d+\b", re.IGNORECASE),
]


def scrub_model_mentions(text: str) -> str:
    """Replace video/image model names with the neutral 'Google Flow' so outputs never depend on a model choice."""
    out = text or ""
    for pat in _MODEL_NAME_PATTERNS:
        out = pat.sub("Google Flow", out)
    out = re.sub(r"(?:Google\s+Flow)(?:\s*(?:/|,|&|dan|atau)?\s*Google\s+Flow)+", "Google Flow", out)
    out = re.sub(r"\b(?:di\s+)?Google\s+Flow\s+\(Google\s+Flow\)", "Google Flow", out)
    return out


def count_words(text: str) -> int:
    """Count words (including @mentions) in a script or Flow prompt."""
    tokens = [t for t in re.split(r"\s+", (text or "").strip()) if re.search(r"\w", t)]
    return len(tokens)


def _trim_headline_words(text: str, max_words: int = 6) -> str:
    words = [w for w in (text or "").strip().split() if w]
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words])


def detect_flow_prompt_hallucination_risks(text: str) -> list[str]:
    """Inspect a Google Flow prompt for physical re-descriptions and high-risk deformation verbs."""
    found: list[str] = []
    for label, pattern in (*_PRODUCT_REDESCRIPTION_PATTERNS, *_HIGH_RISK_DEFORMATION_PATTERNS):
        if pattern.search(text or ""):
            found.append(label)
    return found


def sanitize_product_deformation_terms(prompt_en: str) -> str:
    """Strip brackets, double quotes, minor/medical tokens, 'Jump to', and Western descriptors."""
    out = (prompt_en or "").replace('"', "")
    out = _BRACKET_PREFIX_RE.sub("", out)
    out = out.replace("[", "").replace("]", "")

    for pattern, repl in _WESTERN_REPLACEMENTS:
        out = pattern.sub(repl, out)

    # Remove banned avatar effect / minor phrases
    out = re.sub(r"\bbefore[- ]and[- ]after\s+relief\b", "calm everyday comfort", out, flags=re.IGNORECASE)
    out = re.sub(
        r"(?<!zero\s)(?<!no\s)(?<!without\s)\b(?:ai\s+child|little\s+boy|little\s+girl|toddler|kid\s+model|baby\s+actor)\b",
        "adult Indonesian hands",
        out,
        flags=re.IGNORECASE,
    )

    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r",\s*,+", ", ", out)
    out = re.sub(r"\.\s*\.+", ".", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    return out.strip()


def _parse_avatar_handle_and_traits(raw_tag: str) -> tuple[str, str]:
    """Extract standalone Google Flow handle (default `@me`) and optional safe traits."""
    raw = (raw_tag or "").strip()
    if not raw:
        return "@me", ""
    # Strip minor/doctor persona tokens from traits proactively
    raw = re.sub(
        r"\b(?:dokter|apoteker|dermatolog|doctor|pharmacist|anak|bocah|balita|child|kid|toddler|minor)\b",
        "",
        raw,
        flags=re.IGNORECASE,
    )
    m = re.search(r"@[A-Za-z0-9_]+", raw)
    if m:
        handle = m.group(0)
        remainder = (raw[: m.start()] + " " + raw[m.end() :]).strip()
        remainder = re.sub(r"^[,;\s]+|[,;\s]+$", "", remainder)
        remainder = re.sub(r"\s+", " ", remainder)
        clipped = " ".join(remainder.split()[:4])
        return handle, clipped
    return "@me", " ".join(raw.split()[:4])


def _bind_avatar_handle_in_segment(segment: str, handle: str) -> str:
    """Replace generic creator/talent nouns with standalone space-bounded `handle`."""
    out = segment
    out = re.sub(
        r"\b(?:the\s+)?(?:creator|talent)'s\b",
        f"{handle}'s",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"\b(?:a|an|the)\s+(?:(?:young|casual|authentic|native)\s+)*(?:indonesian\s+)?(?:(?:male|female)\s+)?(?:creator|talent|presenter|reviewer)\b",
        f"{handle} Indonesian presenter",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"\b(?:creator|talent)\s+(stands|sits|holds|points|shows|lifts|presses|touches|rests|gestures)\b",
        rf"{handle} \1",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(rf"\(\s*{re.escape(handle)}\s*\)", f" {handle} ", out)
    out = re.sub(r"\(\s*@ProductAuthority\s*\)", " @ProductAuthority ", out, flags=re.IGNORECASE)
    out = re.sub(r"[ \t]{2,}", " ", out).strip()
    return out


def build_avatar_identity_lock_en(
    profile: TalentSavedProfile | None,
    is_faceless: bool,
    outfit_override: str = "",
    taxonomy_id: str = "umum",
) -> str:
    """Return a concise Indonesian avatar or adult-hands phrase for Flow prompts."""
    if taxonomy_id in ("mainan", "bayi") and is_faceless:
        return "adult Indonesian hands only, zero children in frame"
    if is_faceless:
        return "natural adult Indonesian hands only"

    presence = profile.talent_presence if profile else TalentPresence.AVATAR_MALE_ID
    handle, extra_traits = _parse_avatar_handle_and_traits(
        profile.avatar_flow_tag if profile else "@me"
    )
    if presence == TalentPresence.AVATAR_HIJAB_ID:
        base = f"{handle} Indonesian hijab presenter"
    elif presence == TalentPresence.AVATAR_FEMALE_ID:
        base = f"{handle} Indonesian female presenter"
    else:
        base = f"{handle} Indonesian male presenter"

    notes = (profile.visual_notes.strip() if profile and profile.visual_notes.strip() else outfit_override).strip()
    parts = [base]
    if extra_traits:
        parts.append(extra_traits)
    if notes and len(notes.split()) <= 5 and not extra_traits:
        parts.append(f"in {notes}")
    if taxonomy_id in ("mainan", "bayi"):
        parts.append("adult presenter only with zero children in frame")
    return ", ".join(parts)


def _strip_existing_suffix_and_audio(text: str) -> str:
    cleaned = re.sub(
        r"\s*(?:No text overlays,\s*no additional logos,\s*no readable screens\.?|Clean unbranded background,\s*plain surfaces,\s*blank screens\.?)\s*$",
        "",
        text or "",
        flags=re.IGNORECASE,
    ).strip()
    cleaned = re.sub(r"\s*Audio:\s*.*$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()
    return cleaned.rstrip(" .")


def _extract_camera_directive(text: str, flow_action: str, shot_camera: str = "") -> str:
    if shot_camera:
        return shot_camera[0].upper() + shot_camera[1:]
    low = (text or "").lower()
    if "macro" in low or "extreme close-up" in low:
        return "Locked-off macro close-up with shallow depth of field"
    if "top-down" in low or "overhead" in low:
        return "Overhead top-down smartphone shot"
    if "dolly" in low:
        return "Smooth continuous dolly-in shot"
    if "tracking" in low or "pan" in low:
        return "Slow lateral tracking shot"
    if "pull-back" in low or "wide" in low:
        return "Gentle pull-back medium shot"
    if "first and last" in low or flow_action == "First + Last Frame":
        return "Locked-off static camera transition using first and last frame"
    if flow_action == "Extend":
        return "Gentle push-in smartphone shot"
    return "Handheld smartphone shot with subtle natural sway"


def _extract_lighting_cue(text: str, visual_bible_en: str, recipe_light: str = "") -> str:
    if recipe_light:
        return recipe_light
    combined = f"{text} {visual_bible_en}".lower()
    if "afternoon" in combined or "golden" in combined or "outdoor" in combined:
        return "warm afternoon outdoor daylight"
    if "morning" in combined or "window" in combined:
        return "soft morning window daylight"
    if "midday" in combined:
        return "bright diffused midday indoor daylight"
    return "clean natural side window light"


def _resolve_grid_layout(scene_count: int) -> str:
    if scene_count >= 7:
        return "3x3"
    if scene_count >= 5:
        return "3x2"
    return "2x2"


def _compose_minimalist_flow_prompt(
    prompt_en: str,
    visual_bible_en: str,
    flow_action: str,
    avatar_handle: str,
    avatar_lock_en: str,
    is_faceless: bool,
    shot_camera: str = "",
    recipe_light: str = "",
) -> str:
    """Enforce concise anti-halu visual Flow prompt ending with positive clean-frame description (T19)."""
    sanitized = sanitize_product_deformation_terms(prompt_en)
    core_body = _strip_existing_suffix_and_audio(sanitized)
    if not is_faceless:
        core_body = _bind_avatar_handle_in_segment(core_body, avatar_handle)
    else:
        core_body = re.sub(r"\(\s*@ProductAuthority\s*\)", " @ProductAuthority ", core_body, flags=re.IGNORECASE)

    low_core = core_body.lower()
    has_product_tag = bool(re.search(r"(?:^|(?<=\s))@ProductAuthority(?=$|[\s.,;:!?])", core_body))
    has_avatar_tag = is_faceless or (
        bool(re.search(rf"(?:^|(?<=\s)){re.escape(avatar_handle)}(?=$|[\s'.,;:!?])", core_body))
        and "indonesian" in low_core
    )
    has_extend_lead = (
        flow_action != "Extend"
        or low_core.startswith("seamless continuation from the previous frame")
    )
    risks = detect_flow_prompt_hallucination_risks(core_body)
    has_negative_words = bool(re.search(r"\b(?:no|don't)\b", low_core))

    if (
        has_product_tag
        and has_avatar_tag
        and has_extend_lead
        and not risks
        and not has_negative_words
        and count_words(core_body) <= MAX_CORE_PROMPT_WORDS
    ):
        return rewrite_negative_to_positive_prompt(f"{core_body}. {POSITIVE_CLEAN_FRAME_SUFFIX}")

    cam_cue = _extract_camera_directive(core_body, flow_action, shot_camera=shot_camera)
    light_cue = _extract_lighting_cue(core_body, visual_bible_en, recipe_light=recipe_light)
    avatar_part = f" with {avatar_lock_en}" if not is_faceless else f" with {avatar_lock_en}"

    if flow_action == "Extend":
        condensed_core = (
            f"Seamless continuation from the previous frame, {cam_cue[0].lower()}{cam_cue[1:]}. "
            f"Keep @ProductAuthority{avatar_part}, {light_cue}"
        )
    elif flow_action == "First + Last Frame":
        condensed_core = (
            f"Locked-off static camera transition using first and last frame with @ProductAuthority{avatar_part}, {light_cue}"
        )
    else:
        condensed_core = f"Use @ProductAuthority{avatar_part}. {cam_cue}, {light_cue}"

    condensed_core = re.sub(r"[ \t]{2,}", " ", condensed_core).strip(" .")
    return rewrite_negative_to_positive_prompt(f"{condensed_core}. {POSITIVE_CLEAN_FRAME_SUFFIX}")


def _normalize_start_to_end_prompt(raw_prompt: str, is_faceless: bool, avatar_lock_en: str) -> str:
    cleaned = _strip_existing_suffix_and_audio(sanitize_product_deformation_terms(raw_prompt))
    if (
        "@ProductAuthority" in cleaned
        and not detect_flow_prompt_hallucination_risks(cleaned)
        and not re.search(r"\b(?:no|don't)\b", cleaned, flags=re.IGNORECASE)
        and count_words(cleaned) <= MAX_CORE_PROMPT_WORDS
    ):
        return rewrite_negative_to_positive_prompt(f"{cleaned}. {POSITIVE_CLEAN_FRAME_SUFFIX}")

    subject_part = "@ProductAuthority" if is_faceless else f"@ProductAuthority with {avatar_lock_en}"
    return (
        f"Locked-off static camera transition using first and last frame with {subject_part}. "
        f"Smooth ambient daylight shift. {POSITIVE_CLEAN_FRAME_SUFFIX}"
    )


def _normalize_storyboard_grid_prompt(
    raw_prompt: str,
    layout: str,
    is_faceless: bool,
    avatar_handle: str,
    avatar_lock_en: str,
    visual_bible_en: str,
) -> str:
    """Enforce clean Contact Sheet Grid image prompt tagging @ProductAuthority (& @me)."""
    sanitized = sanitize_product_deformation_terms(raw_prompt)
    core_body = _strip_existing_suffix_and_audio(sanitized)
    if not is_faceless:
        core_body = _bind_avatar_handle_in_segment(core_body, avatar_handle)

    light_cue = _extract_lighting_cue(core_body, visual_bible_en)
    avatar_part = f" with {avatar_lock_en}"
    return (
        f"Clean {layout} vertical storyboard contact sheet grid of 9:16 panels. "
        f"Use @ProductAuthority{avatar_part}, uniform framing and {light_cue} across all panels. "
        f"{POSITIVE_CLEAN_FRAME_SUFFIX}"
    )


def _normalize_keyframe_image_prompt(
    raw_prompt: str,
    flow_prompt_en: str,
    scene_idx: int,
    role: str,
    is_faceless: bool,
    avatar_handle: str,
    avatar_lock_en: str,
    visual_bible_en: str,
) -> str:
    """Enforce concise 9:16 keyframe image prompt anchored to @ProductAuthority."""
    light_cue = _extract_lighting_cue(flow_prompt_en, visual_bible_en)
    avatar_part = f" with {avatar_lock_en}"
    role_low = (role or "").lower()
    flow_low = (flow_prompt_en or "").lower()

    if "before" in role_low or "sebelum" in role_low:
        return (
            "Two 9:16 keyframes of the same spot. First: a cluttered plain unbranded setup. "
            f"Last: the same spot neat with @ProductAuthority{avatar_part}, {light_cue}. "
            f"{POSITIVE_CLEAN_FRAME_SUFFIX}"
        )
    if scene_idx == 1:
        lead = "Photorealistic 9:16 Master Frame still"
    elif "macro" in flow_low or "spek" in role_low or "detail" in role_low:
        lead = "Photorealistic 9:16 macro keyframe from Master Frame"
    elif "cta" in role_low:
        lead = "Photorealistic 9:16 closing hero keyframe from Master Frame"
    else:
        lead = "Photorealistic 9:16 interaction keyframe from Master Frame"

    return f"{lead}. Use @ProductAuthority{avatar_part}, {light_cue}. {POSITIVE_CLEAN_FRAME_SUFFIX}"


def _normalize_flow_action(
    raw_action: str,
    scene_idx: int,
    elements: list[str] | None = None,
    risk_level: str = "low",
    is_hybrid_real: bool = False,
) -> str:
    """Pick how a scene is made in Google Flow. Every scene is its own generation (<=15 s), never 'Jump to'."""
    elems = elements or []
    if is_hybrid_real and ("hook" in elems or "solusi" in elems):
        return "Real Phone Clip"
    if scene_idx == 1:
        return "New Scene"
    if risk_level == "high":
        return "Real Phone Clip"
    if risk_level == "medium":
        return "First + Last Frame"

    low = (raw_action or "").strip().lower()
    if "real phone" in low:
        return "Real Phone Clip"
    if "first" in low and "last" in low:
        return "First + Last Frame"
    if "save frame" in low or "start frame" in low:
        return "Save frame -> Start frame"
    # Default: a separate generation with the same ingredients, assembled in CapCut.
    return "New Scene"


def build_scene_continuity_note(flow_action: str, scene_idx: int, uses_avatar: bool = False) -> str:
    """Indonesian how-to for making this scene in Google Flow, independent of any model."""
    ing = "@ProductAuthority" + (" + @me" if uses_avatar else "")
    if flow_action == "Real Phone Clip":
        return "Rekam langsung dengan kamera HP (9:16) di cahaya jendela alami sebagai bukti otentik, lalu susun di CapCut."
    if flow_action == "First + Last Frame":
        return (
            "Buat 2 gambar keyframe (awal & akhir) dari prompt keyframe di mode Gambar, "
            "lalu pakai Frames First + Last agar perubahan kondisi terkunci rapi."
        )
    if flow_action == "Save frame -> Start frame":
        return f"Pause Scene {scene_idx - 1} di frame terakhir -> Save frame -> jadikan Start frame scene ini (ingredient tetap {ing})."
    if scene_idx == 1:
        return f"Scene pembuka: generate terpisah dengan ingredient {ing}; produk terlihat di detik pertama."
    return f"Generate terpisah dengan ingredient yang sama ({ing}) supaya produk & talent konsisten, lalu susun berurutan di CapCut."


def build_scene_flow_steps(
    flow_action: str,
    duration_sec: int,
    uses_avatar: bool = False,
    scene_idx: int = 1,
) -> list[str]:
    """Ready-to-follow Google Flow steps for one scene (no model choice involved)."""
    ing = "`@ProductAuthority`" + (" + `@me`" if uses_avatar else "")
    dur = f"{duration_sec} detik (atau durasi terdekat yang tersedia, maks 15 detik)"
    if flow_action == "Real Phone Clip":
        return [
            f"Rekam dengan HP rasio 9:16 selama ±{duration_sec} detik sesuai arahan visual.",
            "Ucapkan VO dengan suara asli (atau isi VO saat editing di CapCut).",
            "Prompt di bawah opsional: pakai sebagai cutaway AI bila belum bisa merekam.",
        ]
    if flow_action == "First + Last Frame":
        return [
            "Mode Gambar: generate keyframe awal & akhir dari prompt keyframe scene ini.",
            f"Mode Video -> Frames (First + Last) -> rasio 9:16 -> durasi {dur}.",
            "Tempel prompt di bawah -> Generate (draft dulu, pilih yang bentuk produknya paling akurat).",
        ]
    if flow_action == "Save frame -> Start frame":
        return [
            f"Buka Scene {scene_idx - 1}, pause di frame terakhir -> Save frame -> jadikan Start frame.",
            f"Rasio 9:16 -> durasi {dur} -> ingredient tetap {ing}.",
            "Tempel prompt di bawah -> Generate.",
        ]
    return [
        f"Scene baru di Google Flow -> rasio 9:16 -> durasi {dur}.",
        f"Pasang ingredient yang sama di setiap scene: {ing}.",
        "Tempel prompt di bawah -> Generate (draft dulu, pilih yang bentuk produknya paling akurat).",
    ]


_INDONESIAN_ABBREV_MAP: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\byg\b", re.IGNORECASE), "yang"),
    (re.compile(r"\bbgt\b", re.IGNORECASE), "banget"),
    (re.compile(r"\btdk\b", re.IGNORECASE), "tidak"),
    (re.compile(r"\bgak\b", re.IGNORECASE), "nggak"),
    (re.compile(r"\bdgn\b", re.IGNORECASE), "dengan"),
    (re.compile(r"\butk\b", re.IGNORECASE), "untuk"),
    (re.compile(r"\bkrn\b", re.IGNORECASE), "karena"),
    (re.compile(r"\btp\b", re.IGNORECASE), "tapi"),
    (re.compile(r"\bsdh\b", re.IGNORECASE), "sudah"),
    (re.compile(r"\bblm\b", re.IGNORECASE), "belum"),
    (re.compile(r"\bdr\b", re.IGNORECASE), "dari"),
    (re.compile(r"\bjd\b", re.IGNORECASE), "jadi"),
    (re.compile(r"\bsm\b", re.IGNORECASE), "sama"),
]


def normalize_indonesian_speech_orthography(text: str) -> str:
    """Expand chat abbreviations & attached units into clear spoken Indonesian and strip brackets/quotes."""
    out = re.sub(r'["\[\]]+', "", text or "")
    # Flow reference tags belong in the visual prompt, never in spoken VO
    out = re.sub(r"\s*\(?@[A-Za-z0-9_]+\)?", "", out)
    for pattern, full_word in _INDONESIAN_ABBREV_MAP:
        out = pattern.sub(full_word, out)
    out = re.sub(r"(\d+)\s*%", r"\1 persen", out)
    out = re.sub(r"(\d+)(kg|ml|gr|mg|cm|mm|jam|menit|detik)\b", r"\1 \2", out, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", out).strip()


def estimate_spoken_duration_sec(
    vo_text: str,
    words_per_sec: float = WORDS_PER_SEC_TARGET,
    target_duration_sec: int = 15,
) -> tuple[int, float, str]:
    """Estimate Indonesian UGC spoken duration at 2.3 words/sec (T07) and return `(word_count, est_seconds, status)`."""
    wc = count_words(vo_text)
    if wc <= 0:
        return 0, 0.0, "terlalu_pendek"
    safe_wps = max(1.0, words_per_sec)
    est_sec = round(wc / safe_wps, 1)
    max_words = max_words_for_duration(target_duration_sec, words_per_sec=safe_wps)
    min_words = max(4, int(round(target_duration_sec * 1.3)))
    if wc < min_words:
        return wc, est_sec, "terlalu_pendek"
    if wc > max_words:
        return wc, est_sec, "terlalu_panjang"
    return wc, est_sec, "pas"


_OUTDOOR_ENV_PATTERN = re.compile(
    r"\b(?:outdoor|patio|terrace|teras|taman|garden|balcony|balkon|camping|pantai|beach|halaman|luar ruangan|courtyard|park|lawn)\b",
    re.IGNORECASE,
)


def _extract_audio_ambience_cue(text: str, visual_bible_en: str = "", setting_id: str = "") -> str:
    combined = f"{text} {visual_bible_en} {setting_id}".strip()
    if _OUTDOOR_ENV_PATTERN.search(combined):
        return "subtle natural outdoor breeze ambience"
    return "subtle natural indoor room ambience"


def _extract_setting_cue(
    text: str,
    visual_bible_en: str = "",
    setting_id: str = "",
    recipe_setting_en: str = "",
) -> str:
    if recipe_setting_en:
        return recipe_setting_en
    combined = f"{text} {visual_bible_en} {setting_id}".lower()
    if any(k in combined for k in ("camping", "grass", "rumput", "tenda", "park", "lawn")):
        return "a spacious green Indonesian outdoor lawn with soft natural bokeh"
    if _OUTDOOR_ENV_PATTERN.search(combined):
        return "a shaded Indonesian home outdoor terrace in warm afternoon light"
    if any(k in combined for k in ("vanity", "meja rias", "skincare", "mirror")):
        return "a warm wooden Indonesian bedroom vanity table beside morning window light"
    if any(k in combined for k in ("rak pakaian", "wardrobe", "kamar terang")):
        return "a bright airy Indonesian bedroom corner with neutral wall tones"
    if any(k in combined for k in ("kitchen", "dapur", "counter")):
        return "a bright clean Indonesian home kitchen counter with natural daylight"
    if any(k in combined for k in ("meja belajar", "study", "desk", "kerja")):
        return "a neat Indonesian home study desk with soft natural side light"
    return "a sunlit tidy Indonesian living room near a curtained window"


def _dedupe_vo_sentences(vo_chunks: list[str]) -> str:
    """Remove duplicate or heavily overlapping VO sentences across clips."""
    kept_sentences: list[str] = []
    kept_token_sets: list[set[str]] = []

    for chunk in vo_chunks:
        cleaned_chunk = re.sub(r"\s+", " ", (chunk or "").strip())
        if not cleaned_chunk:
            continue
        for raw_sent in re.split(r"(?<=[.!?])\s+", cleaned_chunk):
            sent = raw_sent.strip()
            if not sent:
                continue
            tokens = re.findall(r"[a-z0-9]+", sent.lower())
            token_set = set(tokens)
            if not token_set:
                continue
            is_duplicate = False
            for prev_set in kept_token_sets:
                if token_set == prev_set:
                    is_duplicate = True
                    break
                if len(token_set) >= 4 and len(prev_set) >= 4:
                    overlap = len(token_set & prev_set) / min(len(token_set), len(prev_set))
                    if overlap >= 0.78:
                        is_duplicate = True
                        break
            if not is_duplicate:
                kept_sentences.append(sent)
                kept_token_sets.append(token_set)

    return " ".join(kept_sentences).strip()


def _build_category_safe_subject_action_en(
    taxonomy_spec: CategorySpec,
    avatar_lock_en: str,
    is_faceless: bool,
    shot_motion_cue: str,
    role: str = "",
) -> str:
    """Build category-accurate Subject + Single Action without deformation or child/medical triggers (T12)."""
    tid = taxonomy_spec.taxonomy_id
    motion = shot_motion_cue or taxonomy_spec.low_risk_action_en

    if tid in ("mainan", "bayi"):
        # Enforce adult hands/presenter only, zero children
        if is_faceless:
            return (
                "adult Indonesian hands only demonstrate @ProductAuthority cleanly on a tidy wooden tabletop "
                "showing smooth edges and true scale, zero children in frame"
            )
        return (
            f"{avatar_lock_en} holds @ProductAuthority calmly at tabletop height showing smooth finish and scale, "
            "speaking clearly to camera"
        )

    if tid == "pakaian":
        if is_faceless:
            return (
                "natural adult Indonesian hands lift the fabric edge of @ProductAuthority gently "
                "to reveal cotton drape, neat collar stitching, and soft weave texture"
            )
        return (
            f"{avatar_lock_en} holds @ProductAuthority in clear view and lifts the fabric edge gently "
            "to show natural cotton drape, neat collar stitching, and soft weave while speaking to camera"
        )

    if tid == "outdoor" and "kursi" in taxonomy_spec.keywords[0]:
        if is_faceless:
            return f"@ProductAuthority stands grounded in full view as {motion}"
        if "cta" in (role or "").lower():
            return f"{avatar_lock_en} relaxes comfortably on @ProductAuthority and {motion}"
        return (
            f"{avatar_lock_en} sits comfortably on @ProductAuthority in full view and pats the side armrest calmly "
            "while speaking to camera"
        )

    if is_faceless:
        if "@ProductAuthority" in motion:
            return f"{avatar_lock_en} {motion}"
        return f"@ProductAuthority showcased cleanly as {avatar_lock_en} {motion}"

    if "@ProductAuthority" in motion:
        return f"{avatar_lock_en} {motion} while speaking naturally to camera"
    return f"{avatar_lock_en} presents @ProductAuthority and {motion} while speaking naturally to camera"


def _strip_product_tag(motion: str) -> str:
    return re.sub(r"\s+", " ", (motion or "").replace("@ProductAuthority", "the product")).strip()


def _build_element_action_en(
    element: str,
    taxonomy_spec: CategorySpec,
    avatar_lock_en: str,
    is_faceless: bool,
    shot_motion_cue: str = "",
) -> str:
    """Subject + single action for one story element (Hook, Pain, Detail, Solusi, Before-After, CTA)."""
    tid = taxonomy_spec.taxonomy_id
    kid_safe = tid in ("mainan", "bayi")
    hands = "adult Indonesian hands only" if kid_safe else "natural adult Indonesian hands"
    zero_kids = ", zero children in frame" if kid_safe else ""

    if element == "hook":
        motion = shot_motion_cue or "brings @ProductAuthority into immediate foreground focus within the first second"
        if "@ProductAuthority" not in motion:
            motion = f"{motion} with @ProductAuthority clearly visible"
        if is_faceless:
            return f"{hands} {motion}, product fully visible by the first second{zero_kids}"
        return f"{avatar_lock_en} {motion} and speaks straight to camera, product fully visible by the first second"

    if element == "pain":
        if is_faceless:
            return (
                f"{hands} push aside several loose plain unbranded items on a cluttered table in a mildly frustrated way, "
                f"with @ProductAuthority resting quietly at the edge of the frame{zero_kids}"
            )
        motion = _strip_product_tag(shot_motion_cue) or "pauses beside a cluttered unbranded everyday setup with a light relatable sigh"
        return f"{avatar_lock_en} {motion}, with @ProductAuthority resting quietly at the edge of the frame"

    if element == "before_after":
        motion = shot_motion_cue or (
            "the same spot shifts from a cluttered unbranded setup in the first half "
            "to a neat practical arrangement centered on @ProductAuthority in the second half"
        )
        if "@ProductAuthority" not in motion:
            motion = f"{motion} with @ProductAuthority"
        if is_faceless or taxonomy_spec.is_sensitive:
            # Situation contrast framed on hands & tabletop: never a face, skin, or body result
            return f"a single continuous clip where {motion}, framed on {hands} and the tabletop only{zero_kids}"
        return f"a single continuous clip where {motion}, while {avatar_lock_en} appears calm and relieved in the second half"

    if element == "cta":
        motion = shot_motion_cue or "sets @ProductAuthority upright in crisp center focus for a clean one-second hero hold"
        if "@ProductAuthority" not in motion:
            motion = f"{motion} beside @ProductAuthority"
        if is_faceless:
            return f"{hands} {motion}, ending on a steady hero hold of @ProductAuthority{zero_kids}"
        return f"{avatar_lock_en} {motion} and gives a friendly closing line to camera"

    # detail / solusi reuse category-safe product handling (fabric drape, seating, adult hands for kids...)
    base = _build_category_safe_subject_action_en(
        taxonomy_spec=taxonomy_spec,
        avatar_lock_en=avatar_lock_en,
        is_faceless=is_faceless,
        shot_motion_cue=shot_motion_cue,
        role=element,
    )
    if element == "solusi":
        return f"{base}, showing how it fits smoothly into a practical everyday routine"
    return base


def compose_element_actions_en(
    elements: list[str],
    duration_sec: int,
    taxonomy_spec: CategorySpec,
    avatar_lock_en: str,
    is_faceless: bool,
    element_motion_cues: dict[str, str] | None = None,
) -> str:
    """Join element actions; blended scenes get explicit second ranges so every element lands on screen."""
    cues = element_motion_cues or {}
    elems = [e for e in elements if e in SCENE_ELEMENTS] or ["detail"]
    actions = [
        _build_element_action_en(e, taxonomy_spec, avatar_lock_en, is_faceless, cues.get(e, ""))
        for e in elems
    ]
    if len(actions) == 1:
        return actions[0]
    weights = [SCENE_ELEMENTS[e].default_sec for e in elems]
    total_w = float(sum(weights))
    parts: list[str] = []
    start = 0
    for i, (act, w) in enumerate(zip(actions, weights)):
        end = duration_sec if i == len(actions) - 1 else max(start + 1, int(round(start + duration_sec * w / total_w)))
        lead = act if i == 0 else f"then {act[0].lower()}{act[1:]}"
        parts.append(f"{lead} ({start}-{end}s)")
        start = end
    return ", ".join(parts)


def _build_audio_sentence_en(
    vo_script_id: str,
    audio_strategy: AudioStrategy,
    is_faceless: bool,
    profile: TalentSavedProfile | None,
    ambience_cue: str,
    flow_action: str = "New Scene",
) -> str:
    """Build the isolated `Audio:` sentence strictly matching the single chosen AudioStrategy (T09, T19)."""
    clean_vo = normalize_indonesian_speech_orthography(vo_script_id)

    # Real voice on phone or TTS in CapCut -> strictly ambient sound in Flow so two voices never collide
    if audio_strategy in (AudioStrategy.REAL_VOICE, AudioStrategy.TTS_CAPCUT) or not clean_vo:
        return f"Audio: {ambience_cue[0].upper()}{ambience_cue[1:]} only."

    presence = profile.talent_presence if profile else TalentPresence.AVATAR_MALE_ID
    speaker = (
        "Indonesian narrator"
        if is_faceless
        else ("she" if presence in (TalentPresence.AVATAR_FEMALE_ID, TalentPresence.AVATAR_HIJAB_ID) else "he")
    )

    if audio_strategy == AudioStrategy.FLOW_CHARACTER_VOICE:
        return (
            f"Audio: Consistent Flow Character voice, {speaker} says in natural casual Indonesian: "
            f"{clean_vo} Isolated dialogue with {ambience_cue} only."
        )

    if audio_strategy == AudioStrategy.FLOW_VOICE_REF:
        # @Voice works on Ingredients clips only (not carried by Extend)
        voice_tag = "@Voice " if flow_action == "New Scene" else ""
        return (
            f"Audio: Using {voice_tag}single consistent speaker profile, {speaker} says in natural casual Indonesian: "
            f"{clean_vo} Isolated dialogue with {ambience_cue} only."
        )

    # FLOW_DIALOGUE default `says:` format per Google official prompt guide
    return (
        f"Audio: {speaker[0].upper()}{speaker[1:]} says in natural casual Indonesian: "
        f"{clean_vo} Isolated dialogue with {ambience_cue} only."
    )


def compose_talking_voice_flow_prompt(
    minimal_prompt: str,
    vo_script_id: str,
    avatar_lock_en: str,
    is_faceless: bool,
    visual_bible_en: str = "",
    framing_shot: str = "medium close-up",
    setting_id: str = "",
    scene_role: str = "",
    duration_sec: int | None = None,
    product_name: str = "",
    category: str = "",
    audio_strategy: AudioStrategy = AudioStrategy.FLOW_DIALOGUE,
    profile: TalentSavedProfile | None = None,
    flow_action: str = "New Scene",
    shot_spec: dict[str, Any] | None = None,
    recipe_setting_en: str = "",
    recipe_light_en: str = "",
    elements: list[str] | None = None,
    element_motion_cues: dict[str, str] | None = None,
) -> str:
    """Build Google Flow prompt in official order (Subject+Action -> Setting -> Camera -> Light -> Audio: -> Positive Clean Frame)."""
    tax_spec = classify_product_taxonomy(product_name, category)
    effective_framing = (shot_spec or {}).get("framing") or tax_spec.default_framing or framing_shot
    cam_cue = _extract_camera_directive(
        minimal_prompt,
        flow_action,
        shot_camera=(shot_spec or {}).get("camera", ""),
    )
    light_cue = _extract_lighting_cue(minimal_prompt, visual_bible_en, recipe_light=recipe_light_en)
    ambience_cue = _extract_audio_ambience_cue(minimal_prompt, visual_bible_en, setting_id)
    setting_cue = _extract_setting_cue(
        minimal_prompt,
        visual_bible_en,
        setting_id,
        recipe_setting_en=recipe_setting_en,
    )
    if _OUTDOOR_ENV_PATTERN.search(setting_cue) and "indoor" in light_cue.lower():
        light_cue = re.sub(r"\s*\bindoor\b", "", light_cue, flags=re.IGNORECASE).strip()
    dur_clause = f"Continuous {duration_sec}-second " if duration_sec else ""
    motion_cue = (shot_spec or {}).get("motion_cue", "")
    if elements:
        cues = dict(element_motion_cues or {})
        cues.setdefault(elements[0], motion_cue)
        action_en = compose_element_actions_en(
            elements=elements,
            duration_sec=int(duration_sec or default_scene_duration(elements)),
            taxonomy_spec=tax_spec,
            avatar_lock_en=avatar_lock_en,
            is_faceless=is_faceless,
            element_motion_cues=cues,
        )
    else:
        action_en = _build_category_safe_subject_action_en(
            taxonomy_spec=tax_spec,
            avatar_lock_en=avatar_lock_en,
            is_faceless=is_faceless,
            shot_motion_cue=motion_cue,
            role=scene_role,
        )
    audio_line = _build_audio_sentence_en(
        vo_script_id=vo_script_id,
        audio_strategy=audio_strategy,
        is_faceless=is_faceless,
        profile=profile,
        ambience_cue=ambience_cue,
        flow_action=flow_action,
    )

    prompt = (
        f"Featuring {action_en}, set in {setting_cue}. "
        f"{dur_clause}9:16 vertical {effective_framing}, {cam_cue[0].lower()}{cam_cue[1:]}. "
        f"{light_cue[0].upper()}{light_cue[1:]}, photorealistic UGC smartphone style. "
        f"{audio_line} {POSITIVE_CLEAN_FRAME_SUFFIX}"
    )
    return rewrite_negative_to_positive_prompt(sanitize_product_deformation_terms(prompt))


def compose_scene_prompts(
    bp: BlueprintResponse,
    profile: TalentSavedProfile | None = None,
    include_voice: bool = True,
) -> list[dict[str, Any]]:
    """Return one ready-to-paste Google Flow prompt per scene (each its own generation, <=15 s)."""
    effective_faceless = profile.is_faceless if profile is not None else False
    uses_avatar = not effective_faceless
    tax_spec = classify_product_taxonomy(bp.product_analysis.product_name, bp.product_analysis.category)
    avatar_lock = build_avatar_identity_lock_en(
        profile=profile,
        is_faceless=effective_faceless,
        taxonomy_id=tax_spec.taxonomy_id,
    )
    effective_audio = bp.audio_strategy if include_voice else AudioStrategy.REAL_VOICE
    bible = bp.flow_setup.locked_visual_bible_en
    setting_id = bp.product_analysis.recommended_setting_id
    shot_map = {s["id"]: s for s in load_shot_library().get("shots", [])}

    out: list[dict[str, Any]] = []
    for sc in bp.scenes:
        dur = calibrate_scene_duration(count_words(sc.vo_script_id), sc.duration_sec)
        prompt_en = (
            sc.flow_voice_prompt_en
            if (include_voice and sc.flow_voice_prompt_en)
            else compose_talking_voice_flow_prompt(
                minimal_prompt=sc.flow_prompt_en,
                vo_script_id=sc.vo_script_id,
                avatar_lock_en=avatar_lock,
                is_faceless=effective_faceless,
                visual_bible_en=bible,
                framing_shot=tax_spec.default_framing,
                setting_id=setting_id,
                scene_role=sc.role,
                duration_sec=dur,
                product_name=bp.product_analysis.product_name,
                category=bp.product_analysis.category,
                audio_strategy=effective_audio,
                profile=profile,
                flow_action=sc.flow_action,
                shot_spec=shot_map.get(sc.shot_id),
                elements=sc.elements or None,
            )
        )
        out.append(
            {
                "scene_number": sc.scene_number,
                "role": sc.role,
                "elements": list(sc.elements),
                "duration_sec": dur,
                "flow_action": sc.flow_action,
                "flow_steps_id": build_scene_flow_steps(sc.flow_action, dur, uses_avatar, sc.scene_number),
                "shot_id": sc.shot_id,
                "action_risk_level": sc.action_risk_level,
                "continuity_note": sc.continuity_note,
                "vo_script_id": sc.vo_script_id,
                "vo_word_count": count_words(sc.vo_script_id),
                "on_screen_text_id": sc.on_screen_text_id,
                "prompt_en": prompt_en,
                "keyframe_image_prompt_en": sc.keyframe_image_prompt_en,
            }
        )
    return out


def format_all_scene_prompts_text(scene_prompts: list[dict[str, Any]]) -> str:
    """Plain-text bundle of every scene prompt, for one-click copy."""
    blocks = []
    for sp in scene_prompts:
        blocks.append(
            f"=== SCENE {sp['scene_number']} · {sp['role']} · {sp['duration_sec']} detik · {sp['flow_action']} ===\n"
            f"{sp['prompt_en']}\n"
            f"VO ({sp['vo_word_count']} kata): {sp['vo_script_id']}\n"
            f"Teks layar: {sp['on_screen_text_id']}"
        )
    return "\n\n".join(blocks)


def audit_commercial_story_pillars(bp: BlueprintResponse) -> dict[str, bool]:
    """Verify the plan covers all six story elements: Hook, Pain, Detail, Solusi, Before-After, CTA."""
    covered = {e for s in bp.scenes for e in s.elements}
    text = (
        " ".join(s.vo_script_id for s in bp.scenes)
        + " "
        + (bp.capcut_finishing.full_vo_script_id or "")
    ).lower()
    detail_proof_re = re.compile(
        r"(?:\d|\b(?:persen|mili|ml|gram|kilo|kg|cm|bahan|katun|baja|kaca|niacinamide|ceramide|"
        r"tekstur|rangka|jahitan|kunci|lapisan|ukuran|kapasitas|pipet|saku|sandaran|sol|resleting)\b)",
        re.IGNORECASE,
    )
    cta_words = ("keranjang", "tautan", "komentar", "etalase", "cek")
    return {
        "hook": "hook" in covered,
        "emotion_pain": "pain" in covered,
        "detail_review": "detail" in covered or bool(detail_proof_re.search(text)),
        "solution_usp": "solusi" in covered,
        "before_after": "before_after" in covered,
        "cta": "cta" in covered and any(c in text for c in cta_words),
    }


def _assign_scene_elements(scenes: list[FlowScene], structure: SceneStructureSpec) -> list[list[str]]:
    """Give every scene its story elements so the whole video covers all six, in order."""
    n = len(scenes)
    if n == len(structure.scenes):
        return [list(p) for p in structure.scenes]
    from_llm = [normalize_scene_elements(s.elements) for s in scenes]
    if all(from_llm) and {e for el in from_llm for e in el} == set(SCENE_ELEMENT_ORDER):
        return from_llm
    if n in (3, 4, 6):
        return [list(p) for p in structure_for_scene_count(n).scenes]
    if n < 6:
        groups: list[list[str]] = [[] for _ in range(n)]
        for i, e in enumerate(SCENE_ELEMENT_ORDER):
            groups[min(n - 1, i * n // len(SCENE_ELEMENT_ORDER))].append(e)
        return groups
    last = len(SCENE_ELEMENT_ORDER) - 1
    return [[SCENE_ELEMENT_ORDER[min(last, round(j * last / (n - 1)))]] for j in range(n)]


def enforce_commercial_mechanisms(
    bp: BlueprintResponse,
    is_faceless: bool = False,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    profile: TalentSavedProfile | None = None,
    audio_strategy: AudioStrategy | None = None,
    video_goal: VideoGoal | None = None,
    ugc_format: UGCFormat | None = None,
    promo_data: PromoData | None = None,
    variation_index: int = 0,
    past_fingerprints: list[dict[str, Any]] | None = None,
    scene_structure: str | None = None,
) -> BlueprintResponse:
    """Deterministically enforce per-scene structure (<=15 s each), 15-Category Safety, Claim Ledger, Variation, & Positive Phrasing."""
    effective_faceless = profile.is_faceless if profile is not None else is_faceless
    is_hybrid_real = profile.is_hybrid_real if profile is not None else False
    effective_audio = audio_strategy or bp.audio_strategy or (
        AudioStrategy.REAL_VOICE if is_hybrid_real else AudioStrategy.FLOW_DIALOGUE
    )
    effective_goal = video_goal or bp.video_goal or VideoGoal.FAST_SALES

    tax_spec = classify_product_taxonomy(
        bp.product_analysis.product_name,
        bp.product_analysis.category,
        " ".join(bp.product_knowledge.technical_specs_and_materials),
    )

    structure = resolve_scene_structure(scene_structure or bp.scene_structure)
    if len(bp.scenes) != len(structure.scenes) and not scene_structure:
        structure = structure_for_scene_count(len(bp.scenes))
    scene_elements = _assign_scene_elements(list(bp.scenes), structure)

    recipe = select_variation_recipe(
        product_key=bp.product_analysis.product_name,
        variation_index=variation_index,
        scene_count=len(bp.scenes),
        taxonomy_spec=tax_spec,
        preferred_goal=effective_goal,
        preferred_format=ugc_format or bp.ugc_format,
        buyer_segment=profile.buyer_segment if profile else None,  # type: ignore[arg-type]
        past_fingerprints=past_fingerprints,
        scene_plan=[tuple(e) for e in scene_elements],
    )
    effective_format: UGCFormat = ugc_format or recipe["ugc_format"]
    element_shots: dict[str, dict[str, Any]] = recipe["element_shots"]

    avatar_handle, _ = _parse_avatar_handle_and_traits(
        profile.avatar_flow_tag if profile else "@me"
    )
    avatar_lock = build_avatar_identity_lock_en(
        profile=profile,
        is_faceless=effective_faceless,
        outfit_override=recipe["outfit_id"],
        taxonomy_id=tax_spec.taxonomy_id,
    )

    setting_id_label = (
        profile.custom_location.strip()
        if (profile and profile.custom_location.strip() and profile.location_mode.name == "LOCKED_CUSTOM")
        else recipe["setting_id_label"]
    )
    bible = sanitize_product_deformation_terms(
        f"9:16 vertical Master Frame in {recipe['setting_en']}, {recipe['lighting_en']}."
    )
    geo_lock = sanitize_product_deformation_terms(bp.flow_setup.exact_product_geometry_lock_en.strip())
    grid_layout = _resolve_grid_layout(len(bp.scenes))
    grid_prompt = _normalize_storyboard_grid_prompt(
        raw_prompt=bp.flow_setup.storyboard_grid_prompt_en,
        layout=grid_layout,
        is_faceless=effective_faceless,
        avatar_handle=avatar_handle,
        avatar_lock_en=avatar_lock,
        visual_bible_en=bible,
    )
    s2e_prompt = _normalize_start_to_end_prompt(
        bp.flow_setup.start_to_end_prompt_en,
        is_faceless=effective_faceless,
        avatar_lock_en=avatar_lock,
    )

    checklist = [
        "Ingredient 1 (@ProductAuthority): Upload foto produk utuh berlatar bersih, tanpa watermark/teks promo seller, warna & varian sama persis dengan keranjang.",
    ]
    if is_hybrid_real:
        checklist.append(
            "Hybrid Real (Direkomendasikan): Rekam klip HP asli untuk scene bertanda 'Real Phone Clip' (tangan & tekstur produk + suara sendiri), gunakan Google Flow untuk scene lainnya."
        )
    elif not effective_faceless:
        checklist.append(
            f"Ingredient 2 ({avatar_handle}): Upload foto wajah berizin milik sendiri (dewasa >=18 tahun, bukan persona dokter/nakes)."
        )
    checklist.append(
        f"Video dibuat per scene ({len(bp.scenes)} scene, masing-masing maks 15 detik): generate satu per satu dengan ingredient yang sama, lalu susun berurutan di CapCut."
    )

    updated_setup = bp.flow_setup.model_copy(
        update={
            "aspect_ratio": "9:16",
            "ingredients_checklist": checklist,
            "exact_product_geometry_lock_en": geo_lock,
            "start_to_end_prompt_en": s2e_prompt,
            "storyboard_grid_layout": grid_layout,
            "storyboard_grid_prompt_en": grid_prompt,
            "locked_visual_bible_en": bible,
        }
    )

    # Ensure data-backed CTA on the CTA scene when no promo data supports urgency/social proof
    cta_sentence, _ = select_data_backed_cta(
        platform_mode=platform_mode,
        promo_data=promo_data,
        variation_seed=recipe["seed"],
    )

    fixed_scenes: list[FlowScene] = []
    for idx, (scene, elems) in enumerate(zip(bp.scenes, scene_elements), start=1):
        shot_spec = element_shots.get(elems[0]) or recipe["shots"][(idx - 1) % len(recipe["shots"])]
        risk_lvl = max(
            (element_shots.get(e, {}).get("risk_level", "low") for e in elems),
            key=lambda r: {"low": 0, "medium": 1, "high": 2}.get(r, 0),
        )
        resolved_action = _normalize_flow_action(
            raw_action=scene.flow_action,
            scene_idx=idx,
            elements=elems,
            risk_level=risk_lvl,
            is_hybrid_real=is_hybrid_real,
        )
        role_clean = scene_role_label(elems, is_sensitive=tax_spec.is_sensitive)

        raw_vo = scene.vo_script_id.strip()
        if "cta" in elems and (promo_data is None or not promo_data.has_any_data):
            # Replace fake urgency / generic CTA if unbacked
            if re.search(
                r"\b(?:sering habis|stok|repeat order|beli sekarang di shopee)\b",
                raw_vo,
                flags=re.IGNORECASE,
            ):
                raw_vo = cta_sentence
        if "cta" in elems and not re.search(r"\b(?:keranjang|tautan|etalase|komentar)\b", raw_vo, flags=re.IGNORECASE):
            raw_vo = f"{raw_vo.rstrip()} {cta_sentence}".strip()

        vo_clean = normalize_indonesian_speech_orthography(
            normalize_platform_terms(raw_vo, platform_mode=platform_mode)
        )
        requested = scene.duration_sec if scene.duration_sec else default_scene_duration(elems)
        scene_dur = calibrate_scene_duration(count_words(vo_clean), max(requested, 3))
        # Trim VO to strictly fit the scene (2.3 words/sec, max 15 s per Flow generation)
        vo_clean = trim_vo_to_word_budget(vo_clean, max_words_for_duration(scene_dur))

        minimal_prompt = _compose_minimalist_flow_prompt(
            prompt_en=scene.flow_prompt_en,
            visual_bible_en=bible,
            flow_action=resolved_action,
            avatar_handle=avatar_handle,
            avatar_lock_en=avatar_lock,
            is_faceless=effective_faceless,
            shot_camera=shot_spec.get("camera", ""),
            recipe_light=recipe["lighting_en"],
        )
        keyframe_prompt = _normalize_keyframe_image_prompt(
            raw_prompt=scene.keyframe_image_prompt_en,
            flow_prompt_en=minimal_prompt,
            scene_idx=idx,
            role=role_clean,
            is_faceless=effective_faceless,
            avatar_handle=avatar_handle,
            avatar_lock_en=avatar_lock,
            visual_bible_en=bible,
        )
        continuity = build_scene_continuity_note(resolved_action, idx, uses_avatar=not effective_faceless)

        voice_prompt = compose_talking_voice_flow_prompt(
            minimal_prompt=minimal_prompt,
            vo_script_id=vo_clean,
            avatar_lock_en=avatar_lock,
            is_faceless=effective_faceless,
            visual_bible_en=bible,
            framing_shot=tax_spec.default_framing,
            setting_id=setting_id_label,
            scene_role=role_clean,
            duration_sec=scene_dur,
            product_name=bp.product_analysis.product_name,
            category=tax_spec.label_id,
            audio_strategy=effective_audio,
            profile=profile,
            flow_action=resolved_action,
            shot_spec=shot_spec,
            recipe_setting_en=recipe["setting_en"],
            recipe_light_en=recipe["lighting_en"],
            elements=elems,
            element_motion_cues={e: element_shots[e].get("motion_cue", "") for e in elems if e in element_shots},
        )
        headline_clean = _trim_headline_words(
            normalize_platform_terms(scene.on_screen_text_id, platform_mode=platform_mode),
            max_words=6,
        )

        fixed_scenes.append(
            scene.model_copy(
                update={
                    "scene_number": idx,
                    "role": role_clean,
                    "elements": list(elems),
                    "flow_action": resolved_action,
                    "shot_id": shot_spec["id"],
                    "action_risk_level": risk_lvl,
                    "duration_sec": scene_dur,
                    "continuity_note": continuity,
                    "keyframe_image_prompt_en": keyframe_prompt,
                    "flow_prompt_en": minimal_prompt,
                    "flow_voice_prompt_en": voice_prompt,
                    "vo_script_id": vo_clean,
                    "on_screen_text_id": headline_clean,
                }
            )
        )

    full_vo = _dedupe_vo_sentences([s.vo_script_id for s in fixed_scenes])
    shopee_cap = normalize_hashtags_in_caption(
        normalize_platform_terms(
            bp.capcut_finishing.shopee_caption_and_hashtags,
            platform_mode=PlatformMode.SHOPEE,
        )
    )
    tiktok_raw = bp.capcut_finishing.tiktok_caption_and_hashtags.strip()
    if not tiktok_raw:
        tiktok_raw = re.sub(
            r"#Shopee\w*",
            "#TikTokShopAffiliate",
            shopee_cap,
            flags=re.IGNORECASE,
        )
    tiktok_cap = normalize_hashtags_in_caption(
        normalize_platform_terms(tiktok_raw, platform_mode=PlatformMode.TIKTOK)
    )

    # Audio-strategy specific CapCut finishing note (T09 — never two voices!)
    if effective_audio == AudioStrategy.REAL_VOICE:
        pacing_note = (
            "Strategi Suara Asli (1 Sumber Suara): Scene Google Flow hanya berisi ambience ruangan. "
            "Susun scene berurutan, rekam VO dengan suara Anda sendiri di HP/CapCut, nyalakan Auto-Caption di safe-zone atas-tengah, BGM tipis -22dB."
        )
    elif effective_audio == AudioStrategy.TTS_CAPCUT:
        pacing_note = (
            "Strategi TTS CapCut (1 Sumber Suara): Scene Google Flow tanpa dialog. "
            "Susun scene berurutan, import vo_capcut.mp3 + .srt ke CapCut, BGM -22dB, dan WAJIB aktifkan label Konten AI."
        )
    else:
        pacing_note = (
            "Strategi Suara Google Flow (1 Sumber Suara): Pakai dialog dari tiap scene Google Flow "
            "(JANGAN timpa TTS/VO ganda di CapCut). Karena tiap scene di-generate terpisah, cek warna suara antar-scene; "
            "bila berbeda, ganti ke Suara Asli/TTS. Rapikan jeda antar-scene dengan J-cut, teks di safe-zone atas-tengah, BGM -22dB."
        )

    reminder = (
        "Wajib aktifkan toggle 'Konten Dihasilkan AI' (Shopee Video) / label 'AI-generated content' (TikTok Shop), "
        "pastikan varian di keranjang sama persis dengan video, tanpa watermark aplikasi lain."
    )

    updated_finishing = bp.capcut_finishing.model_copy(
        update={
            "full_vo_script_id": full_vo,
            "pacing_tips": pacing_note,
            "shopee_caption_and_hashtags": shopee_cap,
            "tiktok_caption_and_hashtags": tiktok_cap,
            "compliance_reminder": reminder,
        }
    )

    pk = bp.product_knowledge
    specs = [s.strip() for s in pk.technical_specs_and_materials if s.strip()]
    if not specs and bp.product_analysis.usp:
        specs = list(bp.product_analysis.usp[:3])

    pinned_faq = normalize_platform_terms(pk.pinned_comment_faq_id.strip(), platform_mode=platform_mode)
    if not pinned_faq:
        bullet_lines = "\n".join(f"• {item}" for item in specs[:4])
        pinned_faq = (
            f"📌 Ringkasan Spek {bp.product_analysis.product_name}:\n"
            f"{bullet_lines}\n"
            f"Detail lengkap dan produknya bisa dicek langsung di { 'Keranjang Kuning' if platform_mode == PlatformMode.TIKTOK else ('keranjang di bawah' if platform_mode == PlatformMode.BOTH else 'Keranjang Oranye') }."
        )

    updated_knowledge = pk.model_copy(
        update={
            "technical_specs_and_materials": specs,
            "pinned_comment_faq_id": pinned_faq,
        }
    )

    updated_analysis = bp.product_analysis.model_copy(
        update={
            "category": tax_spec.label_id if bp.product_analysis.category in ("", "Umum") else bp.product_analysis.category,
            "taxonomy_id": tax_spec.taxonomy_id,
            "recommended_setting_id": setting_id_label,
            "is_sensitive_category": bp.product_analysis.is_sensitive_category or tax_spec.is_sensitive,
        }
    )

    # Ensure 3 distinct hook variants (T10)
    hook_vars = list(bp.hook_variants)
    distinct_types = {h.hook_type for h in hook_vars}
    if len(hook_vars) < 3 or len(distinct_types) < 3:
        hook_vars = build_three_hook_variants(
            product_name=updated_analysis.product_name,
            taxonomy_spec=tax_spec,
            specs_list=specs,
            pain_points=updated_analysis.pain_points,
            variation_seed=recipe["seed"],
        )

    hybrid_clips = (
        list(bp.hybrid_real_clips)
        if bp.hybrid_real_clips
        else (
            build_hybrid_real_clips(updated_analysis.product_name, tax_spec)
            if (is_hybrid_real or tax_spec.recommend_hybrid_real)
            else []
        )
    )

    fmt_spec = FORMAT_CATALOG.get(effective_format, FORMAT_CATALOG[UGCFormat.PROBLEM_SOLUTION])
    total_sec = sum(s.duration_sec for s in fixed_scenes)
    scene_flow = " → ".join(s.role for s in fixed_scenes)
    prior_summary = re.sub(r"\n?Alur scene \(.*$", "", bp.strategy_summary_id.strip(), flags=re.MULTILINE).strip()
    strategy_summary = scrub_model_mentions(prior_summary) or (
        f"Tujuan: {effective_goal.value} · Format: {fmt_spec.label_id} · Kategori: {tax_spec.label_id}\n"
        f"Strategi Suara: {effective_audio.value} (1 sumber suara konsisten)\n"
        f"Lokasi & Vibe: {setting_id_label} · Outfit: {recipe['outfit_id']}"
    )
    strategy_summary = (
        f"{strategy_summary}\n"
        f"Alur scene ({len(fixed_scenes)} scene, ±{total_sec} detik, tiap scene maks 15 detik): {scene_flow}"
    )

    upload_checklist = [
        "Aktifkan toggle resmi 'Konten Dihasilkan AI' (Shopee Video) / label 'AI-generated content' (TikTok Shop).",
        "Pastikan produk & varian warna/ukuran di keranjang 100% sama dengan yang tampil di video.",
        "Pastikan teks overlay berada di safe-zone atas-tengah (20% bawah & sisi kanan bebas tombol UI).",
        "Gunakan 1 sumber suara saja (jangan gabung dialog Google Flow dengan TTS CapCut).",
        "Tempel Pinned Comment berisi spek terverifikasi segera setelah video terbit.",
        "Jangan unggah file video identik ke banyak akun atau mengulang durasi & konteks sama di hari yang sama.",
    ]

    assembled = bp.model_copy(
        update={
            "strategy_summary_id": strategy_summary,
            "video_goal": effective_goal,
            "ugc_format": effective_format,
            "scene_structure": structure.key,
            "audio_strategy": effective_audio,
            "product_analysis": updated_analysis,
            "product_knowledge": updated_knowledge,
            "hook_variants": hook_vars[:3],
            "hybrid_real_clips": hybrid_clips,
            "flow_setup": updated_setup,
            "scenes": fixed_scenes,
            "capcut_finishing": updated_finishing,
            "upload_checklist_id": upload_checklist,
        }
    )
    return reconcile_blueprint_claim_ledger(assembled)


def apply_regenerated_hook(
    bp: BlueprintResponse,
    payload: RegeneratedHookPayload,
    is_faceless: bool = False,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    profile: TalentSavedProfile | None = None,
    promo_data: PromoData | None = None,
) -> BlueprintResponse:
    """Replace the opening (Hook) scene with a fresh anti-spam Hook and re-enforce structure & compliance rules."""
    old_first = bp.scenes[0]
    new_scenes = list(bp.scenes)
    new_scenes[0] = payload.scene_1.model_copy(
        update={
            "scene_number": 1,
            "role": old_first.role,
            "elements": list(old_first.elements) or ["hook"],
            "flow_action": "New Scene",
        }
    )

    updated_analysis = bp.product_analysis.model_copy(
        update={"hook_angle": payload.hook_angle.strip()}
    )
    merged_hooks = payload.hook_variants if len(payload.hook_variants) >= 3 else bp.hook_variants
    merged = bp.model_copy(
        update={
            "product_analysis": updated_analysis,
            "hook_variants": merged_hooks,
            "scenes": new_scenes,
        }
    )
    return enforce_commercial_mechanisms(
        merged,
        is_faceless=is_faceless,
        platform_mode=platform_mode,
        profile=profile,
        audio_strategy=bp.audio_strategy,
        video_goal=bp.video_goal,
        ugc_format=bp.ugc_format,
        promo_data=promo_data,
        scene_structure=bp.scene_structure,
    )
