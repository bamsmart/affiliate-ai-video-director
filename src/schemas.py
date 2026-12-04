"""Pydantic v2 schemas for model-agnostic Google Flow per-scene blueprints, Claim Ledger, 12 UGC Formats, & QC Scorecard."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, Field, model_validator


class PersonaStyle(str, Enum):
    SANTAI = "Review Jujur Santai"
    ANTUSIAS = "Racun Shopee Antusias"
    ELEGAN = "Elegan / Profesional"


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

    normal_price: str = Field(default="", description="Harga normal jika tercantum di etalase.")
    promo_price: str = Field(default="", description="Harga promo nyata jika ada.")
    voucher_info: str = Field(default="", description="Voucher toko/platform nyata (mis. diskon 10rb).")
    promo_end_date: str = Field(default="", description="Batas waktu promo nyata (mis. sampai Minggu).")
    rating: str = Field(default="", description="Rating nyata di listing (mis. 4.9).")
    sold_count: str = Field(default="", description="Jumlah terjual nyata di listing (mis. 2.400 terjual).")
    stock_count: str = Field(default="", description="Sisa stok nyata di etalase (mis. sisa 12 pcs).")
    return_policy: str = Field(default="", description="Kebijakan retur/garansi resmi toko (mis. retur 7 hari).")
    variants_info: str = Field(default="", description="Daftar varian nyata (mis. 3 warna: hitam, krem, hijau).")
    lifespan_days: int = Field(default=0, ge=0, description="Estimasi hari masa pakai nyata untuk value math.")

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

    text: str = Field(..., min_length=1, description="Pernyataan klaim/spesifikasi produk.")
    source: Literal["label_foto", "listing", "catatan_user", "riset_web"] = Field(
        default="listing",
        description="Sumber klaim: label_foto, listing, catatan_user, atau riset_web.",
    )
    evidence: str = Field(default="", description="Kutipan bukti dari sumber.")
    verified: bool = Field(
        default=False,
        description="True hanya bila berasal dari label_foto, listing resmi, atau catatan_user.",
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
        description="Gerakan visual di 0-1 detik pertama dengan produk langsung terlihat.",
    )
    on_screen_text_id: str = Field(
        ...,
        min_length=1,
        description="Teks hook <=6 kata di area safe-zone atas-tengah layar.",
    )
    verbal_hook_id: str = Field(
        ...,
        min_length=1,
        description="Kalimat pembuka verbal tanpa sapaan 'Halo guys'.",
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
    persona: PersonaStyle = Field(default=PersonaStyle.SANTAI)
    avatar_flow_tag: str = Field(
        default="@me",
        description="Tag avatar Google Flow (default '@me', bisa ditambah ciri singkat seperti '@me, berkacamata, kaos hitam').",
    )
    visual_notes: str = Field(
        default="",
        description="Catatan singkat outfit/tampilan konsisten (contoh: kemeja kasual rapi warna earth-tone).",
    )
    avatar_consent_verified: bool = Field(
        default=True,
        description="Persetujuan eksplisit bahwa wajah avatar adalah wajah sendiri atau berizin tertulis (T04).",
    )
    buyer_segment: BuyerSegment = Field(
        default=BuyerSegment.UMUM,
        description="Segmen target pembeli untuk menyesuaikan kosakata, setting, dan outfit.",
    )
    location_mode: LocationLockMode = Field(default=LocationLockMode.AUTO_CONTEXTUAL)
    custom_location: str = Field(
        default="",
        description="Lokasi tetap jika location_mode = Kunci lokasi tetap.",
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
        description="Nama lengkap produk dan varian utama dalam Bahasa Indonesia.",
    )
    category: str = Field(
        default="Umum",
        description="Kategori produk dari 15 taksonomi kategori (mis. Kecantikan, Pakaian, Kursi Outdoor, Dapur, Mainan).",
    )
    taxonomy_id: str = Field(
        default="umum",
        description="ID taksonomi kategori terstandar (pakaian, sepatu, tas, kecantikan, perawatan_diri, kesehatan_suplemen, makanan_minuman, dapur, elektronik_kecil, aksesoris_hp, furnitur, outdoor, mainan, bayi, otomotif).",
    )
    price_or_promo: str = Field(
        default="",
        description="Informasi harga atau promo nyata yang terverifikasi (kosongkan jika tidak ada).",
    )
    usp: list[str] = Field(
        default_factory=list,
        description="Daftar maksimal 3 keunggulan utama (Unique Selling Points) terverifikasi dalam Bahasa Indonesia.",
    )
    pain_points: list[str] = Field(
        default_factory=list,
        description="Daftar 2-3 masalah nyata atau kriteria penting sebelum membeli produk ini.",
    )
    target_audience: str = Field(
        ...,
        min_length=1,
        description="Deskripsi spesifik target pembeli produk di Indonesia.",
    )
    hook_angle: str = Field(
        ...,
        min_length=1,
        description="Nama sudut pandang (angle) hook utama yang dipilih untuk menghentikan scroll.",
    )
    recommended_setting_id: str = Field(
        default="Ruang dalam rumah Indonesia yang terang dan rapi",
        description="1 lokasi syuting kontekstual sesuai kategori produk dan segmen pembeli.",
    )
    is_sensitive_category: bool = Field(
        default=False,
        description="True jika produk termasuk kecantikan, perawatan diri, kesehatan/suplemen, makanan klaim kesehatan, atau bayi/anak.",
    )


class ProductKnowledgeBrief(BaseModel):
    """Deep Product Knowledge & Added Value backed by verified sources."""

    technical_specs_and_materials: list[str] = Field(
        default_factory=list,
        description="Daftar 3-5 fakta teknis terverifikasi: bahan/material, komposisi, dimensi/kapasitas, atau mekanisme nyata.",
    )
    buying_criteria_checklist: list[str] = Field(
        default_factory=list,
        description="2-3 kriteria penting yang wajib dicek pembeli sebelum membeli kategori produk ini (tanpa merendahkan merek lain).",
    )
    how_it_works_or_usage_tip: str = Field(
        default="",
        description="Penjelasan Bahasa Indonesia tentang cara kerja produk atau tips pemakaian praktis.",
    )
    honest_pros_and_ideal_buyer: str = Field(
        default="",
        description="Ulasan jujur kelebihan nyata, batasan wajar, dan profil pembeli paling cocok.",
    )
    top_buyer_objection_and_answer: str = Field(
        default="",
        description="Objection Killer: 1 keraguan terbesar calon pembeli beserta jawaban faktual yang terverifikasi.",
    )
    competitor_differentiator_angle: str = Field(
        default="",
        description="Nilai tambah edukatif ulasan video ini dibanding konten generik yang hanya membaca judul produk.",
    )
    pinned_comment_faq_id: str = Field(
        default="",
        description="Teks Pinned Comment Bahasa Indonesia siap copy-paste berisi tabel ringkasan spek terverifikasi & FAQ.",
    )


class FlowSetup(BaseModel):
    ingredients_checklist: list[str] = Field(
        default_factory=list,
        description="Daftar referensi bersih yang diunggah ke menu Ingredients di Google Flow.",
    )
    aspect_ratio: str = Field(
        default="9:16",
        description="Rasio aspek video vertikal, selalu '9:16'.",
    )
    exact_product_geometry_lock_en: str = Field(
        default=(
            "Reference @ProductAuthority checklist: exact silhouette, structural proportions, surface color, and original branding."
        ),
        min_length=1,
        description="Checklist internal Product Authority untuk memastikan kesesuaian bentuk, warna, dan ukuran.",
    )
    clean_packshot_image_prompt_en: str = Field(
        validation_alias=AliasChoices("clean_packshot_image_prompt_en", "nano_banana_clean_packshot_prompt_en"),
        default=(
            "Clean uncropped studio packshot of @ProductAuthority centered on a plain neutral light gray surface, "
            "whole product including bottom base visible, soft even daylight. Clean unbranded background, plain surfaces, blank screens."
        ),
        description="Prompt mode Gambar Google Flow (opsional) untuk membersihkan latar foto produk yang ramai sebelum dipakai sebagai @ProductAuthority.",
    )
    start_to_end_prompt_en: str = Field(
        default=(
            "Locked-off static camera transition using first and last frame with @ProductAuthority. "
            "Smooth ambient shift in warm daylight. Clean unbranded background, plain surfaces, blank screens."
        ),
        min_length=1,
        description="Prompt Frames First + Last di Google Flow untuk perubahan kondisi produk secara presisi.",
    )
    storyboard_grid_layout: str = Field(
        default="2x2",
        description="Tata letak Contact Sheet Grid untuk mode Gambar Google Flow ('2x2', '3x2', atau '3x3').",
    )
    storyboard_grid_prompt_en: str = Field(
        default=(
            "Clean 2x2 vertical storyboard contact sheet grid on 9:16 panels. "
            "Use @ProductAuthority cleanly with uniform lighting and framing across all panels. "
            "Clean unbranded background, plain surfaces, blank screens."
        ),
        min_length=1,
        description="Prompt Contact Sheet Grid Bahasa Inggris untuk mode Gambar Google Flow.",
    )
    locked_visual_bible_en: str = Field(
        ...,
        min_length=1,
        description="Arahan konsistensi lokasi, pencahayaan, dan rasio 9:16 sebagai acuan Master Frame.",
    )


def _normalize_legacy_flow_action(raw: Any) -> str:
    txt = str(raw or "New Scene").strip()
    low = txt.lower()
    if low in ("jump to", "jumpto", "jump", "extend / jump to", "extend"):
        return "Save frame -> Start frame"
    return txt or "New Scene"


class FlowScene(BaseModel):
    scene_number: int = Field(..., ge=1, description="Nomor urut klip/adegan dimulai dari 1.")
    role: str = Field(
        ...,
        min_length=1,
        description="Label unsur scene, mis. 'Hook', 'Pain Point', 'Detail Produk', 'Solusi', 'Before-After', 'CTA', atau gabungan 'Hook + Pain Point'.",
    )
    elements: list[str] = Field(
        default_factory=list,
        description=(
            "Unsur cerita yang dicakup scene ini (urut): 'hook', 'pain', 'detail', 'solusi', 'before_after', 'cta'. "
            "Satu scene boleh menggabungkan 2 unsur berurutan, tetapi seluruh video wajib mencakup keenam unsur."
        ),
    )
    flow_action: str = Field(
        default="New Scene",
        description=(
            "Cara membuat scene ini di Google Flow: 'New Scene' (generate terpisah dengan ingredient yang sama), "
            "'Save frame -> Start frame' (mulai dari frame terakhir scene sebelumnya), "
            "'First + Last Frame' (kunci kondisi awal & akhir), atau 'Real Phone Clip' (rekam HP asli)."
        ),
    )
    shot_id: str = Field(default="", description="ID shot dari shot_library.yaml untuk pelacakan variasi.")
    action_risk_level: Literal["low", "medium", "high"] = Field(
        default="low",
        description="Tingkat risiko deformasi aksi fisik: low (aman AI), medium (First+Last Frame), high (rekam HP asli).",
    )
    duration_sec: int = Field(
        default=6,
        ge=MIN_FLOW_SCENE_SEC,
        le=MAX_FLOW_SCENE_SEC,
        description="Durasi scene 3-15 detik (batas 1 kali generate di Google Flow). Atur durasi yang sama saat generate.",
    )
    continuity_note: str = Field(
        ...,
        min_length=1,
        description="Penjelasan Bahasa Indonesia bagaimana klip ini dirangkai di Scenebuilder / CapCut.",
    )
    keyframe_image_prompt_en: str = Field(
        default="",
        description="Prompt gambar statis 9:16 untuk mode Gambar Google Flow (<= 40 kata).",
    )
    flow_prompt_en: str = Field(
        ...,
        min_length=1,
        description=(
            "Prompt visual Google Flow ringkas berbasis tag @ProductAuthority (& @me jika Avatar), "
            "diakhiri deskripsi positif 'Clean unbranded background, plain surfaces, blank screens.'"
        ),
    )
    flow_voice_prompt_en: str = Field(
        default="",
        description=(
            "Prompt lengkap Google Flow (Subjek + Aksi + Latar + Kamera + Cahaya + kalimat Audio: terpisah sesuai AudioStrategy)."
        ),
    )
    vo_script_id: str = Field(
        ...,
        min_length=1,
        description="Kalimat naskah Voice Over Bahasa Indonesia lisan (<= 2.3 kata/detik, selesai >=0.7 detik sebelum cut).",
    )
    on_screen_text_id: str = Field(
        ...,
        min_length=1,
        description="Teks headline singkat Bahasa Indonesia maksimal 6 kata di safe-zone layar.",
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
        description="Gabungan utuh seluruh kalimat vo_script_id dari klip 1 sampai akhir dalam Bahasa Indonesia.",
    )
    bgm_vibe_suggestion: str = Field(
        ...,
        min_length=1,
        description="Rekomendasi jenis musik latar (BGM 8-10% / -22dB) di CapCut.",
    )
    pacing_tips: str = Field(
        ...,
        min_length=1,
        description="Tips editing praktis di CapCut sesuai strategi audio, safe-zone, dan pemotongan jeda.",
    )
    shopee_caption_and_hashtags: str = Field(
        ...,
        min_length=1,
        description="Caption edukatif & jujur untuk Shopee Video beserta 4-6 hashtag relevan tanpa spasi.",
    )
    tiktok_caption_and_hashtags: str = Field(
        default="",
        description="Caption edukatif & jujur untuk TikTok Shop beserta 4-6 hashtag relevan tanpa spasi.",
    )
    compliance_reminder: str = Field(
        default="Wajib aktifkan toggle 'Konten Dihasilkan AI' (Shopee Video) / label AI-generated (TikTok Shop) saat upload.",
        description="Pengingat kepatuhan aktivasi label Konten AI.",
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
        description="Ringkasan strategi 3-5 baris: goal, format UGC, segmen pembeli, angle, dan strategi audio.",
    )
    video_goal: VideoGoal = Field(default=VideoGoal.FAST_SALES)
    ugc_format: UGCFormat = Field(default=UGCFormat.PROBLEM_SOLUTION)
    scene_structure: str = Field(
        default="6_scene",
        description="Struktur scene: '6_scene' (1 unsur per scene), '4_scene', atau '3_scene' (unsur digabung).",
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
        description="Nama sudut pandang (angle) hook baru yang berbeda dari sebelumnya.",
    )
    hook_type: HookType = Field(default=HookType.CURIOSITY_GAP)
    hook_variants: list[HookVariant] = Field(default_factory=list)
    scene_1: FlowScene
    scene_2_continuity_note: str = Field(
        ...,
        min_length=1,
        description="Penjelasan Bahasa Indonesia bagaimana klip 2 menyambung mulus dari akhir klip 1 yang baru.",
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
    persona: str = Field(default=PersonaStyle.SANTAI.value)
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
