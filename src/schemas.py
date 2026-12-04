"""Pydantic v2 schemas for model-agnostic Google Flow per-scene blueprints, Claim Ledger, 12 UGC Formats, & QC Scorecard."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, Field, model_validator


class PersonaStyle(str, Enum):
    CASUAL = "Review Jujur Santai"
    ENTHUSIASTIC = "Racun Shopee Antusias"
    ELEGANT = "Elegan / Profesional"


class TalentPresence(str, Enum):
    AVATAR_MALE_ID = "Avatar Saya (Pria Indonesia)"
    AVATAR_FEMALE_ID = "Avatar Saya (Wanita Indonesia)"
    AVATAR_HIJAB_ID = "Avatar Saya (Hijab Indonesia)"
    HYBRID_REAL = "Hybrid Real (Klip HP Asli + AI Cutaway — Paling Aman)"
    FACELESS_BROLL = "Tanpa Wajah (Fokus Produk)"


_LEGACY_PRESENCE_MAP: dict[str, str] = {
    "Pria": TalentPresence.AVATAR_MALE_ID.value,
    "Wanita": TalentPresence.AVATAR_FEMALE_ID.value,
    "Wanita Berhijab": TalentPresence.AVATAR_HIJAB_ID.value,
    "Tanpa Wajah (Fokus Produk)": TalentPresence.FACELESS_BROLL.value,
    "Hybrid Real": TalentPresence.HYBRID_REAL.value,
}


# Google Flow hard limit per generated clip. Each blueprint scene is generated separately and never exceeds this.
MAX_FLOW_SCENE_SEC = 15
MIN_FLOW_SCENE_SEC = 3


class AudioStrategy(str, Enum):
    REAL_VOICE = "real_voice"
    FLOW_CHARACTER_VOICE = "flow_character_voice"
    FLOW_VOICE_REF = "flow_voice_ref"
    FLOW_DIALOGUE = "flow_dialogue"
    TTS_CAPCUT = "tts_capcut"

    @classmethod
    def _missing_(cls, value: object) -> "AudioStrategy | None":
        # Legacy saved records used a model-specific name for in-clip dialogue.
        if str(value) == "veo_lipsync":
            return cls.FLOW_DIALOGUE
        return None


class VideoGoal(str, Enum):
    FAST_SALES = "fast_sales"
    EXPLAIN_DETAILS = "explain_details"
    WHY_BUY = "why_buy"
    AWARENESS_UGC = "awareness_ugc"


class UGCFormat(str, Enum):
    PROBLEM_SOLUTION = "problem_solution"
    TIGA_ALASAN = "tiga_alasan"
    BEDAH_DETAIL = "bedah_detail"
    REASON_TO_BELIEVE = "reason_to_believe"
    TUTORIAL = "tutorial"
    MITOS_FAKTA = "mitos_fakta"
    BALAS_KOMENTAR = "balas_komentar"
    POV = "pov"
    FIRST_IMPRESSION = "first_impression"
    ASMR_DETAIL = "asmr_detail"
    DAY_IN_MY_LIFE = "day_in_my_life"
    IDE_KADO = "ide_kado"


class HookType(str, Enum):
    SPECIFIC_NUMBER = "specific_number"
    CURIOSITY_GAP = "curiosity_gap"
    PAIN_MIRROR = "pain_mirror"
    CRITERIA_WARNING = "criteria_warning"
    POV = "pov"
    COMMENT_REPLY = "comment_reply"
    PATTERN_INTERRUPT = "pattern_interrupt"


class BuyerSegment(str, Enum):
    UMUM = "umum"
    MAHASISWA = "mahasiswa"
    IBU_RUMAH_TANGGA = "ibu_rumah_tangga"
    PEKERJA_KANTORAN = "pekerja_kantoran"
    OUTDOOR_HOBI = "outdoor_hobi"


class LocationLockMode(str, Enum):
    AUTO_CONTEXTUAL = "Otomatis sesuai produk"
    LOCKED_CUSTOM = "Kunci lokasi tetap"


class PlatformMode(str, Enum):
    SHOPEE = "shopee"
    TIKTOK = "tiktok"
    BOTH = "both"


class WorkflowMode(str, Enum):
    STORYBOARD_FIRST = "storyboard_first"
    DIRECT_INGREDIENTS = "direct_ingredients"


class PromoData(BaseModel):
    """Verified store promo, pricing, rating, stock, and return policy inputs (T15)."""

    normal_price: str = Field(default="", description="Regular price, if shown on the storefront.")
    promo_price: str = Field(default="", description="Real promo price, if any.")
    voucher_info: str = Field(default="", description="Real shop/platform voucher (e.g. diskon 10rb).")
    promo_end_date: str = Field(default="", description="Real promo end date (e.g. sampai Minggu).")
    rating: str = Field(default="", description="Real rating on the listing (e.g. 4.9).")
    sold_count: str = Field(default="", description="Real sold count on the listing (e.g. 2.400 terjual).")
    stock_count: str = Field(default="", description="Real remaining stock on the storefront (e.g. sisa 12 pcs).")
    return_policy: str = Field(default="", description="Official shop return/warranty policy (e.g. retur 7 hari).")
    variants_info: str = Field(default="", description="Real variant list (e.g. 3 warna: hitam, krem, hijau).")
    lifespan_days: int = Field(default=0, ge=0, description="Real estimated days of use, for value math.")

    @property
    def has_urgency_data(self) -> bool:
        return bool(self.stock_count.strip() or self.promo_end_date.strip() or self.voucher_info.strip())

    @property
    def has_social_proof_data(self) -> bool:
        return bool(self.rating.strip() or self.sold_count.strip())

    @property
    def has_return_policy(self) -> bool:
        return bool(self.return_policy.strip())

    @property
    def has_variants(self) -> bool:
        return bool(self.variants_info.strip())

    @property
    def has_value_math_data(self) -> bool:
        price_str = self.promo_price.strip() or self.normal_price.strip()
        return bool(price_str and self.lifespan_days > 0)

    @property
    def has_any_data(self) -> bool:
        return any(
            [
                self.normal_price.strip(),
                self.promo_price.strip(),
                self.voucher_info.strip(),
                self.promo_end_date.strip(),
                self.rating.strip(),
                self.sold_count.strip(),
                self.stock_count.strip(),
                self.return_policy.strip(),
                self.variants_info.strip(),
                self.lifespan_days > 0,
            ]
        )


class ClaimItem(BaseModel):
    """Source-attributed factual claim for Claim Ledger (T11)."""

    text: str = Field(..., min_length=1, description="Product claim or specification statement (in Indonesian).")
    source: Literal["label_foto", "listing", "catatan_user", "riset_web"] = Field(
        default="listing",
        description="Claim source: label_foto, listing, catatan_user, or riset_web.",
    )
    evidence: str = Field(default="", description="Evidence quote from the source.")
    verified: bool = Field(
        default=False,
        description="True only when it comes from label_foto, the official listing, or catatan_user.",
    )

    @model_validator(mode="after")
    def _enforce_web_quarantine(self) -> "ClaimItem":
        if self.source == "riset_web":
            self.verified = False
        return self


class HookVariant(BaseModel):
    """3-layer UGC hook variant (Visual 0-1s + Safe-Zone Text <=6 words + Verbal Hook) (T10)."""

    hook_type: HookType = Field(default=HookType.CRITERIA_WARNING)
    visual_hook_0_1s: str = Field(
        ...,
        min_length=1,
        description="Visual motion in the first 0-1 s with the product immediately visible.",
    )
    on_screen_text_id: str = Field(
        ...,
        min_length=1,
        description="Hook text in Indonesian, <=6 words, in the upper-middle safe zone of the screen.",
    )
    verbal_hook_id: str = Field(
        ...,
        min_length=1,
        description="Spoken opening line in Indonesian, without a 'Halo guys' greeting.",
    )


class PhoneCaptureInstruction(BaseModel):
    """Real smartphone footage shot instruction for Hybrid Real mode (T16)."""

    clip_number: int = Field(..., ge=1)
    duration_sec: int = Field(default=4, ge=2, le=10)
    shot_instruction_id: str = Field(..., min_length=1)
    lighting_and_angle_tip_id: str = Field(..., min_length=1)


class QCAreaScore(BaseModel):
    area: str
    score: int = Field(ge=0)
    max_score: int = Field(ge=1)
    reason: str
    fix_hint: str = ""


class QCScorecard(BaseModel):
    """0-100 automated quality control gate matching affiliate-video-director-pro/qc-scorecard.md (T10)."""

    total_score: int = Field(ge=0, le=100)
    passed_gate: bool = Field(default=True)
    areas: list[QCAreaScore] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)


class TalentSavedProfile(BaseModel):
    """Lightweight Google Flow Avatar, identity consent, & speaking style preset."""

    preset_id: str = Field(default="avatar_pria_id")
    talent_name: str = Field(default="Avatar Google Flow Saya (Pria Indonesia)")
    talent_presence: TalentPresence = Field(default=TalentPresence.AVATAR_MALE_ID)
    persona: PersonaStyle = Field(default=PersonaStyle.CASUAL)
    avatar_flow_tag: str = Field(
        default="@me",
        description="Google Flow avatar tag (default '@me'; short traits may be added, e.g. '@me, berkacamata, kaos hitam').",
    )
    visual_notes: str = Field(
        default="",
        description="Short note on a consistent outfit/look (e.g. kemeja kasual rapi warna earth-tone).",
    )
    avatar_consent_verified: bool = Field(
        default=True,
        description="Explicit consent that the avatar face is the user's own or used with written permission (T04).",
    )
    buyer_segment: BuyerSegment = Field(
        default=BuyerSegment.UMUM,
        description="Target buyer segment, used to adapt vocabulary, setting, and outfit.",
    )
    location_mode: LocationLockMode = Field(default=LocationLockMode.AUTO_CONTEXTUAL)
    custom_location: str = Field(
        default="",
        description="Fixed location when location_mode is the locked custom location.",
    )
    updated_at: str = Field(default="")

    @model_validator(mode="before")
    @classmethod
    def _migrate_legacy_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            raw_tp = data.get("talent_presence")
            if raw_tp in _LEGACY_PRESENCE_MAP:
                data = {**data, "talent_presence": _LEGACY_PRESENCE_MAP[raw_tp]}
            elif "talent_presence" not in data:
                if data.get("is_faceless") is True:
                    data = {**data, "talent_presence": TalentPresence.FACELESS_BROLL.value}
                elif data.get("is_faceless") is False:
                    data = {**data, "talent_presence": TalentPresence.AVATAR_FEMALE_ID.value}
        return data

    @property
    def is_faceless(self) -> bool:
        return self.talent_presence in (TalentPresence.FACELESS_BROLL, TalentPresence.HYBRID_REAL)

    @property
    def is_hybrid_real(self) -> bool:
        return self.talent_presence == TalentPresence.HYBRID_REAL


class TalentPresetCollection(BaseModel):
    active_preset_id: str = Field(default="avatar_pria_id")
    presets: list[TalentSavedProfile] = Field(default_factory=list)


class ProductAnalysis(BaseModel):
    product_name: str = Field(
        ...,
        min_length=1,
        description="Full product name and main variant, in Indonesian.",
    )
    category: str = Field(
        default="Umum",
        description="Product category from the 15-category taxonomy, in Indonesian (e.g. Kecantikan, Pakaian, Kursi Outdoor, Dapur, Mainan).",
    )
    taxonomy_id: str = Field(
        default="umum",
        description="Standard category taxonomy ID (pakaian, sepatu, tas, kecantikan, perawatan_diri, kesehatan_suplemen, makanan_minuman, dapur, elektronik_kecil, aksesoris_hp, furnitur, outdoor, mainan, bayi, otomotif).",
    )
    price_or_promo: str = Field(
        default="",
        description="Verified real price or promo information (leave empty if none).",
    )
    usp: list[str] = Field(
        default_factory=list,
        description="Up to 3 verified unique selling points, in Indonesian.",
    )
    pain_points: list[str] = Field(
        default_factory=list,
        description="2-3 real problems or key buying criteria for this product, in Indonesian.",
    )
    target_audience: str = Field(
        ...,
        min_length=1,
        description="Specific description of the product's target buyer in Indonesia, in Indonesian.",
    )
    hook_angle: str = Field(
        ...,
        min_length=1,
        description="Name of the main hook angle chosen to stop the scroll.",
    )
    recommended_setting_id: str = Field(
        default="Ruang dalam rumah Indonesia yang terang dan rapi",
        description="One contextual shooting location that fits the product category and buyer segment.",
    )
    is_sensitive_category: bool = Field(
        default=False,
        description="True if the product is beauty, personal care, health/supplement, food with health claims, or baby/children.",
    )


class ProductKnowledgeBrief(BaseModel):
    """Deep Product Knowledge & Added Value backed by verified sources."""

    technical_specs_and_materials: list[str] = Field(
        default_factory=list,
        description="3-5 verified technical facts in Indonesian: material, composition, dimensions/capacity, or real mechanism.",
    )
    buying_criteria_checklist: list[str] = Field(
        default_factory=list,
        description="2-3 key criteria buyers should check before buying in this category, in Indonesian (without disparaging other brands).",
    )
    how_it_works_or_usage_tip: str = Field(
        default="",
        description="Explanation in Indonesian of how the product works or practical usage tips.",
    )
    honest_pros_and_ideal_buyer: str = Field(
        default="",
        description="Honest review in Indonesian: real strengths, reasonable limitations, and best-fit buyer profile.",
    )
    top_buyer_objection_and_answer: str = Field(
        default="",
        description="Objection killer in Indonesian: the buyer's single biggest doubt plus a verified factual answer.",
    )
    competitor_differentiator_angle: str = Field(
        default="",
        description="Educational added value of this video review versus generic content that only reads the product title.",
    )
    pinned_comment_faq_id: str = Field(
        default="",
        description="Copy-paste-ready pinned comment in Indonesian with a verified spec summary and FAQ.",
    )


class FlowSetup(BaseModel):
    ingredients_checklist: list[str] = Field(
        default_factory=list,
        description="Clean reference images to upload to the Ingredients menu in Google Flow.",
    )
    aspect_ratio: str = Field(
        default="9:16",
        description="Vertical video aspect ratio, always '9:16'.",
    )
    exact_product_geometry_lock_en: str = Field(
        default=(
            "Reference @ProductAuthority checklist: exact silhouette, structural proportions, surface color, and original branding."
        ),
        min_length=1,
        description="Internal Product Authority checklist to keep shape, colour, and size accurate.",
    )
    clean_packshot_image_prompt_en: str = Field(
        validation_alias=AliasChoices("clean_packshot_image_prompt_en", "nano_banana_clean_packshot_prompt_en"),
        default=(
            "Clean uncropped studio packshot of @ProductAuthority centered on a plain neutral light gray surface, "
            "whole product including bottom base visible, soft even daylight. Clean unbranded background, plain surfaces, blank screens."
        ),
        description="Optional Google Flow image-mode prompt (English) that cleans a busy product photo background before it is used as @ProductAuthority.",
    )
    start_to_end_prompt_en: str = Field(
        default=(
            "Locked-off static camera transition using first and last frame with @ProductAuthority. "
            "Smooth ambient shift in warm daylight. Clean unbranded background, plain surfaces, blank screens."
        ),
        min_length=1,
        description="Google Flow First + Last Frames prompt (English) for a precise product state change.",
    )
    storyboard_grid_layout: str = Field(
        default="2x2",
        description="Contact sheet grid layout for Google Flow image mode ('2x2', '3x2', or '3x3').",
    )
    storyboard_grid_prompt_en: str = Field(
        default=(
            "Clean 2x2 vertical storyboard contact sheet grid on 9:16 panels. "
            "Use @ProductAuthority cleanly with uniform lighting and framing across all panels. "
            "Clean unbranded background, plain surfaces, blank screens."
        ),
        min_length=1,
        description="Contact sheet grid prompt in English for Google Flow image mode.",
    )
    locked_visual_bible_en: str = Field(
        ...,
        min_length=1,
        description="Consistency guidance for location, lighting, and the 9:16 ratio, used as the Master Frame reference.",
    )


def _normalize_legacy_flow_action(raw: Any) -> str:
    txt = str(raw or "New Scene").strip()
    low = txt.lower()
    if low in ("jump to", "jumpto", "jump", "extend / jump to", "extend"):
        return "Save frame -> Start frame"
    return txt or "New Scene"


class FlowScene(BaseModel):
    scene_number: int = Field(..., ge=1, description="Clip/scene sequence number, starting at 1.")
    role: str = Field(
        ...,
        min_length=1,
        description="Scene element label, e.g. 'Hook', 'Pain Point', 'Detail Produk', 'Solusi', 'Before-After', 'CTA', or a combination such as 'Hook + Pain Point'.",
    )
    elements: list[str] = Field(
        default_factory=list,
        description=(
            "Story elements covered by this scene (in order): 'hook', 'pain', 'detail', 'solusi', 'before_after', 'cta'. "
            "One scene may combine 2 consecutive elements, but the whole video must cover all six."
        ),
    )
    flow_action: str = Field(
        default="New Scene",
        description=(
            "How to create this scene in Google Flow: 'New Scene' (separate generation with the same ingredients), "
            "'Save frame -> Start frame' (start from the previous scene's last frame), "
            "'First + Last Frame' (lock the start and end states), or 'Real Phone Clip' (real phone footage)."
        ),
    )
    shot_id: str = Field(default="", description="Shot ID from shot_library.yaml, used to track variation.")
    action_risk_level: Literal["low", "medium", "high"] = Field(
        default="low",
        description="Deformation risk of the physical action: low (AI-safe), medium (First+Last Frame), high (real phone footage).",
    )
    duration_sec: int = Field(
        default=6,
        ge=MIN_FLOW_SCENE_SEC,
        le=MAX_FLOW_SCENE_SEC,
        description="Scene duration of 3-15 seconds (the limit of one Google Flow generation). Use the same duration when generating.",
    )
    continuity_note: str = Field(
        ...,
        min_length=1,
        description="Explanation in Indonesian of how this clip is joined in Scenebuilder / CapCut.",
    )
    keyframe_image_prompt_en: str = Field(
        default="",
        description="Static 9:16 image prompt in English for Google Flow image mode (<= 40 words).",
    )
    flow_prompt_en: str = Field(
        ...,
        min_length=1,
        description=(
            "Concise English Google Flow visual prompt built on the @ProductAuthority tag (and @me in Avatar mode), "
            "ending with the positive description 'Clean unbranded background, plain surfaces, blank screens.'"
        ),
    )
    flow_voice_prompt_en: str = Field(
        default="",
        description=(
            "Full English Google Flow prompt (Subject + Action + Setting + Camera + Light + a separate Audio: sentence that follows the AudioStrategy)."
        ),
    )
    vo_script_id: str = Field(
        ...,
        min_length=1,
        description="Spoken Indonesian voice-over line (<= 2.3 words/second, ending >= 0.7 s before the cut).",
    )
    on_screen_text_id: str = Field(
        ...,
        min_length=1,
        description="Short on-screen headline in Indonesian, max 6 words, inside the safe zone.",
    )

    @model_validator(mode="before")
    @classmethod
    def _sanitize_legacy_scene(cls, data: Any) -> Any:
        if isinstance(data, dict):
            updated = dict(data)
            if "flow_action" in updated:
                updated["flow_action"] = _normalize_legacy_flow_action(updated["flow_action"])
            updated.pop("flow_model", None)
            raw_dur = updated.get("duration_sec", 6)
            try:
                dur_int = int(raw_dur)
            except (TypeError, ValueError):
                dur_int = 6
            updated["duration_sec"] = max(MIN_FLOW_SCENE_SEC, min(MAX_FLOW_SCENE_SEC, dur_int))
            raw_elements = updated.get("elements") or []
            if isinstance(raw_elements, str):
                raw_elements = [raw_elements]
            updated["elements"] = [str(e).strip().lower() for e in raw_elements if str(e).strip()]
            return updated
        return data


class CapCutFinishing(BaseModel):
    full_vo_script_id: str = Field(
        ...,
        min_length=1,
        description="Every vo_script_id line joined from clip 1 to the end, in Indonesian.",
    )
    bgm_vibe_suggestion: str = Field(
        ...,
        min_length=1,
        description="Background music recommendation for CapCut (BGM 8-10% / -22 dB), in Indonesian.",
    )
    pacing_tips: str = Field(
        ...,
        min_length=1,
        description="Practical CapCut editing tips in Indonesian for the audio strategy, safe zone, and trimming dead air.",
    )
    shopee_caption_and_hashtags: str = Field(
        ...,
        min_length=1,
        description="Educational, honest Shopee Video caption in Indonesian with 4-6 relevant hashtags without spaces.",
    )
    tiktok_caption_and_hashtags: str = Field(
        default="",
        description="Educational, honest TikTok Shop caption in Indonesian with 4-6 relevant hashtags without spaces.",
    )
    compliance_reminder: str = Field(
        default="Wajib aktifkan toggle 'Konten Dihasilkan AI' (Shopee Video) / label AI-generated (TikTok Shop) saat upload.",
        description="Compliance reminder to enable the AI-content label.",
    )


class Stage1AnalysisPayload(BaseModel):
    """Stage A low-temperature factual product analysis + Claim Ledger (T10, T11)."""

    product_analysis: ProductAnalysis
    product_knowledge: ProductKnowledgeBrief = Field(default_factory=ProductKnowledgeBrief)
    claim_ledger: list[ClaimItem] = Field(default_factory=list)


class BlueprintResponse(BaseModel):
    """Structured commercial blueprint aligned with affiliate-video-director-pro."""

    strategy_summary_id: str = Field(
        default="",
        description="3-5 line strategy summary in Indonesian: goal, UGC format, buyer segment, angle, and audio strategy.",
    )
    video_goal: VideoGoal = Field(default=VideoGoal.FAST_SALES)
    ugc_format: UGCFormat = Field(default=UGCFormat.PROBLEM_SOLUTION)
    scene_structure: str = Field(
        default="6_scene",
        description="Scene structure: '6_scene' (one element per scene), '4_scene', or '3_scene' (combined elements).",
    )
    audio_strategy: AudioStrategy = Field(default=AudioStrategy.FLOW_DIALOGUE)
    product_analysis: ProductAnalysis
    product_knowledge: ProductKnowledgeBrief = Field(default_factory=ProductKnowledgeBrief)
    claim_ledger: list[ClaimItem] = Field(default_factory=list)
    unverified_claims_notice: list[str] = Field(default_factory=list)
    hook_variants: list[HookVariant] = Field(default_factory=list)
    hybrid_real_clips: list[PhoneCaptureInstruction] = Field(default_factory=list)
    flow_setup: FlowSetup
    scenes: list[FlowScene] = Field(..., min_length=1)
    capcut_finishing: CapCutFinishing
    upload_checklist_id: list[str] = Field(default_factory=list)
    qc_scorecard: QCScorecard | None = Field(default=None)


class RegeneratedHookPayload(BaseModel):
    """Focused JSON output for regenerating Scene 1 Hook + 3 fresh hook variants."""

    hook_angle: str = Field(
        ...,
        min_length=1,
        description="Name of the new hook angle, different from previous ones.",
    )
    hook_type: HookType = Field(default=HookType.CURIOSITY_GAP)
    hook_variants: list[HookVariant] = Field(default_factory=list)
    scene_1: FlowScene
    scene_2_continuity_note: str = Field(
        ...,
        min_length=1,
        description="Explanation in Indonesian of how clip 2 joins smoothly after the end of the new clip 1.",
    )


class SavedBlueprintRecord(BaseModel):
    project_id: str = Field(..., min_length=1)
    created_at: str = Field(..., min_length=1)
    platform_mode: PlatformMode = Field(default=PlatformMode.SHOPEE)
    workflow_mode: WorkflowMode = Field(default=WorkflowMode.STORYBOARD_FIRST)
    audio_strategy: AudioStrategy = Field(default=AudioStrategy.FLOW_DIALOGUE)
    video_goal: VideoGoal = Field(default=VideoGoal.FAST_SALES)
    ugc_format: UGCFormat = Field(default=UGCFormat.PROBLEM_SOLUTION)
    scene_structure: str = Field(default="6_scene")
    persona: str = Field(default=PersonaStyle.CASUAL.value)
    talent_preset_name: str = Field(default="Avatar Google Flow Saya (Pria Indonesia)")
    model_used: str = Field(default="gemini:gemini-3.8-flash")
    quality_tier: str = Field(default="high")
    fallback_reason: str = Field(default="")
    knowledge_sources: list[str] = Field(default_factory=list)
    cropped_ingredient_path: str = Field(default="")
    reference_image_paths: list[str] = Field(default_factory=list)
    ingredient_warnings: list[str] = Field(default_factory=list)
    promo_data: PromoData = Field(default_factory=PromoData)
    similarity_score: float = Field(default=0.0)
    previous_hooks: list[str] = Field(default_factory=list)
    blueprint: BlueprintResponse
