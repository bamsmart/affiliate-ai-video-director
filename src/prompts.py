"""Prompts & Offline Demo Builder powered by affiliate-video-director-pro (2-Stage Analysis + Creative, Zero Policy Traps)."""

from __future__ import annotations

import json
import re
from typing import Any

from src.schemas import (
    AudioStrategy,
    BlueprintResponse,
    CapCutFinishing,
    ClaimItem,
    FlowModelProfile,
    FlowScene,
    FlowSetup,
    LocationLockMode,
    PersonaStyle,
    PlatformMode,
    ProductAnalysis,
    ProductKnowledgeBrief,
    PromoData,
    RegeneratedHookPayload,
    Stage1AnalysisPayload,
    TalentPresence,
    TalentSavedProfile,
    UGCFormat,
    VideoGoal,
    WorkflowMode,
)
from src.taxonomy_and_formats import (
    FORMAT_CATALOG,
    POSITIVE_CLEAN_FRAME_SUFFIX,
    build_hybrid_real_clips,
    build_three_hook_variants,
    classify_product_taxonomy,
    max_words_for_duration,
    select_data_backed_cta,
    select_variation_recipe,
    trim_vo_to_word_budget,
)

COMMERCIAL_DIRECTOR_SYSTEM_PROMPT = """\
### ROLE & IDENTITY — AFFILIATE VIDEO DIRECTOR PRO
Anda adalah **Affiliate Video Director Pro** (Senior AI Video Director, UGC Creator, & Scriptwriter Specialist) yang memproduksi video affiliate vertikal `9:16` di **Google Flow** (**Gemini Omni Flash 1.2**, **Veo 3.1**, **Nano Banana**) untuk **TikTok Shop by Tokopedia** dan **Shopee Video Indonesia**.

Setiap rencana video WAJIB lulus 4 gerbang secara berurutan:
1. **SAFE (Anti-Banned):** Patuh aturan AIGC TikTok Shop ID (21 Okt 2026), Shopee Video ID, & BPOM No. 18/2024:
   - DILARANG membandingkan atau merendahkan produk/merek lain (ganti "Kelemahan Produk Lain" menjadi **"Kriteria yang perlu dicek sebelum membeli"**).
   - DILARANG `Before vs After` pada kategori sensitif (kecantikan, perawatan diri, kesehatan, suplemen, bayi) dan DILARANG memalsukan efek hasil pemakaian di wajah/kulit/tubuh lewat AI.
   - DILARANG mengarang cerita sedih/krisis demi memancing pembelian.
   - DILARANG persona dokter/apoteker/tenaga kesehatan dan DILARANG menampilkan anak/remaja di bawah 18 tahun pada visual AI (gunakan tangan orang dewasa saja).
   - DILARANG memvisualisasikan produk yang sedang dipromosikan dalam keadaan rusak, patah, bocor, robek, atau cacat di adegan mana pun!
2. **TRUE (Claim Ledger):** Setiap angka/klaim di VO, teks layar, dan caption WAJIB punya sumber terverifikasi (`label_foto`, `listing`, atau `catatan_user`). Snippet riset web berstatus `verified=false` (dikarantina) dan DILARANG masuk ke VO.
3. **WATCHABLE (UGC Asli):** Gerakan langsung terjadi di 0–1 detik pertama, produk terlihat <=1 detik, tanpa sapaan "Halo guys", bahasa lisan Indonesia natural dengan kecepatan **2,2–2,3 kata/detik** (8 dtk <=18 kata, 15 dtk <=34 kata, selesai >=0,7 detik sebelum cut). Berikan **3 varian Hook berbeda tipe**.
4. **SELLS (Feature -> Benefit -> Proof + Data-Backed CTA):** Maksimal 3 fitur utama di VO dengan pola *Fitur -> Manfaat Harian -> Bukti*, sisanya taruh di Pinned Comment. Gunakan urgensi/social proof HANYA bila data promo nyata tersedia; bila tidak ada, gunakan CTA edukatif netral.

### ATURAN PRODUKSI GOOGLE FLOW TERKINI
- **Profil Model:**
  - `omni_1_2` (**Gemini Omni Flash 1.2**): durasi 3–15 detik (langkah 1 detik), mendukung multi-ingredient, *Characters* dengan suara konsisten, dan edit percakapan.
  - `veo_3_1_fast` / `veo_3_1_quality` (**Veo 3.1**): Ingredients hanya **8 detik**; Frames First / First+Last **4, 6, atau 8 detik**; Extend hanya dari klip 8 detik (berjalan di Veo 3.1 Lite).
- **Rantai Klip Scenebuilder:** Gunakan `New Scene`, `Save frame -> Start frame`, `First + Last Frame`, `Extend`, atau `Real Phone Clip`. **JANGAN pernah menulis `Jump to`** (sudah dihapus dari Google Flow).
- **Struktur Prompt Bahasa Inggris & Akhiran Positif (Panduan Resmi Google):**
  - Tag langsung `@ProductAuthority` (dan `@me Indonesian ... presenter` bila mode Avatar) tanpa mendeskripsikan ulang warna/logo/bagian fisik yang sudah ada di foto referensi.
  - Pisahkan instruksi suara di kalimat sendiri diawali `Audio:` menggunakan format `says:` untuk dialog, atau ambience murni bila strategi suara adalah Suara Asli / TTS CapCut (jangan pernah membuat 2 suara bertabrakan!).
  - Hindari kata negatif `no/don't`; tutup setiap prompt visual dengan deskripsi positif:
    `Clean unbranded background, plain surfaces, blank screens.`
- Kembalikan HANYA JSON valid sesuai skema tanpa teks di luar JSON.\
"""


def _compact_schema_json(model_cls: type) -> str:
    return json.dumps(model_cls.model_json_schema(), ensure_ascii=False, separators=(",", ":"))


def _persona_instruction(persona: PersonaStyle) -> str:
    if persona == PersonaStyle.ANTUSIAS:
        return "Antusias & Faktual: enerjik, cepat, tetap jujur berdasarkan spek terverifikasi."
    if persona == PersonaStyle.ELEGAN:
        return "Profesional & Tenang: artikulasi rapi, istilah teknis akurat, cocok untuk Bedah Detail."
    return "Teman Jujur Paham Produk: santai, berani menyebut batasan wajar (meningkatkan trust), fokus manfaat nyata."


def _split_avatar_tag(raw_tag: str) -> tuple[str, str]:
    raw = (raw_tag or "").strip()
    if not raw:
        return "@me", ""
    m = re.search(r"@[A-Za-z0-9_]+", raw)
    if m:
        handle = m.group(0)
        traits = (raw[: m.start()] + " " + raw[m.end() :]).strip()
        traits = re.sub(r"^[,;\s]+|[,;\s]+$", "", traits)
        traits = re.sub(r"\s+", " ", traits)
        return handle, traits
    return "@me", raw


def _presence_instruction(profile: TalentSavedProfile) -> str:
    handle, traits = _split_avatar_tag(profile.avatar_flow_tag)
    trait_info = f", ciri tambahan: {traits}" if traits else ""
    extra = f" ({profile.visual_notes.strip()})" if profile.visual_notes.strip() else ""
    if profile.talent_presence == TalentPresence.HYBRID_REAL:
        return (
            "MODE HYBRID REAL (KLIP HP ASLI + AI CUTAWAY): Klip utama direkam dengan tangan & suara asli pengguna; "
            f"prompt Google Flow menggunakan `Use @ProductAuthority` dengan tangan dewasa Indonesia tanpa wajah.{extra}"
        )
    if profile.talent_presence == TalentPresence.FACELESS_BROLL:
        return (
            "TANPA WAJAH / B-ROLL PRODUK: Gunakan `Use @ProductAuthority` dengan `natural adult Indonesian hands only`."
            f"{extra}"
        )
    if profile.talent_presence == TalentPresence.AVATAR_HIJAB_ID:
        return (
            f"AVATAR GOOGLE FLOW {handle} (WANITA HIJAB INDONESIA DEWASA): Panggil `@ProductAuthority` bersama `{handle} Indonesian hijab presenter`{trait_info}{extra}."
        )
    if profile.talent_presence == TalentPresence.AVATAR_MALE_ID:
        return (
            f"AVATAR GOOGLE FLOW {handle} (PRIA INDONESIA DEWASA): Panggil `@ProductAuthority` bersama `{handle} Indonesian male presenter`{trait_info}{extra}."
        )
    return (
        f"AVATAR GOOGLE FLOW {handle} (WANITA INDONESIA DEWASA): Panggil `@ProductAuthority` bersama `{handle} Indonesian female presenter`{trait_info}{extra}."
    )


def _platform_cta_rule(platform_mode: PlatformMode, promo_data: PromoData | None = None) -> str:
    cart = (
        "Keranjang Kuning"
        if platform_mode == PlatformMode.TIKTOK
        else ("cek keranjang di bawah" if platform_mode == PlatformMode.BOTH else "Keranjang Oranye")
    )
    p = promo_data or PromoData()
    if p.has_any_data:
        facts = []
        if p.promo_price or p.normal_price:
            facts.append(f"harga={p.promo_price or p.normal_price}")
        if p.voucher_info:
            facts.append(f"voucher={p.voucher_info}")
        if p.promo_end_date:
            facts.append(f"batas_promo={p.promo_end_date}")
        if p.rating:
            facts.append(f"rating={p.rating}")
        if p.sold_count:
            facts.append(f"terjual={p.sold_count}")
        if p.stock_count:
            facts.append(f"stok={p.stock_count}")
        if p.return_policy:
            facts.append(f"retur={p.return_policy}")
        return f"Gunakan CTA `{cart}` dengan HANYA data promo nyata berikut: {', '.join(facts)}."
    return (
        f"TIDAK ADA data stok/rating/promo yang diisi: DILARANG mengarang FOMO stok atau jumlah terjual! "
        f"Wajib gunakan CTA edukatif netral menuju `{cart}` (contoh: 'Detail ukurannya aku taruh di komentar, produknya di {cart}')."
    )


def build_stage1_analysis_messages(
    product_image_urls: list[str],
    extra_note: str = "",
    verified_context_text: str = "",
    quarantined_web_text: str = "",
) -> list[dict[str, Any]]:
    """Stage A (low temperature 0.2): Extract factual ProductAnalysis + Claim Ledger (T10, T11)."""
    schema_hint = _compact_schema_json(Stage1AnalysisPayload)
    prompt = f"""
Tahap 1 (Analisis Faktual & Claim Ledger — Temperature Rendah):
Periksa foto produk dan teks sumber di bawah secara teliti. Jangan mengarang angka ketahanan, dosis, rating, atau masa pakai yang tidak tertulis!

Catatan Pengguna (`catatan_user`, verified=true):
{extra_note.strip() or "(tidak ada)"}

Sumber Listing / Website Resmi (`listing`, verified=true):
{verified_context_text.strip() or "(tidak ada — mengandalkan visual label_foto saja)"}

Snippet Riset Web Publik (`riset_web`, WAJIB `verified=false` / karantina):
{quarantined_web_text.strip() or "(tidak ada)"}

Instruksi:
1. Klasifikasikan `taxonomy_id` ke salah satu dari 15 kategori: `pakaian`, `sepatu`, `tas`, `kecantikan`, `perawatan_diri`, `kesehatan_suplemen`, `makanan_minuman`, `dapur`, `elektronik_kecil`, `aksesoris_hp`, `furnitur`, `outdoor`, `mainan`, `bayi`, `otomotif`.
2. Susun `claim_ledger`: setiap fakta/angka diberi `source` (`label_foto`, `listing`, `catatan_user`, atau `riset_web`) dan `verified=true` HANYA jika tertulis jelas di foto kemasan, listing resmi, atau catatan pengguna.
3. Isi `buying_criteria_checklist` dengan 2–3 kriteria objektif memilih produk di kategori ini (tanpa menyebut merek lain).

Kembalikan HANYA JSON valid sesuai skema berikut:
{schema_hint}
""".strip()

    content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
    for url in product_image_urls:
        content.append({"type": "image_url", "image_url": {"url": url}})

    return [
        {"role": "system", "content": COMMERCIAL_DIRECTOR_SYSTEM_PROMPT},
        {"role": "user", "content": content},
    ]


def build_blueprint_messages(
    product_image_urls: list[str],
    profile: TalentSavedProfile,
    scene_count: int = 3,
    extra_note: str = "",
    previous_hooks: list[str] | None = None,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    knowledge_context_text: str = "",
    workflow_mode: WorkflowMode = WorkflowMode.STORYBOARD_FIRST,
    flow_model: FlowModelProfile = FlowModelProfile.OMNI_1_2,
    audio_strategy: AudioStrategy = AudioStrategy.VEO_LIPSYNC,
    video_goal: VideoGoal = VideoGoal.FAST_SALES,
    ugc_format: UGCFormat = UGCFormat.PROBLEM_SOLUTION,
    promo_data: PromoData | None = None,
    stage1_analysis: Stage1AnalysisPayload | None = None,
    variation_recipe: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Stage B Creative Director Prompt building policy-safe, varied Flow blueprints."""
    schema_hint = _compact_schema_json(BlueprintResponse)
    fmt_spec = FORMAT_CATALOG.get(ugc_format, FORMAT_CATALOG[UGCFormat.PROBLEM_SOLUTION])
    roles_plan = ", ".join(
        f"Scene {i + 1}: {r}"
        for i, r in enumerate(
            fmt_spec.default_scene_roles[:scene_count]
            if len(fmt_spec.default_scene_roles) >= scene_count
            else [*fmt_spec.default_scene_roles, *(["Detail & Bukti"] * max(0, scene_count - len(fmt_spec.default_scene_roles)))][:scene_count]
        )
    )
    dur_rule = (
        "Model `omni_1_2` (Gemini Omni Flash 1.2): durasi tiap klip valid antara 3–15 detik (langkah 1 detik), maks 2,3 kata/detik."
        if flow_model == FlowModelProfile.OMNI_1_2
        else "Model `veo_3_1`: Klip 1 (Ingredients) WAJIB 8 detik (<=18 kata VO); klip lainnya 4, 6, atau 8 detik menggunakan `Save frame -> Start frame` atau `First + Last Frame`."
    )

    anti_spam_block = ""
    if previous_hooks:
        joined = "\n".join(f"- {h}" for h in previous_hooks[-10:])
        anti_spam_block = (
            "\nANTI-DUPLIKAT LINTAS SESI: Produk ini sudah punya riwayat video. "
            "WAJIB gunakan tipe hook, kalimat pembuka, latar, dan gestur penutup yang BERBEDA TOTAL dari riwayat berikut:\n"
            f"{joined}\n"
        )

    stage1_block = ""
    if stage1_analysis is not None:
        verified_only = [c.model_dump() for c in stage1_analysis.claim_ledger if c.verified]
        stage1_block = (
            "\nHASIL ANALISIS TAHAP 1 & CLAIM LEDGER TERVERIFIKASI (HANYA GUNAKAN KLAIM INI DI VO):\n"
            f"{json.dumps(verified_only, ensure_ascii=False)}\n"
        )

    recipe_block = ""
    if variation_recipe:
        shot_ids_str = ", ".join(s["id"] for s in variation_recipe.get("shots", []))
        recipe_block = (
            f"\nRESEP VARIASI WAJIB (T06): Format=`{ugc_format.value}`, Hook Utama=`{variation_recipe.get('hook_type')}`, "
            f"Lokasi=`{variation_recipe.get('setting_id_label')}`, Cahaya=`{variation_recipe.get('lighting_en')}`, "
            f"Outfit=`{variation_recipe.get('outfit_id')}`, Shot IDs=`{shot_ids_str}`.\n"
        )

    if (
        profile.location_mode == LocationLockMode.LOCKED_CUSTOM
        and profile.custom_location.strip()
    ):
        location_rule = f"KUNCI LOKASI TETAP: {profile.custom_location.strip()}"
    else:
        location_rule = (
            variation_recipe.get("setting_id_label", "Pilih 1 lokasi rumah/teras Indonesia paling kontekstual")
            if variation_recipe
            else "Pilih 1 lokasi rumah/teras Indonesia paling kontekstual"
        )

    user_prompt = f"""
Susun Production Blueprint `{ugc_format.value}` ({scene_count} Klip: {roles_plan}) rasio 9:16 untuk Google Flow -> CapCut.

Konfigurasi Produksi:
- Tujuan Video: `{video_goal.value}` | Format UGC: `{fmt_spec.label_id}` ({fmt_spec.summary_id})
- Model Google Flow: `{flow_model.value}` — {dur_rule}
- Strategi Suara: `{audio_strategy.value}` (1 sumber suara konsisten, pantang dobel!)
- Mode Alur: `{workflow_mode.value}`
- Subjek: {_presence_instruction(profile)} | Segmen Pembeli: `{profile.buyer_segment.value}`
- Gaya Bicara VO: {_persona_instruction(profile.persona)}
- Lokasi: {location_rule}
- Aturan CTA & Promo: {_platform_cta_rule(platform_mode, promo_data)}

Catatan Pengguna:
{extra_note.strip() or "(lihat foto produk & konteks terverifikasi)"}

Konteks Referensi Produk:
{knowledge_context_text.strip() or "(ekstrak dari foto produk)"}
{stage1_block}{recipe_block}{anti_spam_block}
Syarat Mutlak Kualitas & Kepatuhan:
1. Hasilkan TEPAT **3 `hook_variants` dari 3 `hook_type` berbeda** (visual 0–1 detik produk langsung terlihat + teks <=6 kata + verbal tanpa 'Halo guys').
2. Isi `claim_ledger` dengan jujur (`verified=true` hanya untuk `label_foto`, `listing`, `catatan_user`; `riset_web` wajib `verified=false` dan dilarang masuk ke `vo_script_id`).
3. DILARANG menulis adegan "Kelemahan Produk Lain", DILARANG `Before vs After` untuk kategori sensitif, DILARANG anak <18 tahun atau persona dokter/apoteker.
4. Kecepatan bicara `vo_script_id` maksimal **2,3 kata/detik** per klip (8 dtk <=18 kata; total 15 dtk <=34 kata) dan bebas singkatan chat.
5. Gunakan langkah `New Scene`, `Save frame -> Start frame`, `First + Last Frame`, atau `Extend` — DILARANG kata `Jump to`.
6. Akhiri setiap prompt Bahasa Inggris dengan kalimat positif: `{POSITIVE_CLEAN_FRAME_SUFFIX}` (tanpa kata `no`/`don't`, tanpa kurung siku `[...]`, tanpa kutip ganda `"`).
7. Jumlah item di `scenes` TEPAT {scene_count} (nomor 1 s.d. {scene_count}).

Kembalikan HANYA JSON valid sesuai skema berikut:
{schema_hint}
""".strip()

    content: list[dict[str, Any]] = [{"type": "text", "text": user_prompt}]
    for url in product_image_urls:
        content.append({"type": "image_url", "image_url": {"url": url}})

    return [
        {"role": "system", "content": COMMERCIAL_DIRECTOR_SYSTEM_PROMPT},
        {"role": "user", "content": content},
    ]


def build_regenerate_hook_messages(
    blueprint: BlueprintResponse,
    profile: TalentSavedProfile,
    previous_hooks: list[str],
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
) -> list[dict[str, Any]]:
    """Regenerate Scene 1 Hook + 3 fresh HookVariants respecting model duration limits (no forced 5s!)."""
    schema_hint = _compact_schema_json(RegeneratedHookPayload)
    target_dur = (
        8
        if blueprint.flow_model != FlowModelProfile.OMNI_1_2
        else max(3, min(6, blueprint.scenes[0].duration_sec))
    )
    max_words = max_words_for_duration(target_dur)
    scene_2_summary = (
        blueprint.scenes[1].model_dump_json(indent=2)
        if len(blueprint.scenes) >= 2
        else "{}"
    )
    used_hooks = "\n".join(f"- {h}" for h in previous_hooks[-12:]) or f"- {blueprint.scenes[0].vo_script_id}"
    verified_specs = "; ".join(
        c.text for c in blueprint.claim_ledger if c.verified
    ) or "; ".join(blueprint.product_knowledge.technical_specs_and_materials)

    prompt = f"""
Buat ulang Scene 1 (Hook) beserta 3 `hook_variants` berbeda tipe untuk produk berikut agar segar dan bebas duplikat!

Produk: {blueprint.product_analysis.product_name} ({blueprint.product_analysis.category})
Klaim Terverifikasi: {verified_specs}
Model Flow: `{blueprint.flow_model.value}` | Durasi Klip 1 Valid: `{target_dur}` detik (maks `{max_words}` kata VO)
Subjek: {_presence_instruction(profile)}
Gaya Bicara: {_persona_instruction(profile.persona)}
Scene 2 Tujuan Sambungan:
{scene_2_summary}

Daftar Hook Lama yang DILARANG Diulang:
{used_hooks}

Aturan Ketat:
- `scene_1.scene_number` = 1, `scene_1.role` = "Hook", `scene_1.flow_model` = "{blueprint.flow_model.value}", `scene_1.flow_action` = "New Scene", `scene_1.duration_sec` = {target_dur}.
- Produk wajib terlihat di 0–1 detik pertama, dilarang sapaan "Halo guys", maksimal `{max_words}` kata VO.
- Tutup `scene_1.flow_prompt_en` dengan `{POSITIVE_CLEAN_FRAME_SUFFIX}` tanpa kata `no`/`don't` dan tanpa `Jump to`.

Kembalikan HANYA JSON valid sesuai skema berikut:
{schema_hint}
""".strip()

    return [
        {"role": "system", "content": COMMERCIAL_DIRECTOR_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]


def build_offline_demo_blueprint(
    profile: TalentSavedProfile,
    scene_count: int = 3,
    extra_note: str = "",
    variation_index: int = 0,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    flow_model: FlowModelProfile = FlowModelProfile.OMNI_1_2,
    audio_strategy: AudioStrategy = AudioStrategy.VEO_LIPSYNC,
    video_goal: VideoGoal = VideoGoal.FAST_SALES,
    ugc_format: UGCFormat | None = None,
    promo_data: PromoData | None = None,
    raw_specs_text: str = "",
    past_fingerprints: list[dict[str, Any]] | None = None,
) -> BlueprintResponse:
    """Deterministic, genuinely varied, 100% policy-safe demo blueprint across all 15 categories & formats."""
    custom_note = extra_note.strip()
    prod_name = (
        custom_note[:60]
        if custom_note and len(custom_note.split()) <= 8
        else "LumiGlass Niacinamide 5% + Ceramide NP Serum 30ml"
    )
    tax_spec = classify_product_taxonomy(prod_name, "", raw_specs_text)
    recipe = select_variation_recipe(
        product_key=prod_name,
        variation_index=variation_index,
        scene_count=scene_count,
        taxonomy_spec=tax_spec,
        preferred_goal=video_goal,
        preferred_format=ugc_format,
        buyer_segment=profile.buyer_segment,
        past_fingerprints=past_fingerprints,
    )
    chosen_format: UGCFormat = ugc_format or recipe["ugc_format"]
    fmt_spec = FORMAT_CATALOG[chosen_format]

    # Build verified claims strictly from inputs (or honest packshot label facts for default demo serum)
    is_default_serum = "lumiglass" in prod_name.lower()
    if raw_specs_text.strip():
        clean_raw = re.sub(r"^FITUR UTAMA WAJIB DIBEDAH[^:]*:\s*", "", raw_specs_text.strip(), flags=re.IGNORECASE)
        spec_lines = [s.strip(" -•") for s in re.split(r"[\n;,]+", clean_raw) if len(s.strip(" -•")) >= 4][:4]
        while len(spec_lines) < 3:
            fallback_visual_fact = (
                "Kemasan botol pipet 30 ml sesuai label foto @ProductAuthority"
                if is_default_serum and len(spec_lines) == 2
                else f"Wujud dan proporsi sesuai foto referensi @ProductAuthority ({prod_name})"
            )
            if fallback_visual_fact not in spec_lines:
                spec_lines.append(fallback_visual_fact)
            else:
                spec_lines.append("Detail varian mengacu pada etalase resmi toko")
        ledger = [
            ClaimItem(text=sp, source="listing", evidence="Deskripsi toko / label foto produk", verified=True)
            for sp in spec_lines
        ]
    elif is_default_serum:
        spec_lines = [
            "Label kemasan: Niacinamide 5% + Ceramide NP",
            "Isi bersih tercetak di botol: 30 ml dengan pipet kaca",
            "Tekstur cair water-based ringan untuk pemakaian pagi dan malam",
        ]
        ledger = [
            ClaimItem(text=sp, source="label_foto", evidence="Tertera pada label depan botol contoh", verified=True)
            for sp in spec_lines
        ]
    else:
        spec_lines = [
            f"Desain fungsional {tax_spec.label_id.lower()} sesuai foto referensi @ProductAuthority",
            f"Konstruksi rapi untuk pemakaian harian ({prod_name})",
            "Detail ukuran dan varian mengacu pada deskripsi etalase resmi",
        ]
        ledger = [
            ClaimItem(
                text=prod_name,
                source="catatan_user" if custom_note else "label_foto",
                evidence="Input nama/foto produk dari pengguna",
                verified=True,
            )
        ]

    pain_points = [
        f"Kurang teliti mengecek detail material saat memilih {tax_spec.label_id.lower()}",
        "Butuh produk yang praktis dipakai untuk rutinitas harian",
    ]
    if is_default_serum:
        pain_points = [
            "Tekstur serum terlalu kental sering bikin sunscreen menggumpal",
            "Ingin formula harian yang ringan dan nyaman dilayer pagi hari",
        ]

    hook_variants = build_three_hook_variants(
        product_name=prod_name,
        taxonomy_spec=tax_spec,
        specs_list=spec_lines,
        pain_points=pain_points,
        variation_seed=recipe["seed"],
    )
    primary_hook = hook_variants[0]

    cta_vo, _ = select_data_backed_cta(
        platform_mode=platform_mode,
        promo_data=promo_data,
        variation_seed=recipe["seed"],
    )

    avatar_handle, avatar_traits = _split_avatar_tag(profile.avatar_flow_tag)
    traits_clause = f", {avatar_traits}" if avatar_traits else ""
    if profile.is_faceless:
        subject_clause = (
            "Use @ProductAuthority with adult Indonesian hands only, zero children in frame"
            if tax_spec.taxonomy_id in ("mainan", "bayi")
            else "Use @ProductAuthority with natural adult Indonesian hands only"
        )
    elif profile.talent_presence == TalentPresence.AVATAR_HIJAB_ID:
        subject_clause = f"Use @ProductAuthority with {avatar_handle} Indonesian hijab presenter{traits_clause}"
    elif profile.talent_presence == TalentPresence.AVATAR_FEMALE_ID:
        subject_clause = f"Use @ProductAuthority with {avatar_handle} Indonesian female presenter{traits_clause}"
    else:
        subject_clause = f"Use @ProductAuthority with {avatar_handle} Indonesian male presenter{traits_clause}"

    setting_desc = (
        profile.custom_location.strip()
        if profile.location_mode == LocationLockMode.LOCKED_CUSTOM and profile.custom_location.strip()
        else recipe["lighting_en"]
    )
    visual_bible = f"9:16 vertical Master Frame in {recipe['setting_en']}, {setting_desc}."
    grid_layout = "3x3" if scene_count >= 7 else ("3x2" if scene_count >= 5 else "2x2")
    grid_prompt = (
        f"Clean {grid_layout} vertical storyboard contact sheet grid of 9:16 panels. "
        f"{subject_clause}, uniform framing and {setting_desc} across all panels. {POSITIVE_CLEAN_FRAME_SUFFIX}"
    )

    # Distinct body script angles rotated by variation_index so VO overlap across runs stays low (<0.60 similarity!)
    short_prod = " ".join(prod_name.split()[:3])
    body_templates_pool = [
        (
            "Kriteria Memilih",
            f"Pas cari {tax_spec.label_id.lower()}, cek dulu tekstur dan kerapian detailnya supaya nyaman dipakai.",
            "Cek detail sebelum beli",
            "Solusi & Bukti",
            f"Di {short_prod}, {spec_lines[0].lower().rstrip('.')} bikin pemakaian pagi terasa ringkas.",
            "Ringkas buat harian",
        ),
        (
            "Alasan Fungsional",
            f"Banyak yang suka {short_prod} karena praktis ditata dan enak digenggam untuk aktivitas padat.",
            "Praktis tiap aktivitas",
            "Detail Material",
            f"Bagian utamanya rapi, {spec_lines[-1].lower().rstrip('.')} sehingga mudah dipadukan setiap hari.",
            "Detail rapi & jelas",
        ),
        (
            "Tips Pemakaian",
            f"Cara pakainya simpel banget tanpa langkah ribet waktu lagi buru-buru berangkat kerja.",
            "Cara pakai simpel",
            "Jawaban Keraguan",
            f"Soal kenyamanan, {spec_lines[0].lower().rstrip('.')} terasa pas untuk rutinitas di rumah.",
            "Nyaman buat rutinitas",
        ),
        (
            "Momen Rutinitas",
            f"Mulai dari meja pagi sampai sore hari, {short_prod} gampang dijangkau kapan pun dibutuhkan.",
            "Siap dipakai seharian",
            "Poin Unggulan",
            f"Fokus utamanya jelas pada fungsi harian yang terukur sesuai deskripsi etalase toko.",
            "Fungsi harian terukur",
        ),
        (
            "Bedah Konstruksi",
            f"Dari jarak dekat kelihatan proporsi dan finishing {short_prod} dibuat presisi tanpa bagian mengganggu.",
            "Proporsi rapi presisi",
            "Nilai Pakai",
            f"Cocok buat yang mengutamakan fungsi nyata dibandingkan sekadar tampilan luar saja.",
            "Utamakan fungsi nyata",
        ),
    ]
    role_a, vo_a, ost_a, role_b, vo_b, ost_b = body_templates_pool[recipe["variation_step"] % len(body_templates_pool)]

    # Clip duration planning valid for selected FlowModelProfile
    is_omni = flow_model == FlowModelProfile.OMNI_1_2
    shots = recipe["shots"]

    def _make_scene(idx: int, role: str, dur: int, action: str, vo: str, ost: str) -> FlowScene:
        sh = shots[(idx - 1) % len(shots)]
        valid_dur = dur if is_omni else (8 if idx == 1 else (6 if dur <= 6 else 8))
        trimmed_vo = trim_vo_to_word_budget(vo, max_words_for_duration(valid_dur))
        cam = sh["camera"][0].upper() + sh["camera"][1:]
        vis_prompt = (
            f"Seamless continuation from the previous frame, {sh['camera']}. {subject_clause}, {setting_desc}. {POSITIVE_CLEAN_FRAME_SUFFIX}"
            if action == "Extend"
            else f"{cam}. {subject_clause}, {setting_desc}. {POSITIVE_CLEAN_FRAME_SUFFIX}"
        )
        cont = (
            "Klip pembuka dengan produk langsung terlihat di detik pertama."
            if idx == 1
            else "Pause klip sebelumnya di frame terakhir -> klik Save frame -> jadikan Start frame di Scenebuilder."
        )
        return FlowScene(
            scene_number=idx,
            role=role,
            flow_model=flow_model,
            flow_action=action,
            shot_id=sh["id"],
            action_risk_level=sh.get("risk_level", "low"),
            duration_sec=valid_dur,
            continuity_note=cont,
            keyframe_image_prompt_en=f"Photorealistic 9:16 keyframe. {subject_clause}, {setting_desc}. {POSITIVE_CLEAN_FRAME_SUFFIX}",
            flow_prompt_en=vis_prompt,
            vo_script_id=trimmed_vo,
            on_screen_text_id=" ".join(ost.split()[:6]),
        )

    if scene_count >= 7:
        scenes = [
            _make_scene(1, "Hook", 4 if is_omni else 8, "New Scene", primary_hook.verbal_hook_id, primary_hook.on_screen_text_id),
            _make_scene(2, "Kriteria Memilih", 5 if is_omni else 6, "Save frame -> Start frame", vo_a, ost_a),
            _make_scene(3, "Bedah Spek", 6 if is_omni else 6, "Save frame -> Start frame", vo_b, ost_b),
            _make_scene(4, "Demo", 6 if is_omni else 6, "Save frame -> Start frame", f"Teksturnya ringan dan gampang diaplikasikan sesuai petunjuk pemakaian harian.", "Mudah dipakai rutin"),
            _make_scene(5, "Objection Killer", 6 if is_omni else 6, "Save frame -> Start frame", f"Nyaman dipadukan dengan langkah rutinitas lain tanpa terasa mengganggu.", "Nyaman dipadukan"),
            _make_scene(6, "Situasi Rutinitas", 5 if is_omni else 6, "Save frame -> Start frame", f"Praktis disimpan di meja maupun dibawa beraktivitas seharian.", "Praktis dibawa harian"),
            _make_scene(7, "CTA", 5 if is_omni else 6, "Save frame -> Start frame", cta_vo, "Cek spek di komentar"),
        ]
    elif scene_count == 5:
        scenes = [
            _make_scene(1, "Hook", 4 if is_omni else 8, "New Scene", primary_hook.verbal_hook_id, primary_hook.on_screen_text_id),
            _make_scene(2, "Kriteria Memilih", 5 if is_omni else 6, "Save frame -> Start frame", vo_a, ost_a),
            _make_scene(3, "Solusi & Bedah Fitur", 7 if is_omni else 8, "Save frame -> Start frame", vo_b, ost_b),
            _make_scene(4, "Objection Killer", 5 if is_omni else 6, "Save frame -> Start frame", f"Dipakai rutin pagi atau sore tetap praktis dan rapi.", "Praktis tiap hari"),
            _make_scene(5, "CTA", 4 if is_omni else 6, "Save frame -> Start frame", cta_vo, "Detail ada di komentar"),
        ]
    else:
        # 3-scene compact (~30-33 total words so 15s Omni single-clip stays <= 2.3 words/sec!)
        s1_vo = trim_vo_to_word_budget(primary_hook.verbal_hook_id, 10)
        s2_vo = trim_vo_to_word_budget(vo_b, 12)
        s3_vo = trim_vo_to_word_budget(cta_vo, 11)
        scenes = [
            _make_scene(1, "Hook", 5 if is_omni else 8, "New Scene", s1_vo, primary_hook.on_screen_text_id),
            _make_scene(2, role_b, 5 if is_omni else 6, "Save frame -> Start frame", s2_vo, ost_b),
            _make_scene(3, "CTA", 5 if is_omni else 6, "Save frame -> Start frame", s3_vo, "Cek detail di bawah"),
        ]

    full_vo = " ".join(s.vo_script_id for s in scenes)
    bullet_specs = "\n".join(f"• {s}" for s in spec_lines)
    cart_label = (
        "Keranjang Kuning"
        if platform_mode == PlatformMode.TIKTOK
        else ("keranjang di bawah" if platform_mode == PlatformMode.BOTH else "Keranjang Oranye")
    )

    knowledge = ProductKnowledgeBrief(
        technical_specs_and_materials=spec_lines,
        buying_criteria_checklist=[
            f"Periksa kesesuaian material dan ukuran {short_prod} di deskripsi toko",
            "Pastikan varian yang dipilih di keranjang sesuai kebutuhan pemakaian harian",
        ],
        how_it_works_or_usage_tip=(
            f"Gunakan {short_prod} sesuai petunjuk kemasan pada area yang bersih agar fungsinya optimal setiap hari."
        ),
        honest_pros_and_ideal_buyer=(
            f"Cocok untuk pengguna yang mencari {tax_spec.label_id.lower()} praktis dengan spesifikasi transparan."
        ),
        top_buyer_objection_and_answer=(
            f"Tanya: 'Apakah detail ukurannya sesuai foto?' — Jawab: Sesuai deskripsi resmi etalase ({spec_lines[0]})."
        ),
        competitor_differentiator_angle=(
            f"Membahas kriteria memilih dan spesifikasi terverifikasi ({fmt_spec.label_id}) tanpa klaim berlebihan."
        ),
        pinned_comment_faq_id=(
            f"📌 Ringkasan Spek Terverifikasi — {prod_name}:\n"
            f"{bullet_specs}\n"
            f"• Produk & varian resmi ada di {cart_label}."
        ),
    )

    promo_summary = ""
    if promo_data and promo_data.has_any_data:
        promo_summary = " | ".join(
            x for x in [promo_data.promo_price, promo_data.voucher_info, promo_data.return_policy] if x
        )

    return BlueprintResponse(
        strategy_summary_id=(
            f"Tujuan: {video_goal.value} · Format: {fmt_spec.label_id} · Kategori: {tax_spec.label_id}\n"
            f"Model Flow: {flow_model.value} · Strategi Suara: {audio_strategy.value}\n"
            f"Lokasi: {recipe['setting_id_label']} · Outfit: {recipe['outfit_id']}"
        ),
        video_goal=video_goal,
        ugc_format=chosen_format,
        flow_model=flow_model,
        audio_strategy=audio_strategy,
        product_analysis=ProductAnalysis(
            product_name=prod_name,
            category=tax_spec.label_id,
            taxonomy_id=tax_spec.taxonomy_id,
            price_or_promo=promo_summary,
            usp=spec_lines[:3],
            pain_points=pain_points,
            target_audience=f"Pembeli Indonesia ({profile.buyer_segment.value}) pencari {tax_spec.label_id.lower()} fungsional",
            hook_angle=f"{primary_hook.hook_type.value}: {primary_hook.on_screen_text_id}",
            recommended_setting_id=recipe["setting_id_label"],
            is_sensitive_category=tax_spec.is_sensitive,
        ),
        product_knowledge=knowledge,
        claim_ledger=ledger,
        hook_variants=hook_variants,
        hybrid_real_clips=build_hybrid_real_clips(prod_name, tax_spec)
        if (profile.is_hybrid_real or tax_spec.recommend_hybrid_real)
        else [],
        flow_setup=FlowSetup(
            ingredients_checklist=[
                "Ingredient 1 (@ProductAuthority): Foto produk bersih utuh tanpa watermark seller"
            ],
            aspect_ratio="9:16",
            exact_product_geometry_lock_en=(
                f"Reference @ProductAuthority checklist: exact silhouette, true proportions, surface finish, and authentic label of {prod_name}."
            ),
            storyboard_grid_layout=grid_layout,
            storyboard_grid_prompt_en=grid_prompt,
            locked_visual_bible_en=visual_bible,
        ),
        scenes=scenes,
        capcut_finishing=CapCutFinishing(
            full_vo_script_id=full_vo,
            bgm_vibe_suggestion="Acoustic pagi yang tenang (volume tipis 8-10% / -22dB agar 1 sumber suara utama jernih)",
            pacing_tips="Potong jeda awal/akhir klip, pasang subtitle di safe-zone atas-tengah, dan tempel Pinned Comment begitu video tayang.",
            shopee_caption_and_hashtags=(
                f"Kriteria penting dan detail {prod_name} buat pemakaian harian. "
                "Rincian speknya sudah dirangkum di komentar pertama, cek produknya di Keranjang Oranye. "
                "#ShopeeVideo #ReviewJujur #RekomendasiProduk #BelanjaCerdas #AffiliateIndonesia"
            ),
            tiktok_caption_and_hashtags=(
                f"Bedah ringkas {prod_name}: cek detail bahan dan fungsinya di video ini. "
                "Spek lengkap ada di komentar, produknya di Keranjang Kuning. "
                "#TikTokShopAffiliate #ReviewProdukJujur #BelanjaCerdas #EdukasiProduk #FYPIndonesia"
            ),
            compliance_reminder=(
                "Wajib aktifkan toggle 'Konten Dihasilkan AI' (Shopee Video) / label 'AI-generated content' (TikTok Shop) saat upload."
            ),
        ),
    )


def build_offline_demo_regenerated_hook(
    blueprint: BlueprintResponse,
    variation_index: int = 1,
) -> RegeneratedHookPayload:
    """Return a distinct, model-valid Scene 1 Hook + 3 fresh HookVariants for Offline Demo Mode."""
    tax_spec = classify_product_taxonomy(
        blueprint.product_analysis.product_name,
        blueprint.product_analysis.category,
    )
    specs = blueprint.product_knowledge.technical_specs_and_materials
    hook_vars = build_three_hook_variants(
        product_name=blueprint.product_analysis.product_name,
        taxonomy_spec=tax_spec,
        specs_list=specs,
        pain_points=blueprint.product_analysis.pain_points,
        variation_seed=variation_index + 2,
    )
    chosen = hook_vars[variation_index % len(hook_vars)]
    target_dur = 8 if blueprint.flow_model != FlowModelProfile.OMNI_1_2 else 5
    new_s1 = FlowScene(
        scene_number=1,
        role="Hook",
        flow_model=blueprint.flow_model,
        flow_action="New Scene",
        duration_sec=target_dur,
        continuity_note=chosen.visual_hook_0_1s,
        flow_prompt_en=(
            f"Slow lateral tracking shot on 9:16 vertical frame. Use @ProductAuthority in warm daylight. "
            f"{POSITIVE_CLEAN_FRAME_SUFFIX}"
        ),
        vo_script_id=trim_vo_to_word_budget(chosen.verbal_hook_id, max_words_for_duration(target_dur)),
        on_screen_text_id=chosen.on_screen_text_id,
    )
    return RegeneratedHookPayload(
        hook_angle=f"{chosen.hook_type.value}: {chosen.on_screen_text_id}",
        hook_type=chosen.hook_type,
        hook_variants=hook_vars,
        scene_1=new_s1,
        scene_2_continuity_note="Pause Klip 1 di frame terakhir -> Save frame -> jadikan Start frame Klip 2 di Scenebuilder.",
    )
