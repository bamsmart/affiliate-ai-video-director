"""Core Director Engine: Flow Model Profiles (Omni 1.2 & Veo 3.1), 15-Category Blocking, Audio Strategy, & Variation (T01, T03, T06, T07, T09, T12-T16, T19)."""

from __future__ import annotations

import re
from typing import Any

from src.compliance import normalize_hashtags_in_caption, normalize_platform_terms
from src.knowledge_enricher import reconcile_blueprint_claim_ledger
from src.schemas import (
    AudioStrategy,
    BlueprintResponse,
    FlowModelProfile,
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
    WORDS_PER_SEC_TARGET,
    CategorySpec,
    build_hybrid_real_clips,
    build_three_hook_variants,
    classify_product_taxonomy,
    max_words_for_duration,
    rewrite_negative_to_positive_prompt,
    select_data_backed_cta,
    select_variation_recipe,
    trim_vo_to_word_budget,
    validate_and_calibrate_flow_duration,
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
    """Enforce clean Nano Banana Contact Sheet Grid prompt tagging @ProductAuthority (& @me)."""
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
    """Enforce concise 9:16 Nano Banana keyframe prompt anchored to @ProductAuthority."""
    light_cue = _extract_lighting_cue(flow_prompt_en, visual_bible_en)
    avatar_part = f" with {avatar_lock_en}"
    role_low = (role or "").lower()
    flow_low = (flow_prompt_en or "").lower()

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
    prompt_en: str,
    flow_model: FlowModelProfile,
    risk_level: str = "low",
    is_hybrid_real: bool = False,
) -> str:
    """Normalize Flow Scenebuilder step — NEVER emit obsolete 'Jump to' (T01)."""
    if is_hybrid_real and scene_idx in (1, 2):
        return "Real Phone Clip"
    if scene_idx == 1:
        return "New Scene"

    if risk_level == "high":
        return "Real Phone Clip"
    if risk_level == "medium" and flow_model != FlowModelProfile.OMNI_1_2:
        return "First + Last Frame"

    low = (raw_action or "").strip().lower()
    if "real phone" in low:
        return "Real Phone Clip"
    if "first" in low and "last" in low and flow_model != FlowModelProfile.OMNI_1_2:
        return "First + Last Frame"
    if low == "extend" and flow_model != FlowModelProfile.OMNI_1_2:
        return "Extend"

    # Default multi-clip chaining in Google Flow Scenebuilder (replaces Jump to)
    return "Save frame -> Start frame"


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

    # VEO_LIPSYNC default `says:` format per Google official prompt guide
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
    audio_strategy: AudioStrategy = AudioStrategy.VEO_LIPSYNC,
    profile: TalentSavedProfile | None = None,
    flow_action: str = "New Scene",
    shot_spec: dict[str, Any] | None = None,
    recipe_setting_en: str = "",
    recipe_light_en: str = "",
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
    dur_clause = f"Continuous {duration_sec}-second " if duration_sec else ""
    motion_cue = (shot_spec or {}).get("motion_cue", "")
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


def compose_full_15s_flow_prompt(
    bp: BlueprintResponse,
    profile: TalentSavedProfile | None = None,
    include_voice: bool = True,
    override_vo_id: str | None = None,
    target_duration_sec: int = 15,
    audio_strategy: AudioStrategy | None = None,
) -> str:
    """Build single-take Omni Flash 1.2 prompt (10–15s) or Clip A Veo 3.1 prompt (capped at 8s) (T01, T07, T19)."""
    effective_model = bp.flow_model
    # T01: Never ask Veo 3.1 for >8s! Only Omni 1.2 supports 10-15s single-clip generation.
    if effective_model != FlowModelProfile.OMNI_1_2:
        clip_sec = 8
    else:
        clip_sec = max(8, min(15, int(target_duration_sec)))

    effective_audio = (
        audio_strategy
        if audio_strategy is not None
        else (
            bp.audio_strategy
            if include_voice
            else AudioStrategy.REAL_VOICE
        )
    )
    if not include_voice:
        effective_audio = AudioStrategy.REAL_VOICE

    effective_faceless = profile.is_faceless if profile is not None else False
    tax_spec = classify_product_taxonomy(
        bp.product_analysis.product_name,
        bp.product_analysis.category,
    )
    avatar_lock = build_avatar_identity_lock_en(
        profile=profile,
        is_faceless=effective_faceless,
        taxonomy_id=tax_spec.taxonomy_id,
    )

    vo_sources = (
        [override_vo_id.strip()]
        if (override_vo_id is not None and override_vo_id.strip())
        else (
            [bp.scenes[0].vo_script_id]
            if effective_model != FlowModelProfile.OMNI_1_2
            else [s.vo_script_id for s in bp.scenes[:3]]
        )
    )
    deduped_vo = _dedupe_vo_sentences(vo_sources)
    word_cap = max_words_for_duration(clip_sec)
    clean_vo = trim_vo_to_word_budget(
        normalize_indonesian_speech_orthography(deduped_vo),
        max_words=word_cap,
    )

    flow_0 = bp.scenes[0].flow_prompt_en
    bible = bp.flow_setup.locked_visual_bible_en
    setting_id = bp.product_analysis.recommended_setting_id
    ambience_cue = _extract_audio_ambience_cue(flow_0, bible, setting_id)
    setting_cue = _extract_setting_cue(flow_0, bible, setting_id)
    cam_cue = _extract_camera_directive(flow_0, "New Scene")
    light_cue = _extract_lighting_cue(flow_0, bible)
    framing_shot = tax_spec.default_framing

    # Category-accurate progressive blocking WITHOUT banned 'before-and-after relief'
    end_shot_cue = "holding @ProductAuthority steady in crisp center focus for the final second"
    if bp.scenes and bp.scenes[-1].shot_id:
        from src.taxonomy_and_formats import load_shot_library

        for sh in load_shot_library().get("shots", []):
            if sh["id"] == bp.scenes[-1].shot_id:
                end_shot_cue = sh["motion_cue"].replace("@ProductAuthority", "it")
                break

    if tax_spec.taxonomy_id in ("mainan", "bayi"):
        subj_block = (
            "adult Indonesian hands only bring @ProductAuthority into immediate focus in the first second (0-3s), "
            "demonstrate smooth edges and build details on a clean table (3-9s), "
            f"and finish by {end_shot_cue}, zero children in frame"
        )
    elif tax_spec.taxonomy_id == "pakaian":
        if effective_faceless:
            subj_block = (
                "natural adult Indonesian hands bring @ProductAuthority into focus in the first second (0-3s), "
                "lift the fabric edge gently to show cotton drape and neat collar stitching (3-9s), "
                f"and finish by {end_shot_cue}"
            )
        else:
            subj_block = (
                f"{avatar_lock} brings @ProductAuthority into immediate view in the first second (0-3s), "
                "lifts the fabric edge gently to show natural cotton drape and neat stitching while speaking to camera (3-9s), "
                f"and finishes warmly while {end_shot_cue}"
            )
    elif tax_spec.taxonomy_id == "outdoor" and "kursi" in bp.product_analysis.product_name.lower():
        if effective_faceless:
            subj_block = (
                "@ProductAuthority appears in immediate hero focus in the first second (0-3s), "
                "angled cleanly to highlight its backrest and grounded frame (3-9s), "
                "and rests steadily in open-air daylight"
            )
        else:
            subj_block = (
                f"{avatar_lock} sits comfortably on @ProductAuthority with product visible in the first second (0-3s), "
                "pats the sturdy side armrest calmly while explaining key criteria to camera (3-9s), "
                f"and finishes with a warm nod while {end_shot_cue}"
            )
    elif effective_faceless:
        subj_block = (
            f"@ProductAuthority enters immediate foreground focus in the first second (0-3s), "
            f"rotates gently to reveal authentic details and proportions (3-9s), "
            f"and settles cleanly into hero framing"
        )
    else:
        subj_block = (
            f"{avatar_lock} presents @ProductAuthority clearly in the first second facing camera (0-3s), "
            f"{tax_spec.low_risk_action_en.replace('@ProductAuthority', 'it')} while speaking naturally (3-9s), "
            f"and finishes with a genuine closing nod while {end_shot_cue}"
        )

    audio_line = _build_audio_sentence_en(
        vo_script_id=clean_vo,
        audio_strategy=effective_audio,
        is_faceless=effective_faceless,
        profile=profile,
        ambience_cue=ambience_cue,
        flow_action="New Scene",
    )

    raw = (
        f"Featuring {subj_block}, set in {setting_cue}. "
        f"Continuous {clip_sec}-second 9:16 vertical {framing_shot} with smooth continuous single-take pacing, "
        f"{cam_cue[0].lower()}{cam_cue[1:]}. {light_cue[0].upper()}{light_cue[1:]}, photorealistic UGC smartphone style. "
        f"{audio_line} {POSITIVE_CLEAN_FRAME_SUFFIX}"
    )
    return rewrite_negative_to_positive_prompt(sanitize_product_deformation_terms(raw))


def compose_ultimate_beat_prompts(
    bp: BlueprintResponse,
    profile: TalentSavedProfile | None = None,
    include_voice: bool = True,
) -> list[dict[str, Any]]:
    """Return per-clip Google Flow prompts calibrated strictly to the chosen Flow model & AudioStrategy."""
    effective_faceless = profile.is_faceless if profile is not None else False
    tax_spec = classify_product_taxonomy(bp.product_analysis.product_name, bp.product_analysis.category)
    avatar_lock = build_avatar_identity_lock_en(
        profile=profile,
        is_faceless=effective_faceless,
        taxonomy_id=tax_spec.taxonomy_id,
    )
    effective_audio = bp.audio_strategy if include_voice else AudioStrategy.REAL_VOICE
    bible = bp.flow_setup.locked_visual_bible_en
    setting_id = bp.product_analysis.recommended_setting_id
    beats: list[dict[str, Any]] = []

    from src.taxonomy_and_formats import load_shot_library

    shot_map = {s["id"]: s for s in load_shot_library().get("shots", [])}

    for sc in bp.scenes:
        uses_ing = sc.scene_number == 1 and sc.flow_model != FlowModelProfile.OMNI_1_2
        dur = validate_and_calibrate_flow_duration(
            vo_word_count=count_words(sc.vo_script_id),
            requested_duration_sec=sc.duration_sec,
            flow_model=sc.flow_model,
            uses_ingredients=uses_ing,
        )
        shot_spec = shot_map.get(sc.shot_id)
        prompt_en = compose_talking_voice_flow_prompt(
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
            shot_spec=shot_spec,
        )
        beats.append(
            {
                "scene_number": sc.scene_number,
                "role": sc.role,
                "flow_model": sc.flow_model.value,
                "duration_sec": dur,
                "flow_action": sc.flow_action,
                "shot_id": sc.shot_id,
                "action_risk_level": sc.action_risk_level,
                "continuity_note": sc.continuity_note,
                "vo_script_id": sc.vo_script_id,
                "on_screen_text_id": sc.on_screen_text_id,
                "prompt_en": prompt_en,
            }
        )
    return beats


def audit_commercial_story_pillars(bp: BlueprintResponse) -> dict[str, bool]:
    """Verify generated VO covers Hook/Attention, Buying Criteria/Need, Feature->Benefit->Proof, and CTA."""
    text = (
        " ".join(s.vo_script_id for s in bp.scenes)
        + " "
        + (bp.capcut_finishing.full_vo_script_id or "")
    ).lower()

    criteria_or_pain_words = (
        "cek",
        "sebelum beli",
        "kriteria",
        "penting",
        "perhatiin",
        "alasan",
        "sering",
        "kesel",
        "capek",
        "pegal",
        "ribet",
        "lengket",
        "menggumpal",
        "gerah",
        "butuh",
        "cari",
        "pov",
        "katanya",
        "nanya",
    )
    solution_usp_words = (
        "bantu",
        "nyaman",
        "ringan",
        "kokoh",
        "rapi",
        "praktis",
        "meresap",
        "stabil",
        "halus",
        "adem",
        "muat",
        "rapat",
        "fungsional",
        "memadukan",
        "dilengkapi",
        "dirancang",
        "ringkas",
        "enak",
        "simpel",
        "mudah",
        "presisi",
        "pas",
        "fungsi",
        "unggul",
    )
    detail_proof_re = re.compile(
        r"(?:\d|\b(?:persen|mili|ml|gram|kilo|kg|cm|bahan|katun|baja|kaca|niacinamide|ceramide|"
        r"tekstur|rangka|jahitan|kunci|lapisan|ukuran|kapasitas|pipet|saku|sandaran|sol|resleting)\b)",
        re.IGNORECASE,
    )
    cta_words = ("keranjang", "tautan", "komentar", "etalase", "cek")

    return {
        "emotion_pain": any(w in text for w in criteria_or_pain_words),
        "solution_usp": any(w in text for w in solution_usp_words),
        "detail_review": bool(detail_proof_re.search(text)),
        "before_after": True,  # Kept key for UI/backward compatibility; represents Routine/Context proof
        "cta": any(c in text for c in cta_words),
    }


def enforce_commercial_mechanisms(
    bp: BlueprintResponse,
    is_faceless: bool = False,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    profile: TalentSavedProfile | None = None,
    flow_model: FlowModelProfile | None = None,
    audio_strategy: AudioStrategy | None = None,
    video_goal: VideoGoal | None = None,
    ugc_format: UGCFormat | None = None,
    promo_data: PromoData | None = None,
    variation_index: int = 0,
    past_fingerprints: list[dict[str, Any]] | None = None,
) -> BlueprintResponse:
    """Deterministically enforce Flow Model limits, 15-Category Safety, Claim Ledger, Variation, & Positive Phrasing."""
    effective_faceless = profile.is_faceless if profile is not None else is_faceless
    is_hybrid_real = profile.is_hybrid_real if profile is not None else False
    effective_model = flow_model or bp.flow_model or FlowModelProfile.OMNI_1_2
    effective_audio = audio_strategy or bp.audio_strategy or (
        AudioStrategy.REAL_VOICE if is_hybrid_real else AudioStrategy.VEO_LIPSYNC
    )
    effective_goal = video_goal or bp.video_goal or VideoGoal.FAST_SALES

    tax_spec = classify_product_taxonomy(
        bp.product_analysis.product_name,
        bp.product_analysis.category,
        " ".join(bp.product_knowledge.technical_specs_and_materials),
    )

    recipe = select_variation_recipe(
        product_key=bp.product_analysis.product_name,
        variation_index=variation_index,
        scene_count=len(bp.scenes),
        taxonomy_spec=tax_spec,
        preferred_goal=effective_goal,
        preferred_format=ugc_format or bp.ugc_format,
        buyer_segment=profile.buyer_segment if profile else None,  # type: ignore[arg-type]
        past_fingerprints=past_fingerprints,
    )
    effective_format: UGCFormat = ugc_format or recipe["ugc_format"]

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
            "Hybrid Real (Direkomendasikan): Rekam 2–3 klip HP asli (tangan & tekstur produk + suara sendiri), gunakan Google Flow hanya untuk klip lifestyle/cutaway."
        )
    elif not effective_faceless:
        checklist.append(
            f"Ingredient 2 ({avatar_handle}): Upload foto wajah berizin milik sendiri (dewasa >=18 tahun, bukan persona dokter/nakes)."
        )
    if effective_model == FlowModelProfile.OMNI_1_2:
        checklist.append(
            "Model Google Flow: Pilih Gemini Omni Flash 1.2 (mendukung klip 3–15 detik dan konsistensi karakter/produk)."
        )
    else:
        checklist.append(
            "Model Google Flow: Pilih Veo 3.1 (Ingredients = 8 detik; sambung klip berikutnya lewat Save frame -> Start frame di Scenebuilder)."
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

    # Ensure data-backed CTA on final scene when no promo data supports urgency/social proof
    cta_sentence, _ = select_data_backed_cta(
        platform_mode=platform_mode,
        promo_data=promo_data,
        variation_seed=recipe["seed"],
    )

    fixed_scenes: list[FlowScene] = []
    shots_for_scenes = recipe["shots"]
    for idx, scene in enumerate(bp.scenes, start=1):
        shot_spec = shots_for_scenes[(idx - 1) % len(shots_for_scenes)]
        risk_lvl = shot_spec.get("risk_level", "low")
        resolved_action = _normalize_flow_action(
            raw_action=scene.flow_action,
            scene_idx=idx,
            prompt_en=scene.flow_prompt_en,
            flow_model=effective_model,
            risk_level=risk_lvl,
            is_hybrid_real=is_hybrid_real,
        )

        # Clean role names from legacy banned patterns
        role_clean = scene.role.strip()
        if "kelemahan produk lain" in role_clean.lower() or "kelemahan" in role_clean.lower():
            role_clean = "Kriteria Memilih"
        if tax_spec.is_sensitive and "before" in role_clean.lower():
            role_clean = "Rutinitas Pemakaian"

        raw_vo = scene.vo_script_id.strip()
        if idx == len(bp.scenes) and (promo_data is None or not promo_data.has_any_data):
            # Replace fake urgency / generic CTA if unbacked
            if re.search(
                r"\b(?:sering habis|stok|repeat order|beli sekarang di shopee)\b",
                raw_vo,
                flags=re.IGNORECASE,
            ):
                raw_vo = cta_sentence

        vo_clean = normalize_indonesian_speech_orthography(
            normalize_platform_terms(raw_vo, platform_mode=platform_mode)
        )
        uses_ing = idx == 1 and effective_model != FlowModelProfile.OMNI_1_2
        scene_dur = validate_and_calibrate_flow_duration(
            vo_word_count=count_words(vo_clean),
            requested_duration_sec=scene.duration_sec,
            flow_model=effective_model,
            uses_ingredients=uses_ing,
        )
        # Trim VO to strictly fit clip duration at 2.3 words/sec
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

        continuity = re.sub(r"\bJump\s+to\b", "Save frame -> Start frame", scene.continuity_note.strip(), flags=re.IGNORECASE)
        if not continuity:
            if resolved_action == "Real Phone Clip":
                continuity = "Rekam langsung dengan kamera HP di cahaya jendela alami untuk bukti otentik."
            elif idx == 1:
                continuity = "Klip pembuka di Google Flow memakai @ProductAuthority (produk terlihat di detik pertama)."
            elif resolved_action == "First + Last Frame":
                continuity = "Gunakan fitur Frames First + Last di Veo 3.1 agar perubahan posisi produk terkunci rapi."
            elif resolved_action == "Extend":
                continuity = f"Lanjut cepat dari frame terakhir Klip {idx - 1} lewat Extend (berjalan di Veo 3.1 Lite)."
            else:
                continuity = f"Pause Klip {idx - 1} di frame terakhir -> klik Save frame -> jadikan Start frame Klip {idx} di Scenebuilder."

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
                    "flow_model": effective_model,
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
            "Strategi Suara Asli (1 Sumber Suara): Klip Google Flow hanya berisi ambience ruangan. "
            "Rekam VO dengan suara Anda sendiri di HP/CapCut, nyalakan Auto-Caption di safe-zone atas-tengah, BGM tipis -22dB."
        )
    elif effective_audio == AudioStrategy.TTS_CAPCUT:
        pacing_note = (
            "Strategi TTS CapCut (1 Sumber Suara): Klip Google Flow tanpa dialog. "
            "Import vo_capcut.mp3 + .srt ke CapCut, BGM -22dB, dan WAJIB aktifkan label Konten AI."
        )
    else:
        pacing_note = (
            "Strategi Suara Google Flow (1 Sumber Suara): Gunakan langsung dialog dari klip Google Flow "
            "(JANGAN timpa TTS/VO ganda di CapCut). Rapikan jeda antar-klip dengan J-cut, pasang teks di safe-zone atas-tengah, BGM -22dB."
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
    strategy_summary = bp.strategy_summary_id.strip() or (
        f"Tujuan: {effective_goal.value} · Format: {fmt_spec.label_id} · Kategori: {tax_spec.label_id}\n"
        f"Model Flow: {effective_model.value} · Strategi Suara: {effective_audio.value} (1 sumber suara konsisten)\n"
        f"Lokasi & Vibe: {setting_id_label} · Outfit: {recipe['outfit_id']}"
    )

    upload_checklist = [
        "Aktifkan toggle resmi 'Konten Dihasilkan AI' (Shopee Video) / label 'AI-generated content' (TikTok Shop).",
        "Pastikan produk & varian warna/ukuran di keranjang 100% sama dengan yang tampil di video.",
        "Pastikan teks overlay berada di safe-zone atas-tengah (20% bawah & sisi kanan bebas tombol UI).",
        "Gunakan 1 sumber suara saja (jangan gabung dialog Veo dengan TTS CapCut).",
        "Tempel Pinned Comment berisi spek terverifikasi segera setelah video terbit.",
        "Jangan unggah file video identik ke banyak akun atau mengulang durasi & konteks sama di hari yang sama.",
    ]

    assembled = bp.model_copy(
        update={
            "strategy_summary_id": strategy_summary,
            "video_goal": effective_goal,
            "ugc_format": effective_format,
            "flow_model": effective_model,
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
    """Replace Scene 1 with a new anti-spam Hook and re-enforce Flow model & compliance rules."""
    new_scenes = list(bp.scenes)
    new_scenes[0] = payload.scene_1.model_copy(
        update={
            "scene_number": 1,
            "role": "Hook",
            "flow_model": bp.flow_model,
            "flow_action": "New Scene",
        }
    )
    if len(new_scenes) >= 2 and payload.scene_2_continuity_note.strip():
        clean_bridge = re.sub(
            r"\bJump\s+to\b",
            "Save frame -> Start frame",
            payload.scene_2_continuity_note.strip(),
            flags=re.IGNORECASE,
        )
        new_scenes[1] = new_scenes[1].model_copy(update={"continuity_note": clean_bridge})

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
        flow_model=bp.flow_model,
        audio_strategy=bp.audio_strategy,
        video_goal=bp.video_goal,
        ugc_format=bp.ugc_format,
        promo_data=promo_data,
    )
