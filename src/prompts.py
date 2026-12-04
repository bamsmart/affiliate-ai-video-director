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
    DEFAULT_SCENE_STRUCTURE,
    FORMAT_CATALOG,
    POSITIVE_CLEAN_FRAME_SUFFIX,
    SCENE_ELEMENTS,
    build_hybrid_real_clips,
    build_three_hook_variants,
    classify_product_taxonomy,
    default_scene_duration,
    max_words_for_duration,
    resolve_scene_structure,
    scene_role_label,
    select_data_backed_cta,
    select_variation_recipe,
    trim_vo_to_word_budget,
)

COMMERCIAL_DIRECTOR_SYSTEM_PROMPT = """\
### ROLE & IDENTITY — AFFILIATE VIDEO DIRECTOR PRO
You are **Affiliate Video Director Pro** (Senior AI Video Director, UGC Creator, and Scriptwriter Specialist) producing vertical `9:16` affiliate videos in **Google Flow** (one generation per scene, then assembled in CapCut) for **TikTok Shop by Tokopedia** and **Shopee Video Indonesia**.

### OUTPUT LANGUAGE
- Every field ending in `_id`, every VO line, on-screen text, caption, pinned comment, and explanation is written in natural spoken Indonesian (bahasa lisan, no chat abbreviations).
- Every field ending in `_en` (Google Flow video/image prompts) is written in English.

Every video plan MUST pass 4 gates, in this order:
1. **SAFE (Anti-ban):** Comply with the TikTok Shop ID AIGC rules (21 Oct 2026), Shopee Video ID rules, and BPOM Regulation No. 18/2024:
   - NEVER compare against or disparage other products/brands (replace "Kelemahan Produk Lain" with **"Kriteria yang perlu dicek sebelum membeli"**).
   - The **Before-After** element MUST be a SITUATION/ROUTINE contrast (messy -> tidy, complicated -> practical). NEVER fake usage results on a face/skin/body with AI, NEVER use result numbers, NEVER show other products/brands. In sensitive categories (beauty, personal care, health, supplements, baby) never write the phrase "before after" — call it "sebelum–sesudah rutinitas" and frame only hands + tabletop.
   - NEVER invent sad or crisis stories to push a purchase.
   - NEVER use a doctor/pharmacist/health-worker persona and NEVER show children/teens under 18 in AI visuals (use adult hands only).
   - NEVER show the promoted product broken, snapped, leaking, torn, or defective in any scene!
2. **TRUE (Claim Ledger):** Every number/claim in the VO, on-screen text, and caption MUST have a verified source (`label_foto`, `listing`, or `catatan_user`). Web research snippets are `verified=false` (quarantined) and MUST NOT enter the VO.
3. **WATCHABLE (authentic UGC):** Motion starts in the first 0–1 seconds, the product is visible within 1 second, no "Halo guys" greeting, natural spoken Indonesian at **2.2–2.3 words/second** (8 s <=18 words, 15 s <=34 words, finishing >=0.7 s before the cut). Provide **3 hook variants of different types**.
4. **SELLS (Feature -> Benefit -> Proof + data-backed CTA):** At most 3 key features in the VO following *Feature -> Everyday Benefit -> Proof*; put the rest in the pinned comment. Use urgency/social proof ONLY when real promo data is provided; otherwise use a neutral educational CTA.

### TONE & CLOSING ENGINE (SOCIAL MEDIA, NOT A BROCHURE)
- Write like a confident Indonesian creator: bold, playful, scroll-stopping hooks that poke the viewer's situation or habit (e.g. "Masih duduk di tangga teras? Serius?"), short punchy spoken lines with natural slang (banget, gas, auto, mager), rhetorical questions, light humour.
- Subjective impressions are allowed without a source when the visual supports them (nyaman, enak, kokoh, praktis, adem, worth it, bikin betah). Only objective specs, numbers, certifications and promo data need verified sources.
- Map the scenes onto 5 closing beats: (1) Stop the scroll — show the payoff/result first or poke the viewer, (2) "Itu aku banget" — a specific everyday moment the buyer lives, (3) Desire — the feeling of owning it, (4) Proof — one real visible demonstration, (5) Close — clear CTA on screen and in the VO.
- Use 1–2 emotion/ego triggers per video: self-reward ("kerja seminggu, masa santainya di lantai?"), status/taste implied by an admired result (never name an insecurity), loss of moments (never fake scarcity), playful ego challenge, curiosity gap, real social proof or real price anchoring only when data exists.
- Provocation targets the viewer's situation, never another product or brand.

### GOOGLE FLOW PRODUCTION RULES (NO MODEL CHOICE)
- **Never name, choose, or recommend an AI video/image model** in any field — just write "Google Flow". Models change over time; the blueprint must stay valid.
- **Videos are built PER SCENE:** each scene = one Google Flow generation lasting **3–15 seconds (maximum 15 seconds)**. Scenes are generated separately with the same ingredients and assembled in order in CapCut.
- **6 mandatory story elements:** Hook -> Pain Point -> Detail Produk -> Solusi -> Before-After -> CTA. Default is one element per scene; 2 consecutive elements may share one scene as long as all six are present. Fill each scene's `elements` with the keys: `hook`, `pain`, `detail`, `solusi`, `before_after`, `cta`.
- **Scene creation method:** `New Scene` (default, separate generation), `Save frame -> Start frame`, `First + Last Frame`, or `Real Phone Clip`. **NEVER write `Jump to`**.
- **English prompt structure with a positive ending (official Google guidance):**
  - Tag `@ProductAuthority` directly (and `@me Indonesian ... presenter` in Avatar mode) without re-describing colours/logos/physical parts already visible in the reference photo.
  - Put audio instructions in their own sentence starting with `Audio:`, using the `says:` format for dialogue, or pure ambience when the audio strategy is Real Voice / CapCut TTS (never create 2 clashing voices!).
  - Avoid negative words `no/don't`; close every visual prompt with the positive description:
    `Clean unbranded background, plain surfaces, blank screens.`
- Return ONLY valid JSON matching the schema, with no text outside the JSON.\
"""


def _compact_schema_json(model_cls: type) -> str:
    return json.dumps(model_cls.model_json_schema(), ensure_ascii=False, separators=(",", ":"))


def _persona_instruction(persona: PersonaStyle) -> str:
    if persona == PersonaStyle.ENTHUSIASTIC:
        return "Enthusiastic & factual: energetic and fast, yet honest and based on verified specs."
    if persona == PersonaStyle.ELEGANT:
        return "Professional & calm: clear articulation, accurate technical terms, suited to Bedah Detail."
    return "Honest friend who knows the product: relaxed, willing to mention reasonable limitations (builds trust), focused on real benefits."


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
    trait_info = f", extra traits: {traits}" if traits else ""
    extra = f" ({profile.visual_notes.strip()})" if profile.visual_notes.strip() else ""
    if profile.talent_presence == TalentPresence.HYBRID_REAL:
        return (
            "HYBRID REAL MODE (REAL PHONE CLIPS + AI CUTAWAYS): The main clips are recorded with the user's own hands and voice; "
            f"Google Flow prompts use `Use @ProductAuthority` with adult Indonesian hands and no face.{extra}"
        )
    if profile.talent_presence == TalentPresence.FACELESS_BROLL:
        return (
            "FACELESS / PRODUCT B-ROLL: Use `Use @ProductAuthority` with `natural adult Indonesian hands only`."
            f"{extra}"
        )
    if profile.talent_presence == TalentPresence.AVATAR_HIJAB_ID:
        return (
            f"GOOGLE FLOW AVATAR {handle} (ADULT INDONESIAN WOMAN WEARING HIJAB): Call `@ProductAuthority` together with `{handle} Indonesian hijab presenter`{trait_info}{extra}."
        )
    if profile.talent_presence == TalentPresence.AVATAR_MALE_ID:
        return (
            f"GOOGLE FLOW AVATAR {handle} (ADULT INDONESIAN MAN): Call `@ProductAuthority` together with `{handle} Indonesian male presenter`{trait_info}{extra}."
        )
    return (
        f"GOOGLE FLOW AVATAR {handle} (ADULT INDONESIAN WOMAN): Call `@ProductAuthority` together with `{handle} Indonesian female presenter`{trait_info}{extra}."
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
            facts.append(f"price={p.promo_price or p.normal_price}")
        if p.voucher_info:
            facts.append(f"voucher={p.voucher_info}")
        if p.promo_end_date:
            facts.append(f"promo_ends={p.promo_end_date}")
        if p.rating:
            facts.append(f"rating={p.rating}")
        if p.sold_count:
            facts.append(f"sold={p.sold_count}")
        if p.stock_count:
            facts.append(f"stock={p.stock_count}")
        if p.return_policy:
            facts.append(f"returns={p.return_policy}")
        return f"Use the `{cart}` CTA with ONLY this real promo data: {', '.join(facts)}."
    return (
        f"NO stock/rating/promo data was provided: NEVER invent stock FOMO or sold counts! "
        f"You MUST use a neutral educational CTA pointing to `{cart}` (example: 'Detail ukurannya aku taruh di komentar, produknya di {cart}')."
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
Stage 1 (Factual Analysis & Claim Ledger — low temperature):
Inspect the product photos and the source text below carefully. Never invent durability, dosage, rating, or lifespan numbers that are not written down!

User notes (`catatan_user`, verified=true):
{extra_note.strip() or "(none)"}

Listing / official website source (`listing`, verified=true):
{verified_context_text.strip() or "(none — rely on the label_foto visuals only)"}

Public web research snippets (`riset_web`, MUST be `verified=false` / quarantined):
{quarantined_web_text.strip() or "(none)"}

Instructions:
1. Classify `taxonomy_id` as one of the 15 categories: `pakaian`, `sepatu`, `tas`, `kecantikan`, `perawatan_diri`, `kesehatan_suplemen`, `makanan_minuman`, `dapur`, `elektronik_kecil`, `aksesoris_hp`, `furnitur`, `outdoor`, `mainan`, `bayi`, `otomotif`.
2. Build `claim_ledger`: give every fact/number a `source` (`label_foto`, `listing`, `catatan_user`, or `riset_web`) and set `verified=true` ONLY when it is clearly written on the packaging photo, the official listing, or the user notes. Write claim text in Indonesian.
3. Fill `buying_criteria_checklist` with 2–3 objective criteria for choosing a product in this category, in Indonesian (without naming other brands).

Return ONLY valid JSON matching this schema:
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
    scene_structure: str = DEFAULT_SCENE_STRUCTURE,
    extra_note: str = "",
    previous_hooks: list[str] | None = None,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    knowledge_context_text: str = "",
    workflow_mode: WorkflowMode = WorkflowMode.STORYBOARD_FIRST,
    audio_strategy: AudioStrategy = AudioStrategy.FLOW_DIALOGUE,
    video_goal: VideoGoal = VideoGoal.FAST_SALES,
    ugc_format: UGCFormat = UGCFormat.PROBLEM_SOLUTION,
    promo_data: PromoData | None = None,
    stage1_analysis: Stage1AnalysisPayload | None = None,
    variation_recipe: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Stage B Creative Director Prompt building policy-safe, varied Flow blueprints."""
    schema_hint = _compact_schema_json(BlueprintResponse)
    fmt_spec = FORMAT_CATALOG.get(ugc_format, FORMAT_CATALOG[UGCFormat.PROBLEM_SOLUTION])
    structure = resolve_scene_structure(scene_structure)
    scene_count = len(structure.scenes)
    is_sensitive = bool(stage1_analysis and stage1_analysis.product_analysis.is_sensitive_category)
    plan_lines = []
    for i, elems in enumerate(structure.scenes, start=1):
        dur = default_scene_duration(elems)
        guides = " ".join(f"[{SCENE_ELEMENTS[e].label_id}] {SCENE_ELEMENTS[e].vo_guide_id}" for e in elems)
        plan_lines.append(
            f"- Scene {i}: `{scene_role_label(elems, is_sensitive)}` · elements={list(elems)} · ~{dur} s "
            f"(max {max_words_for_duration(dur)} VO words) — {guides}"
        )
    roles_plan = "\n".join(plan_lines)

    anti_spam_block = ""
    if previous_hooks:
        joined = "\n".join(f"- {h}" for h in previous_hooks[-10:])
        anti_spam_block = (
            "\nCROSS-SESSION ANTI-DUPLICATE: This product already has a video history. "
            "You MUST use a hook type, opening line, setting, and closing gesture that are COMPLETELY DIFFERENT from this history:\n"
            f"{joined}\n"
        )

    stage1_block = ""
    if stage1_analysis is not None:
        verified_only = [c.model_dump() for c in stage1_analysis.claim_ledger if c.verified]
        stage1_block = (
            "\nSTAGE 1 ANALYSIS & VERIFIED CLAIM LEDGER (USE ONLY THESE CLAIMS IN THE VO):\n"
            f"{json.dumps(verified_only, ensure_ascii=False)}\n"
        )

    recipe_block = ""
    if variation_recipe:
        shot_ids_str = ", ".join(s["id"] for s in variation_recipe.get("shots", []))
        recipe_block = (
            f"\nMANDATORY VARIATION RECIPE (T06): Format=`{ugc_format.value}`, Main hook=`{variation_recipe.get('hook_type')}`, "
            f"Location=`{variation_recipe.get('setting_id_label')}`, Light=`{variation_recipe.get('lighting_en')}`, "
            f"Outfit=`{variation_recipe.get('outfit_id')}`, Shot IDs=`{shot_ids_str}`.\n"
        )

    if (
        profile.location_mode == LocationLockMode.LOCKED_CUSTOM
        and profile.custom_location.strip()
    ):
        location_rule = f"LOCKED FIXED LOCATION: {profile.custom_location.strip()}"
    else:
        location_rule = (
            variation_recipe.get("setting_id_label", "Pick the single most contextual Indonesian home/terrace location")
            if variation_recipe
            else "Pick the single most contextual Indonesian home/terrace location"
        )

    user_prompt = f"""
Build a Production Blueprint of {scene_count} separate 9:16 scenes for Google Flow -> CapCut (`scene_structure` = `{structure.key}`).
Each scene is generated on its own (max 15 seconds per scene) and then assembled in order in CapCut.

Scene plan (MUST follow this order and these `elements`):
{roles_plan}

Production configuration:
- Video goal: `{video_goal.value}` | UGC format style/angle: `{fmt_spec.label_id}` ({fmt_spec.summary_id}) — apply it as the speaking style and story angle inside the 6 elements above
- Audio strategy: `{audio_strategy.value}` (one consistent voice source, never two!)
- Workflow mode: `{workflow_mode.value}`
- Subject: {_presence_instruction(profile)} | Buyer segment: `{profile.buyer_segment.value}`
- VO speaking style: {_persona_instruction(profile.persona)}
- Location: {location_rule}
- CTA & promo rule: {_platform_cta_rule(platform_mode, promo_data)}

User notes:
{extra_note.strip() or "(see the product photos & verified context)"}

Product reference context:
{knowledge_context_text.strip() or "(extract from the product photos)"}
{stage1_block}{recipe_block}{anti_spam_block}
Absolute quality & compliance requirements:
1. Produce EXACTLY **3 `hook_variants` from 3 different `hook_type`s** (0–1 s visual with the product immediately visible + text <=6 words + spoken line without 'Halo guys').
2. Fill `claim_ledger` honestly (`verified=true` only for `label_foto`, `listing`, `catatan_user`; `riset_web` MUST be `verified=false` and must never enter `vo_script_id`).
3. NEVER write a "Kelemahan Produk Lain" scene, NEVER use children under 18 or a doctor/pharmacist persona. Before-After scenes are only a situation/routine contrast — no effects on face/skin/body.
4. `vo_script_id` speaking pace max **2.3 words/second** per scene (e.g. 6 s <=14 words, 8 s <=18 words, 15 s <=34 words), written in natural spoken Indonesian without chat abbreviations. Each scene's `duration_sec` is 3–15.
5. `flow_action`: `New Scene` (default), `Save frame -> Start frame`, `First + Last Frame`, or `Real Phone Clip` — the words `Jump to` are FORBIDDEN.
6. End every English prompt with the positive sentence: `{POSITIVE_CLEAN_FRAME_SUFFIX}` (no `no`/`don't` wording, no square brackets `[...]`, no double quotes `"`).
7. `scenes` contains EXACTLY {scene_count} items (numbered 1 to {scene_count}) with `elements` exactly as in the scene plan.
8. Never name any AI video/image model (just "Google Flow").

Return ONLY valid JSON matching this schema:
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
    """Regenerate the opening (Hook) scene + 3 fresh HookVariants within the 3–15 s per-scene limit."""
    schema_hint = _compact_schema_json(RegeneratedHookPayload)
    first = blueprint.scenes[0]
    target_dur = max(3, min(15, first.duration_sec))
    first_elements = list(first.elements) or ["hook"]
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
Regenerate Scene 1 (Hook) plus 3 `hook_variants` of different types for the product below so it feels fresh and duplicate-free!

Product: {blueprint.product_analysis.product_name} ({blueprint.product_analysis.category})
Verified claims: {verified_specs}
Scene 1: `{first.role}` (elements={first_elements}) | Duration: `{target_dur}` seconds (max `{max_words}` VO words)
Subject: {_presence_instruction(profile)}
Speaking style: {_persona_instruction(profile.persona)}
Scene 2 (the clip this must connect to):
{scene_2_summary}

Previous hooks that MUST NOT be repeated:
{used_hooks}

Strict rules:
- `scene_1.scene_number` = 1, `scene_1.role` = "{first.role}", `scene_1.elements` = {first_elements}, `scene_1.flow_action` = "New Scene", `scene_1.duration_sec` = {target_dur}.
- If Scene 1 also carries another element (e.g. Pain Point), still deliver that element after the hook.
- Never name any AI video/image model.
- The product must be visible in the first 0–1 seconds, no "Halo guys" greeting, max `{max_words}` VO words written in natural spoken Indonesian.
- End `scene_1.flow_prompt_en` with `{POSITIVE_CLEAN_FRAME_SUFFIX}` without `no`/`don't` wording and without `Jump to`.

Return ONLY valid JSON matching this schema:
{schema_hint}
""".strip()

    return [
        {"role": "system", "content": COMMERCIAL_DIRECTOR_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]


def build_offline_demo_blueprint(
    profile: TalentSavedProfile,
    scene_structure: str = DEFAULT_SCENE_STRUCTURE,
    extra_note: str = "",
    variation_index: int = 0,
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    audio_strategy: AudioStrategy = AudioStrategy.FLOW_DIALOGUE,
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
    plan = resolve_scene_structure(scene_structure).scenes
    scene_count = len(plan)
    recipe = select_variation_recipe(
        product_key=prod_name,
        variation_index=variation_index,
        scene_count=scene_count,
        taxonomy_spec=tax_spec,
        preferred_goal=video_goal,
        preferred_format=ugc_format,
        buyer_segment=profile.buyer_segment,
        past_fingerprints=past_fingerprints,
        scene_plan=plan,
    )
    chosen_format: UGCFormat = ugc_format or recipe["ugc_format"]
    fmt_spec = FORMAT_CATALOG[chosen_format]

    # Build verified claims strictly from inputs (or honest packshot label facts for default demo serum)
    is_default_serum = "lumiglass" in prod_name.lower()
    if raw_specs_text.strip():
        clean_raw = re.sub(r"^(?:KEY FEATURES TO BREAK DOWN|FITUR UTAMA WAJIB DIBEDAH)[^:]*:\s*", "", raw_specs_text.strip(), flags=re.IGNORECASE)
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

    # Distinct per-element script angles rotated by variation step so VO overlap across runs stays low
    short_prod = " ".join(prod_name.split()[:3])
    spec_first = spec_lines[0].lower().rstrip(".")
    spec_last = spec_lines[-1].lower().rstrip(".")
    pain_l = pain_points[0].lower().rstrip(".")
    is_sensitive = tax_spec.is_sensitive
    variant_pool = [
        {
            "pain": (f"Masalahnya, {pain_l}. Rutinitas harian jadi ribet.", "Sering ngalamin ini?"),
            "detail": (f"Coba lihat dari dekat, {spec_first}.", "Detail aslinya begini"),
            "solusi": (f"Jadi {short_prod} bantu bikin rutinitas lebih praktis karena {spec_last}.", "Lebih praktis tiap hari"),
        },
        {
            "pain": (f"Aku juga sempat bingung karena {pain_l} waktu lagi buru-buru.", "Relate nggak?"),
            "detail": (f"Yang aku cek pertama: {spec_first}.", "Cek detail sebelum beli"),
            "solusi": (f"Di {short_prod}, {spec_last} sehingga pemakaian harian terasa ringkas.", "Ringkas buat harian"),
        },
        {
            "pain": (f"Yang bikin kesel, {pain_l} padahal waktunya mepet.", "Bikin ribet tiap hari"),
            "detail": (f"Detailnya jelas, {spec_first}, dan finishingnya rapi.", "Finishing rapi & jelas"),
            "solusi": (f"Sekarang cukup pakai {short_prod}, langkahnya simpel dan gampang diulang tiap hari.", "Langkahnya simpel"),
        },
    ]
    variant = variant_pool[recipe["variation_step"] % len(variant_pool)]
    if is_sensitive:
        ba_line = (f"Dulu rutinitasku banyak langkah, sekarang lebih ringkas dengan {short_prod}.", "Dulu ribet, sekarang ringkas")
    else:
        ba_line = (f"Dulu meja berantakan dan serba ribet, sekarang cukup {short_prod} jadi lebih rapi.", "Dulu ribet, sekarang rapi")

    element_lines: dict[str, tuple[str, str]] = {
        "hook": (primary_hook.verbal_hook_id, primary_hook.on_screen_text_id),
        "pain": variant["pain"],
        "detail": variant["detail"],
        "solusi": variant["solusi"],
        "before_after": ba_line,
        "cta": (cta_vo, "Cek detail di keranjang"),
    }

    structure = resolve_scene_structure(scene_structure)
    element_shots = recipe["element_shots"]

    def _make_scene(idx: int, elems: tuple[str, ...]) -> FlowScene:
        sh = element_shots[elems[0]]
        dur = default_scene_duration(elems)
        vo_raw = " ".join(element_lines[e][0] for e in elems)
        # Keep whole sentences; the engine lengthens the scene (max 15 s) to fit the VO at 2.3 words/sec
        trimmed_vo = trim_vo_to_word_budget(vo_raw, max_words_for_duration(15))
        ost = element_lines[elems[0]][1]
        cam = sh["camera"][0].upper() + sh["camera"][1:]
        return FlowScene(
            scene_number=idx,
            role=scene_role_label(elems, is_sensitive),
            elements=list(elems),
            flow_action="New Scene",
            shot_id=sh["id"],
            action_risk_level=sh.get("risk_level", "low"),
            duration_sec=dur,
            continuity_note="Generate terpisah dengan ingredient yang sama, lalu susun berurutan di CapCut.",
            keyframe_image_prompt_en=f"Photorealistic 9:16 keyframe. {subject_clause}, {setting_desc}. {POSITIVE_CLEAN_FRAME_SUFFIX}",
            flow_prompt_en=f"{cam}. {subject_clause}, {setting_desc}. {POSITIVE_CLEAN_FRAME_SUFFIX}",
            vo_script_id=trimmed_vo,
            on_screen_text_id=" ".join(ost.split()[:6]),
        )

    scenes = [_make_scene(i, elems) for i, elems in enumerate(structure.scenes, start=1)]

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
            f"Strategi Suara: {audio_strategy.value}\n"
            f"Lokasi: {recipe['setting_id_label']} · Outfit: {recipe['outfit_id']}"
        ),
        video_goal=video_goal,
        ugc_format=chosen_format,
        scene_structure=resolve_scene_structure(scene_structure).key,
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
    """Return a distinct opening Hook scene (same elements & length) + 3 fresh HookVariants for Offline Demo Mode."""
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
    first = blueprint.scenes[0]
    target_dur = max(3, min(15, first.duration_sec))
    new_s1 = FlowScene(
        scene_number=1,
        role=first.role,
        elements=list(first.elements) or ["hook"],
        flow_action="New Scene",
        duration_sec=target_dur,
        continuity_note=chosen.visual_hook_0_1s,
        flow_prompt_en=(
            f"Slow lateral tracking shot on 9:16 vertical frame. Use @ProductAuthority in warm daylight. "
            f"{POSITIVE_CLEAN_FRAME_SUFFIX}"
        ),
        vo_script_id=trim_vo_to_word_budget(
            " ".join(
                [chosen.verbal_hook_id]
                # Blended opening scene (e.g. Hook + Pain Point): keep the non-hook sentences of the old scene
                + (re.split(r"(?<=[.!?])\s+", first.vo_script_id.strip())[1:] if len(first.elements) > 1 else [])
            ),
            max_words_for_duration(target_dur),
        ),
        on_screen_text_id=chosen.on_screen_text_id,
    )
    return RegeneratedHookPayload(
        hook_angle=f"{chosen.hook_type.value}: {chosen.on_screen_text_id}",
        hook_type=chosen.hook_type,
        hook_variants=hook_vars,
        scene_1=new_s1,
        scene_2_continuity_note="Generate terpisah dengan ingredient yang sama, lalu susun berurutan di CapCut.",
    )
