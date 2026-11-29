"""Core engine enforcing Storyboard-First, Minimalist Anti-Halu Google Flow / Veo 3.1 Prompts & 3-Role Ingredients."""

from __future__ import annotations

import re
from typing import Any

from src.compliance import normalize_hashtags_in_caption, normalize_platform_terms
from src.schemas import (
    BlueprintResponse,
    FlowScene,
    PersonaStyle,
    PlatformMode,
    RegeneratedHookPayload,
    TalentPresence,
    TalentSavedProfile,
)

NEGATIVE_CONSTRAINT_SUFFIX = "No text overlays, no additional logos, no readable screens."
MAX_CORE_PROMPT_WORDS = 26
MAX_GRID_CORE_WORDS = 36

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
            r"\b(?:steel|metal|alumin(?:i)?um|wooden|plastic|tubular|rubber)\s+"
            r"(?:legs?|frame|cap|feet|posts?|bulb|collar)\b",
            re.IGNORECASE,
        ),
    ),
    ("structural-redescription", re.compile(r"\b(?:x-frame|foam\s+headrest)\b", re.IGNORECASE)),
    ("text-logo-redescription", re.compile(r"\bprinted\s+(?:logo|label|text|wordmark)\b", re.IGNORECASE)),
]

_NARRATIVE_ACTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "narrative-verb",
        re.compile(
            r"\b(?:walks?\s+toward|walking\s+toward|picks?\s+up|picking\s+up|"
            r"opens?(?:\s+the\s+(?:door|cap|pocket))?|opening(?:\s+the\s+(?:door|cap|pocket))?|"
            r"grabs?|unpacks?|twists?|rotates?|bends?|sits?\s+down|stands?\s+up)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "deformation-verb",
        re.compile(
            r"\b(?:folds?|folding|folded|unfolds?|unfolding|collaps(?:es?|ing|ed)|"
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
    tokens = [t for t in re.split(r"\s+", text.strip()) if re.search(r"\w", t)]
    return len(tokens)


def _trim_headline_words(text: str, max_words: int = 5) -> str:
    words = [w for w in text.strip().split() if w]
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words])


def detect_flow_prompt_hallucination_risks(text: str) -> list[str]:
    """Inspect a Google Flow prompt for SKILL.md anti-patterns (re-descriptions, narrative/deformation verbs)."""
    found: list[str] = []
    for label, pattern in (*_PRODUCT_REDESCRIPTION_PATTERNS, *_NARRATIVE_ACTION_PATTERNS):
        if pattern.search(text):
            found.append(label)
    return found


def sanitize_product_deformation_terms(prompt_en: str) -> str:
    """Strip brackets, double quotes, and Western appearance tokens."""
    out = (prompt_en or "").replace('"', "")
    out = _BRACKET_PREFIX_RE.sub("", out)
    out = out.replace("[", "").replace("]", "")

    for pattern, repl in _WESTERN_REPLACEMENTS:
        out = pattern.sub(repl, out)

    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r",\s*,+", ", ", out)
    out = re.sub(r"\.\s*\.+", ".", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    return out.strip()


def _parse_avatar_handle_and_traits(raw_tag: str) -> tuple[str, str]:
    """Extract standalone Google Flow handle (default `@me`) and optional concise extra traits."""
    raw = (raw_tag or "").strip()
    if not raw:
        return "@me", ""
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
    """Replace generic creator/talent nouns with standalone `handle` and ensure space-bounded tags."""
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
) -> str:
    """Return a concise positive Indonesian avatar/hands phrase for minimalist Veo prompts."""
    if is_faceless:
        return "natural Indonesian hands only"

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

    if extra_traits:
        return f"{base}, {extra_traits}"
    return base


def _extract_camera_directive(text: str, flow_action: str) -> str:
    low = text.lower()
    if "extreme close-up" in low or "macro" in low:
        return "Locked-off macro close-up"
    if "dolly" in low:
        return "Smooth continuous dolly-in shot"
    if "tracking" in low or "orbit" in low or "arc" in low or "pan" in low:
        return "Slow tracking shot"
    if "pull-back" in low or "wide" in low or "zoom out" in low:
        return "Gentle pull-back shot"
    if "push-in" in low or flow_action == "Extend":
        return "Gentle push-in shot"
    return "Locked-off static camera shot"


def _extract_lighting_cue(text: str, visual_bible_en: str) -> str:
    combined = f"{text} {visual_bible_en}".lower()
    if "twilight" in combined:
        return "warm twilight light"
    if "afternoon" in combined or "golden" in combined or "grass" in combined or "outdoor" in combined:
        return "warm afternoon outdoor light"
    if "morning" in combined or "window" in combined:
        return "soft morning window light"
    if "studio" in combined or "pedestal" in combined:
        return "warm directional studio light"
    return "soft natural indoor light"


def _strip_existing_negative_tail(text: str) -> str:
    cleaned = re.sub(
        r"\s*No text overlays,\s*no additional logos,\s*no readable screens\.?\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
    cleaned = re.sub(r"\s*Audio:\s*.*$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()
    return cleaned.rstrip(" .")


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
) -> str:
    """Enforce Minimalist Anti-Halu Formula (<= 35 words, target < 30 words) deterministically & idempotently."""
    sanitized = sanitize_product_deformation_terms(prompt_en)
    core_body = _strip_existing_negative_tail(sanitized)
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

    if (
        has_product_tag
        and has_avatar_tag
        and has_extend_lead
        and not risks
        and count_words(core_body) <= MAX_CORE_PROMPT_WORDS
    ):
        return f"{core_body}. {NEGATIVE_CONSTRAINT_SUFFIX}"

    cam_cue = _extract_camera_directive(core_body, flow_action)
    light_cue = _extract_lighting_cue(core_body, visual_bible_en)
    avatar_part = " as the exact product" if is_faceless else f" with {avatar_lock_en}"

    if flow_action == "Extend":
        condensed_core = (
            f"Seamless continuation from the previous frame, {cam_cue[0].lower()}{cam_cue[1:]}. "
            f"Keep @ProductAuthority{avatar_part}, {light_cue}"
        )
    else:
        condensed_core = f"Use @ProductAuthority{avatar_part}. {cam_cue}, {light_cue}"

    condensed_core = re.sub(r"[ \t]{2,}", " ", condensed_core).strip(" .")
    return f"{condensed_core}. {NEGATIVE_CONSTRAINT_SUFFIX}"


def _normalize_start_to_end_prompt(raw_prompt: str, is_faceless: bool, avatar_lock_en: str) -> str:
    cleaned = _strip_existing_negative_tail(sanitize_product_deformation_terms(raw_prompt))
    if (
        "@ProductAuthority" in cleaned
        and not detect_flow_prompt_hallucination_risks(cleaned)
        and count_words(cleaned) <= MAX_CORE_PROMPT_WORDS
    ):
        return f"{cleaned}. {NEGATIVE_CONSTRAINT_SUFFIX}"

    subject_part = "@ProductAuthority" if is_faceless else f"@ProductAuthority with {avatar_lock_en}"
    return (
        f"Locked-off static camera transition using start and end frame with {subject_part}. "
        f"Seamless lighting shift to warm sunlight. {NEGATIVE_CONSTRAINT_SUFFIX}"
    )


def _normalize_storyboard_grid_prompt(
    raw_prompt: str,
    layout: str,
    is_faceless: bool,
    avatar_handle: str,
    avatar_lock_en: str,
    visual_bible_en: str,
) -> str:
    """Enforce clean Nano Banana Contact Sheet Grid prompt tagging @ProductAuthority & @me."""
    sanitized = sanitize_product_deformation_terms(raw_prompt)
    core_body = _strip_existing_negative_tail(sanitized)
    if not is_faceless:
        core_body = _bind_avatar_handle_in_segment(core_body, avatar_handle)

    has_product_tag = bool(re.search(r"(?:^|(?<=\s))@ProductAuthority(?=$|[\s.,;:!?])", core_body))
    has_avatar_tag = is_faceless or (
        bool(re.search(rf"(?:^|(?<=\s)){re.escape(avatar_handle)}(?=$|[\s'.,;:!?])", core_body))
        and "indonesian" in core_body.lower()
    )
    has_layout = layout.lower() in core_body.lower()
    if (
        has_product_tag
        and has_avatar_tag
        and has_layout
        and not detect_flow_prompt_hallucination_risks(core_body)
        and count_words(core_body) <= MAX_GRID_CORE_WORDS
    ):
        return f"{core_body}. {NEGATIVE_CONSTRAINT_SUFFIX}"

    light_cue = _extract_lighting_cue(core_body, visual_bible_en)
    avatar_part = " cleanly" if is_faceless else f" with {avatar_lock_en}"
    return (
        f"Clean {layout} vertical storyboard contact sheet grid of 9:16 panels. "
        f"Use @ProductAuthority{avatar_part}, uniform framing and {light_cue} across all panels. "
        f"{NEGATIVE_CONSTRAINT_SUFFIX}"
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
    """Enforce concise 9:16 Nano Banana keyframe prompt anchored to @ProductAuthority / Master Frame."""
    sanitized = sanitize_product_deformation_terms(raw_prompt)
    core_body = _strip_existing_negative_tail(sanitized)
    if not is_faceless:
        core_body = _bind_avatar_handle_in_segment(core_body, avatar_handle)

    has_product_tag = bool(re.search(r"(?:^|(?<=\s))@ProductAuthority(?=$|[\s.,;:!?])", core_body))
    has_avatar_tag = is_faceless or (
        bool(re.search(rf"(?:^|(?<=\s)){re.escape(avatar_handle)}(?=$|[\s'.,;:!?])", core_body))
        and "indonesian" in core_body.lower()
    )
    if (
        core_body
        and has_product_tag
        and has_avatar_tag
        and not detect_flow_prompt_hallucination_risks(core_body)
        and count_words(core_body) <= MAX_CORE_PROMPT_WORDS
    ):
        return f"{core_body}. {NEGATIVE_CONSTRAINT_SUFFIX}"

    light_cue = _extract_lighting_cue(flow_prompt_en, visual_bible_en)
    avatar_part = "" if is_faceless else f" with {avatar_lock_en}"
    role_low = role.lower()
    flow_low = flow_prompt_en.lower()

    if scene_idx == 1:
        lead = "Photorealistic 9:16 Master Frame still"
    elif "macro" in flow_low or "bedah spek" in role_low or "demo" in role_low:
        lead = "Photorealistic 9:16 macro keyframe from Master Frame"
    elif "cta" in role_low:
        lead = "Photorealistic 9:16 closing hero keyframe from Master Frame"
    else:
        lead = "Photorealistic 9:16 interaction keyframe from Master Frame"

    return f"{lead}. Use @ProductAuthority{avatar_part}, {light_cue}. {NEGATIVE_CONSTRAINT_SUFFIX}"


def _normalize_flow_action(raw_action: str, scene_idx: int, prompt_en: str) -> str:
    """Normalize Google Flow Scene Builder action to 'New Scene', 'Extend', or 'Jump to'."""
    if scene_idx == 1:
        return "New Scene"

    low = raw_action.strip().lower()
    if low == "extend":
        return "Extend"
    if low in ("jump to", "jumpto", "jump"):
        return "Jump to"

    p_low = prompt_en.lower()
    if any(kw in p_low for kw in ("macro", "extreme close-up", "cut to", "hero closing", "pedestal", "podium")):
        return "Jump to"
    return "Extend"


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
    words_per_sec: float = 2.85,
) -> tuple[int, float, str]:
    """Estimate Indonesian UGC spoken duration and return `(word_count, est_seconds, status)`."""
    wc = count_words(vo_text)
    if wc <= 0:
        return 0, 0.0, "terlalu_pendek"
    est_sec = round(wc / max(1.0, words_per_sec), 1)
    if wc < 30:
        return wc, est_sec, "terlalu_pendek"
    if wc > 43:
        return wc, est_sec, "terlalu_panjang"
    return wc, est_sec, "pas"


_OUTDOOR_ENV_PATTERN = re.compile(
    r"\b(?:outdoor|patio|terrace|teras|taman|garden|balcony|balkon|camping|pantai|beach|halaman|luar ruangan|courtyard|park|street|golden hour)\b",
    re.IGNORECASE,
)

_SEATING_PRODUCT_PATTERN = re.compile(
    r"\b(?:kursi|chair|sofa|bangku|stool|bench)\b",
    re.IGNORECASE,
)

_LARGE_OR_WEARABLE_PRODUCT_PATTERN = re.compile(
    r"\b(?:meja|table|kasur|matras|rak|lemari|tas|ransel|backpack|koper|luggage|jaket|jacket|baju|kaos|kemeja|dress|gamis|sepatu|shoes|sandal|stroller|sepeda|tenda|tent)\b",
    re.IGNORECASE,
)

_SKINCARE_BEAUTY_PATTERN = re.compile(
    r"\b(?:serum|skincare|sunscreen|moisturizer|toner|parfum|perfume|lip|cushion|cream|lotion|cleanser|shampoo|sabun)\b",
    re.IGNORECASE,
)

_HANDHELD_UTILITY_PATTERN = re.compile(
    r"\b(?:tumbler|botol|blender|tws|earbuds|headset|powerbank|charger|kipas|fan|senter|panci|wajan|vacuum|lampu)\b",
    re.IGNORECASE,
)


def _extract_audio_ambience_cue(text: str, visual_bible_en: str = "", setting_id: str = "") -> str:
    """Match background ambience to the visual setting so outdoor scenes never emit indoor room tone."""
    combined = f"{text} {visual_bible_en} {setting_id}".strip()
    if _OUTDOOR_ENV_PATTERN.search(combined):
        return "subtle natural outdoor breeze ambience"
    return "subtle natural indoor room ambience"


def _extract_setting_cue(text: str, visual_bible_en: str = "", setting_id: str = "") -> str:
    """Return a clean English setting phrase for the 6-part Google Flow formula without material-part triggers."""
    combined = f"{text} {visual_bible_en} {setting_id}".lower()
    if any(k in combined for k in ("camping", "grass", "rumput", "tenda", "park")):
        return "a spacious green outdoor camping lawn with soft natural bokeh"
    if _OUTDOOR_ENV_PATTERN.search(combined):
        return "a sunlit Indonesian outdoor patio terrace with soft natural bokeh"
    if any(k in combined for k in ("vanity", "meja rias", "bedroom", "kamar", "skincare", "mirror")):
        return "a bright minimalist Indonesian home vanity area with soft bokeh"
    if any(k in combined for k in ("kitchen", "dapur", "counter")):
        return "a clean bright minimalist Indonesian kitchen counter"
    if any(k in combined for k in ("studio", "pedestal")):
        return "a clean modern minimalist studio setting with soft depth of field"
    return "a bright natural Indonesian home living space with soft bokeh"


def _resolve_product_framing_and_blocking(
    product_name: str,
    category: str,
    avatar_lock_en: str,
) -> tuple[str, str]:
    """Select framing distance and deformation-safe physical blocking suited to the product scale."""
    combined = f"{product_name} {category}".strip()
    if _SEATING_PRODUCT_PATTERN.search(combined):
        return (
            "medium shot",
            f"{avatar_lock_en} sits comfortably on @ProductAuthority facing the camera with face and lip movements clearly visible, "
            "shifting naturally from leaning slightly forward with relatable empathy (0-4s), "
            "to confidently patting its sturdy side support to show stability (4-10s), "
            "to leaning back comfortably with satisfied before-and-after relief and gesturing subtly toward the bottom-left screen (10-15s)",
        )
    if _LARGE_OR_WEARABLE_PRODUCT_PATTERN.search(combined):
        return (
            "medium shot",
            f"{avatar_lock_en} showcases @ProductAuthority in clear view while facing the camera with mouth clearly visible, "
            "shifting naturally from relatable empathy (0-4s), "
            "to focused tactile hand inspection of its sturdy construction (4-10s), "
            "to satisfied before-and-after relief while gesturing subtly toward the bottom-left screen (10-15s)",
        )
    if _SKINCARE_BEAUTY_PATTERN.search(combined):
        return (
            "medium close-up",
            f"{avatar_lock_en} holds @ProductAuthority steadily near shoulder height facing the camera with face and mouth clearly visible, "
            "shifting expression smoothly from relatable empathy (0-4s), "
            "to a gentle wrist tilt catching natural light on the packaging for focused detail showcase (4-10s), "
            "to satisfied before-and-after relief and warm closing smile gesturing subtly toward the bottom-left screen (10-15s)",
        )
    if _HANDHELD_UTILITY_PATTERN.search(combined):
        return (
            "medium close-up",
            f"{avatar_lock_en} holds @ProductAuthority steadily at chest height facing the camera with face and mouth clearly visible, "
            "shifting smoothly from relatable empathy (0-4s), "
            "to a light reassuring tap on its outer body for focused detail showcase (4-10s), "
            "to satisfied before-and-after relief and warm closing smile gesturing subtly toward the bottom-left screen (10-15s)",
        )
    return (
        "medium close-up",
        f"{avatar_lock_en} presents @ProductAuthority to camera with face and mouth clearly visible, "
        "shifting expression naturally from relatable empathy (0-4s), "
        "to focused product detail showcase (4-10s), "
        "to satisfied before-and-after relief and warm closing smile (10-15s)",
    )


def _dedupe_vo_sentences(vo_chunks: list[str]) -> str:
    """Remove duplicate or heavily overlapping VO sentences across scenes so 15s scripts stay crisp."""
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


def _calibrate_scene_duration_sec(vo_script_id: str, role: str, raw_duration: int = 5) -> int:
    """Calibrate flexible clip duration (2-8s) to match natural spoken script length & narrative beat."""
    wc = count_words(vo_script_id)
    r_low = (role or "").lower()
    if wc <= 0:
        return max(2, min(8, raw_duration))

    est = max(2, min(8, round(wc / 2.7)))
    if "hook" in r_low or "cta" in r_low:
        return max(2, min(4, est))
    if any(k in r_low for k in ("solution", "solusi", "bedah", "demo", "feature", "fitur")):
        return max(5, min(8, est + 1))
    if any(k in r_low for k in ("problem", "painful", "before", "after", "benefit", "objection")):
        return max(4, min(6, est))
    return est


def _extract_feature_visual_focus_en(
    vo_script_id: str,
    product_name: str = "",
    category: str = "",
    is_faceless: bool = False,
) -> str:
    """Map spoken Indonesian product features into safe, non-deforming visual focus cues without extra @tags."""
    vo_low = (vo_script_id or "").lower()
    if not vo_low:
        return ""
    is_seating = bool(_SEATING_PRODUCT_PATTERN.search(f"{product_name} {category}"))

    if re.search(r"\b(?:saku|kantong|kompartemen|slot|penyimpanan)\b", vo_low):
        return (
            "angled subtly to highlight its practical side storage compartment"
            if is_faceless
            else "gesturing calmly toward its practical side storage compartment in clear view"
        )
    if re.search(r"\b(?:posisi|sandaran|rebah|punggung|leher|bantal)\b", vo_low):
        return (
            "angled cleanly along its supportive backrest contour showing relaxed ergonomic posture"
            if is_faceless
            else "leaning comfortably against its supportive backrest to show relaxed posture"
        )
    if re.search(r"\b(?:lebar|sentimeter|cm|kilo|kg|beban|rangka|kokoh|stabil)\b", vo_low):
        if is_faceless:
            return "framed in balanced three-quarter perspective highlighting its spacious proportions and sturdy grounded stance"
        if is_seating:
            return "centered with generous room while firmly patting its sturdy side support to show stability"
        return "gently tapping its sturdy side support to prove solid daily durability"
    if re.search(r"\b(?:meresap|tekstur|cair|niacinamide|ceramide|ringan|lengket|lembap|pipet|dosis|tetes)\b", vo_low):
        return (
            "with soft light sweeping smoothly across its clean finish to convey lightweight daily comfort"
            if is_faceless
            else "with a gentle wrist tilt catching soft light to emphasize lightweight comfortable use"
        )
    if re.search(r"\b(?:baterai|mah|tahan\s+panas|dingin|vakum|bocor|anti\s+air|waterproof|watt|port|usb)\b", vo_low):
        return (
            "tracking smoothly across its clean sealed top area and balanced silhouette"
            if is_faceless
            else "gesturing calmly along its silhouette and sealed top area to emphasize reliable all-day performance"
        )
    return ""


def _build_role_visual_action_en(
    role: str,
    product_name: str,
    category: str,
    avatar_lock_en: str,
    is_faceless: bool,
    vo_script_id: str = "",
) -> str:
    """Build crisp, deformation-safe 6-part Subject + Specific Action phrase tailored to beat & product scale."""
    r_low = (role or "").lower()
    combined = f"{product_name} {category}".strip()
    is_seating = bool(_SEATING_PRODUCT_PATTERN.search(combined))
    is_large = bool(_LARGE_OR_WEARABLE_PRODUCT_PATTERN.search(combined))
    is_skincare = bool(_SKINCARE_BEAUTY_PATTERN.search(combined))
    is_utility = bool(_HANDHELD_UTILITY_PATTERN.search(combined))

    feature_focus = _extract_feature_visual_focus_en(
        vo_script_id=vo_script_id,
        product_name=product_name,
        category=category,
        is_faceless=is_faceless,
    )

    if is_faceless:
        if "hook" in r_low:
            return (
                "@ProductAuthority stands crisply in clean hero focus capturing immediate buyer attention "
                "with natural ambient light glint across its outer finish"
            )
        if any(k in r_low for k in ("problem", "painful")):
            return (
                "@ProductAuthority stays cleanly anchored in foreground perspective while subtle natural surroundings "
                "contrast everyday cramped discomfort with sturdy ergonomic poise"
            )
        if any(k in r_low for k in ("solution", "solusi", "bedah", "demo", "feature", "fitur", "objection")):
            if feature_focus:
                return f"@ProductAuthority is showcased cleanly in crisp view, {feature_focus}"
            return (
                "@ProductAuthority is showcased cleanly from an elevated tactile angle highlighting its signature ergonomics, "
                "supportive contours, and practical everyday construction without visual distortion"
            )
        if any(k in r_low for k in ("before", "after", "benefit")):
            return (
                "@ProductAuthority rests stably in relaxed after-use lifestyle harmony showing calm everyday comfort "
                "and effortless usability"
            )
        if "cta" in r_low:
            return (
                "@ProductAuthority takes clean closing hero prominence inviting viewers smoothly toward the product basket"
            )
        return (
            "@ProductAuthority is showcased cleanly with natural Indonesian hands only demonstrating steady everyday comfort"
        )

    # Non-faceless Avatar mode (always keep standalone space-bounded @me + 1x @ProductAuthority)
    if "hook" in r_low:
        if is_seating:
            return (
                f"{avatar_lock_en} sits effortlessly on @ProductAuthority facing camera with sharp eye contact, "
                "leaning forward slightly with an intrigued, scroll-stopping expression while face and lips remain clearly visible"
            )
        return (
            f"{avatar_lock_en} raises @ProductAuthority crisply toward camera at chest height with expressive eye contact, "
            "face and mouth clearly visible"
        )
    if any(k in r_low for k in ("problem", "painful")):
        if is_seating:
            return (
                f"{avatar_lock_en} sits on @ProductAuthority facing camera with empathetic nodding and relatable posture frustration "
                "as if remembering flimsy ordinary alternatives, mouth clearly visible"
            )
        return (
            f"{avatar_lock_en} holds @ProductAuthority beside face with a relatable empathetic sigh contrasting everyday hassle, "
            "mouth clearly visible"
        )
    if any(k in r_low for k in ("solution", "solusi", "bedah", "demo", "feature", "fitur", "objection")):
        if feature_focus:
            if is_seating:
                return (
                    f"{avatar_lock_en} rests comfortably on @ProductAuthority in clear view, {feature_focus}, "
                    "while explaining the feature calmly to camera"
                )
            return f"{avatar_lock_en} presents @ProductAuthority clearly to camera, {feature_focus}, mouth clearly visible"
        if is_seating:
            return (
                f"{avatar_lock_en} sits comfortably on @ProductAuthority and firmly pats its sturdy side support "
                "and wide contoured seat in clear view while explaining features calmly to camera"
            )
        if is_skincare:
            return (
                f"{avatar_lock_en} holds @ProductAuthority steadily near shoulder height with a gentle wrist tilt catching soft light "
                "to highlight label and applicator details clearly"
            )
        if is_utility or is_large:
            return (
                f"{avatar_lock_en} taps the sturdy outer body of @ProductAuthority reassuringly with one hand "
                "to demonstrate practical construction and proportions clearly to camera"
            )
        return f"{avatar_lock_en} tilts @ProductAuthority gently in clear focus to showcase key design details cleanly"
    if any(k in r_low for k in ("before", "after", "benefit")):
        if is_seating:
            return (
                f"{avatar_lock_en} leans back comfortably into @ProductAuthority with visibly relaxed shoulders "
                "and a satisfied before-and-after relief smile while speaking to camera"
            )
        return (
            f"{avatar_lock_en} holds @ProductAuthority calmly with a reassured, relieved after-use smile "
            "confirming effortless daily comfort to camera"
        )
    if "cta" in r_low:
        if is_seating:
            return (
                f"{avatar_lock_en} relaxes warmly on @ProductAuthority with a genuine closing smile "
                "and gestures subtly toward the bottom-left screen"
            )
        return (
            f"{avatar_lock_en} holds @ProductAuthority neatly in frame with a warm closing smile "
            "and gestures subtly toward the bottom-left screen"
        )

    return f"{avatar_lock_en} calmly presents @ProductAuthority to camera, face and mouth clearly visible"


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
) -> str:
    """Build commercial-grade Google Flow prompt in 6-part official order with clean lip-sync and isolated audio."""
    clean_vo = normalize_indonesian_speech_orthography(vo_script_id)
    if not clean_vo:
        return minimal_prompt

    cam_cue = _extract_camera_directive(minimal_prompt, "New Scene")
    light_cue = _extract_lighting_cue(minimal_prompt, visual_bible_en)
    ambience_cue = _extract_audio_ambience_cue(minimal_prompt, visual_bible_en, setting_id)
    setting_cue = _extract_setting_cue(minimal_prompt, visual_bible_en, setting_id)
    dur_clause = f"Single continuous {duration_sec}-second " if duration_sec else ""
    action_en = _build_role_visual_action_en(
        role=scene_role,
        product_name=product_name,
        category=category,
        avatar_lock_en=avatar_lock_en,
        is_faceless=is_faceless,
        vo_script_id=clean_vo,
    )

    if is_faceless:
        return (
            f"Featuring {action_en}, set in {setting_cue}. "
            f"{dur_clause}9:16 vertical {framing_shot}, {cam_cue[0].lower()}{cam_cue[1:]}. "
            f"{light_cue[0].upper()}{light_cue[1:]}, photorealistic UGC smartphone style. "
            f"Audio: Clear natural native Indonesian voiceover explains warmly at moderate pace: "
            f"'{clean_vo}'. Clean isolated voiceover audio, no background music, {ambience_cue} only. "
            f"{NEGATIVE_CONSTRAINT_SUFFIX}"
        )

    return (
        f"Featuring {action_en}, set in {setting_cue}. "
        f"{dur_clause}9:16 vertical {framing_shot}, {cam_cue[0].lower()}{cam_cue[1:]}. "
        f"{light_cue[0].upper()}{light_cue[1:]}, photorealistic UGC smartphone style. "
        f"Audio: Speaks clearly in a natural native Indonesian voice and accent at moderate conversational pace: "
        f"'{clean_vo}'. Clean isolated dialogue audio, no background music, {ambience_cue} only. "
        f"{NEGATIVE_CONSTRAINT_SUFFIX}"
    )


def compose_full_15s_flow_prompt(
    bp: BlueprintResponse,
    profile: TalentSavedProfile | None = None,
    include_voice: bool = True,
    override_vo_id: str | None = None,
) -> str:
    """Build single-clip 15-second prompt in 6-part official order with native Indonesian lip-sync and zero looping."""
    effective_faceless = profile.is_faceless if profile is not None else False
    avatar_lock = build_avatar_identity_lock_en(profile=profile, is_faceless=effective_faceless)
    flow_0 = bp.scenes[0].flow_prompt_en
    vo_sources = (
        [override_vo_id.strip()]
        if (override_vo_id is not None and override_vo_id.strip())
        else [s.vo_script_id for s in bp.scenes[:3]]
    )
    deduped_vo = _dedupe_vo_sentences(vo_sources)
    clean_15s_vo = normalize_indonesian_speech_orthography(deduped_vo)
    ambience_cue = _extract_audio_ambience_cue(
        flow_0,
        bp.flow_setup.locked_visual_bible_en,
        bp.product_analysis.recommended_setting_id,
    )
    setting_cue = _extract_setting_cue(
        flow_0,
        bp.flow_setup.locked_visual_bible_en,
        bp.product_analysis.recommended_setting_id,
    )
    cam_cue = _extract_camera_directive(flow_0, "New Scene")
    light_cue = _extract_lighting_cue(flow_0, bp.flow_setup.locked_visual_bible_en)
    framing_shot, blocking_en = _resolve_product_framing_and_blocking(
        product_name=bp.product_analysis.product_name,
        category=bp.product_analysis.category,
        avatar_lock_en=avatar_lock,
    )

    faceless_blocking = (
        "@ProductAuthority appears in a clean progressive visual showcase from hero reveal (0-4s), "
        "to tactile detail check of its signature ergonomic contours (4-10s), "
        "to serene after-use lifestyle framing (10-15s)"
    )

    if not include_voice or not clean_15s_vo:
        subj_block = faceless_blocking if effective_faceless else blocking_en
        return (
            f"Featuring {subj_block}, set in {setting_cue}. "
            f"Single continuous 15-second 9:16 vertical {framing_shot} with smooth pacing and no looping, "
            f"{cam_cue[0].lower()}{cam_cue[1:]}. {light_cue[0].upper()}{light_cue[1:]}, photorealistic UGC smartphone style. "
            f"Audio: {ambience_cue} only, no background music. {NEGATIVE_CONSTRAINT_SUFFIX}"
        )

    if effective_faceless:
        return (
            f"Featuring {faceless_blocking}, set in {setting_cue}. "
            f"Single continuous 15-second 9:16 vertical {framing_shot} with smooth pacing and no looping, "
            f"{cam_cue[0].lower()}{cam_cue[1:]}. {light_cue[0].upper()}{light_cue[1:]}, photorealistic UGC smartphone style. "
            f"Audio: Clear natural native Indonesian voiceover speaks continuously at moderate pace: "
            f"'{clean_15s_vo}'. Clean isolated voiceover audio, no background music, {ambience_cue} only. "
            f"{NEGATIVE_CONSTRAINT_SUFFIX}"
        )

    persona = profile.persona if profile is not None else PersonaStyle.SANTAI
    if persona == PersonaStyle.ANTUSIAS:
        pace_cue = "at an energetic engaging conversational pace"
    elif persona == PersonaStyle.ELEGAN:
        pace_cue = "at a calm, polished conversational pace"
    else:
        pace_cue = "at a relaxed conversational pace"

    return (
        f"Featuring {blocking_en}, set in {setting_cue}. "
        f"Single continuous 15-second 9:16 vertical {framing_shot} with smooth pacing and no looping, "
        f"{cam_cue[0].lower()}{cam_cue[1:]}. {light_cue[0].upper()}{light_cue[1:]}, photorealistic UGC smartphone style. "
        f"Audio: Speaks continuously in a natural native Indonesian voice and accent {pace_cue}: "
        f"'{clean_15s_vo}'. Clean isolated dialogue audio, no background music, {ambience_cue} only. "
        f"{NEGATIVE_CONSTRAINT_SUFFIX}"
    )


def compose_ultimate_beat_prompts(
    bp: BlueprintResponse,
    profile: TalentSavedProfile | None = None,
    include_voice: bool = True,
) -> list[dict[str, Any]]:
    """Return flexible per-beat Google Flow prompts calibrated naturally to each scene's script duration."""
    effective_faceless = profile.is_faceless if profile is not None else False
    avatar_lock = build_avatar_identity_lock_en(profile=profile, is_faceless=effective_faceless)
    framing_shot, _ = _resolve_product_framing_and_blocking(
        product_name=bp.product_analysis.product_name,
        category=bp.product_analysis.category,
        avatar_lock_en=avatar_lock,
    )
    bible = bp.flow_setup.locked_visual_bible_en
    setting_id = bp.product_analysis.recommended_setting_id
    beats: list[dict[str, Any]] = []

    for sc in bp.scenes:
        dur = _calibrate_scene_duration_sec(sc.vo_script_id, sc.role, sc.duration_sec)
        if include_voice and sc.vo_script_id.strip():
            prompt_en = compose_talking_voice_flow_prompt(
                minimal_prompt=sc.flow_prompt_en,
                vo_script_id=sc.vo_script_id,
                avatar_lock_en=avatar_lock,
                is_faceless=effective_faceless,
                visual_bible_en=bible,
                framing_shot=framing_shot,
                setting_id=setting_id,
                scene_role=sc.role,
                duration_sec=dur,
                product_name=bp.product_analysis.product_name,
                category=bp.product_analysis.category,
            )
        else:
            prompt_en = sc.flow_prompt_en
        beats.append(
            {
                "scene_number": sc.scene_number,
                "role": sc.role,
                "duration_sec": dur,
                "flow_action": sc.flow_action,
                "continuity_note": sc.continuity_note,
                "vo_script_id": sc.vo_script_id,
                "prompt_en": prompt_en,
            }
        )
    return beats


def audit_commercial_story_pillars(bp: BlueprintResponse) -> dict[str, bool]:
    """Verify generated VO covers Emotion/Pain, Solution USP, Detail Review, Before/After, and CTA."""
    text = (
        " ".join(s.vo_script_id for s in bp.scenes)
        + " "
        + (bp.capcut_finishing.full_vo_script_id or "")
    ).lower()

    emotion_pain_words = (
        "capek",
        "kesel",
        "kesal",
        "ribet",
        "pegel",
        "pegal",
        "gerah",
        "lengket",
        "menggumpal",
        "nyesel",
        "frustrasi",
        "repot",
        "takut",
        "bingung",
        "bosan",
        "kusam",
        "goyang",
        "boros",
        "susah",
        "perih",
        "masalah",
        "berat",
        "males",
        "kaget",
        "ringkih",
        "was-was",
        "padahal",
    )
    solution_usp_words = (
        "solusi",
        "solusinya",
        "unggul",
        "keunggulan",
        "bantu",
        "beres",
        "nyelametin",
        "meresap",
        "kokoh",
        "ringkas",
        "aman",
        "nyaman",
        "awet",
        "praktis",
        "cepat",
        "rapi",
        "memadukan",
        "dilengkapi",
        "ringan",
        "optimal",
        "stabil",
        "empuk",
        "solid",
    )
    detail_review_re = re.compile(
        r"(?:\d|\b(?:persen|mili|gram|kilo|detik|menit|bahan|baja|kaca|niacinamide|ceramide|"
        r"water-base|cair|tekstur|rangka|jahitan|pengunci|lapisan|ukuran|kapasitas|formula|pipet|dosis)\b)",
        re.IGNORECASE,
    )
    before_words = ("dulu", "sebelum", "tadinya", "awalnya", "biasanya", "semenjak")
    after_words = ("sekarang", "sesudah", "setelah", "jadinya", "beda", "berubah", "langsung", "akhirnya")
    cta_words = ("keranjang", "tautan", "cek bawah", "klik", "checkout")

    return {
        "emotion_pain": any(w in text for w in emotion_pain_words),
        "solution_usp": any(w in text for w in solution_usp_words),
        "detail_review": bool(detail_review_re.search(text)),
        "before_after": any(b in text for b in before_words) and any(a in text for a in after_words),
        "cta": any(c in text for c in cta_words),
    }


def enforce_commercial_mechanisms(
    bp: BlueprintResponse,
    is_faceless: bool = False,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    profile: TalentSavedProfile | None = None,
) -> BlueprintResponse:
    """Deterministically enforce Storyboard-First, Minimalist Anti-Halu Flow prompts, & Platform Safety."""
    effective_faceless = profile.is_faceless if profile is not None else is_faceless
    avatar_handle, _ = _parse_avatar_handle_and_traits(
        profile.avatar_flow_tag if profile else "@me"
    )
    avatar_lock = build_avatar_identity_lock_en(profile=profile, is_faceless=effective_faceless)
    bible = sanitize_product_deformation_terms(bp.flow_setup.locked_visual_bible_en.strip())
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

    if effective_faceless:
        checklist = [
            "Ingredient 1 — @ProductAuthority: Upload foto produk bersih berlatar polos (pastikan ujung kaki/alas produk utuh)",
            f"Storyboard Grid ({grid_layout}) — Generate gambar keyframe dulu di Nano Banana / Flow Image Mode lalu Auto-Split",
            "Frames to Video — Masukkan keyframe hasil Auto-Split ke Start Frame di Google Flow + tempel prompt gerak < 35 kata",
        ]
    else:
        checklist = [
            "Ingredient 1 — @ProductAuthority: Upload foto produk bersih (ujung kaki/alas utuh, latar polos)",
            f"Storyboard Grid ({grid_layout}) — Generate keyframe bersama {avatar_handle} di Nano Banana dulu sebelum render video",
            "Frames to Video — Pasang keyframe hasil Auto-Split ke Start Frame agar bentuk kaki produk & wajah tidak berubah",
        ]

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

    fixed_scenes: list[FlowScene] = []
    for idx, scene in enumerate(bp.scenes, start=1):
        resolved_action = _normalize_flow_action(scene.flow_action, idx, scene.flow_prompt_en)
        minimal_prompt = _compose_minimalist_flow_prompt(
            prompt_en=scene.flow_prompt_en,
            visual_bible_en=bible,
            flow_action=resolved_action,
            avatar_handle=avatar_handle,
            avatar_lock_en=avatar_lock,
            is_faceless=effective_faceless,
        )
        keyframe_prompt = _normalize_keyframe_image_prompt(
            raw_prompt=scene.keyframe_image_prompt_en,
            flow_prompt_en=minimal_prompt,
            scene_idx=idx,
            role=scene.role,
            is_faceless=effective_faceless,
            avatar_handle=avatar_handle,
            avatar_lock_en=avatar_lock,
            visual_bible_en=bible,
        )

        continuity = scene.continuity_note.strip()
        if not continuity:
            if idx == 1:
                continuity = "Gunakan Master Frame + @ProductAuthority sebagai Start Frame Scene 1."
            elif resolved_action == "Jump to":
                continuity = f"Pasang Keyframe Scene {idx} ke Start Frame (atau Jump to sambil tetap memilih @ProductAuthority)."
            else:
                continuity = f"Lanjut mulus dari frame terakhir Scene {idx - 1} menggunakan Extend."

        framing_shot, _ = _resolve_product_framing_and_blocking(
            product_name=bp.product_analysis.product_name,
            category=bp.product_analysis.category,
            avatar_lock_en=avatar_lock,
        )
        vo_clean = normalize_indonesian_speech_orthography(
            normalize_platform_terms(scene.vo_script_id.strip(), platform_mode=platform_mode)
        )
        scene_dur = _calibrate_scene_duration_sec(vo_clean, scene.role, scene.duration_sec)
        voice_prompt = compose_talking_voice_flow_prompt(
            minimal_prompt=minimal_prompt,
            vo_script_id=vo_clean,
            avatar_lock_en=avatar_lock,
            is_faceless=effective_faceless,
            visual_bible_en=bible,
            framing_shot=framing_shot,
            setting_id=bp.product_analysis.recommended_setting_id,
            scene_role=scene.role,
            duration_sec=scene_dur,
            product_name=bp.product_analysis.product_name,
            category=bp.product_analysis.category,
        )
        headline_clean = _trim_headline_words(
            normalize_platform_terms(scene.on_screen_text_id, platform_mode=platform_mode),
            max_words=5,
        )

        fixed_scenes.append(
            scene.model_copy(
                update={
                    "scene_number": idx,
                    "flow_action": resolved_action,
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

    reminder = bp.capcut_finishing.compliance_reminder.strip()
    if "ai" not in reminder.lower():
        reminder = "Wajib aktifkan label 'Konten Buatan AI' saat upload di Shopee Video / TikTok Shop."

    updated_finishing = bp.capcut_finishing.model_copy(
        update={
            "full_vo_script_id": full_vo,
            "shopee_caption_and_hashtags": shopee_cap,
            "tiktok_caption_and_hashtags": tiktok_cap,
            "compliance_reminder": reminder,
        }
    )

    pk = bp.product_knowledge
    specs = [s.strip() for s in pk.technical_specs_and_materials if s.strip()]
    if not specs and bp.product_analysis.usp:
        specs = list(bp.product_analysis.usp)

    pinned_faq = normalize_platform_terms(pk.pinned_comment_faq_id.strip(), platform_mode=platform_mode)
    if not pinned_faq:
        bullet_lines = "\n".join(f"• {item}" for item in specs[:4])
        pinned_faq = (
            f"📌 Ringkasan Spek {bp.product_analysis.product_name}:\n"
            f"{bullet_lines}\n"
            "Yuk cek stok & voucher promonya langsung di keranjang!"
        )

    updated_knowledge = pk.model_copy(
        update={
            "technical_specs_and_materials": specs,
            "pinned_comment_faq_id": pinned_faq,
        }
    )

    return bp.model_copy(
        update={
            "product_knowledge": updated_knowledge,
            "flow_setup": updated_setup,
            "scenes": fixed_scenes,
            "capcut_finishing": updated_finishing,
        }
    )


def apply_regenerated_hook(
    bp: BlueprintResponse,
    payload: RegeneratedHookPayload,
    is_faceless: bool = False,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    profile: TalentSavedProfile | None = None,
) -> BlueprintResponse:
    """Replace Scene 1 with a new anti-spam Hook and re-enforce Storyboard & Minimalist Anti-Halu rules."""
    new_scenes = list(bp.scenes)
    new_scenes[0] = payload.scene_1.model_copy(
        update={
            "scene_number": 1,
            "role": "Hook",
            "flow_action": "New Scene",
        }
    )
    if len(new_scenes) >= 2 and payload.scene_2_continuity_note.strip():
        new_scenes[1] = new_scenes[1].model_copy(
            update={"continuity_note": payload.scene_2_continuity_note.strip()}
        )

    updated_analysis = bp.product_analysis.model_copy(
        update={"hook_angle": payload.hook_angle.strip()}
    )
    merged = bp.model_copy(
        update={
            "product_analysis": updated_analysis,
            "scenes": new_scenes,
        }
    )
    return enforce_commercial_mechanisms(
        merged,
        is_faceless=is_faceless,
        platform_mode=platform_mode,
        profile=profile,
    )
