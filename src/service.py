"""High-level orchestration service: 2-Stage Analysis + Creative, Claim Ledger, Variation Guard, & QC Gate."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
from typing import Any

from src.blueprint_engine import apply_regenerated_hook, enforce_commercial_mechanisms
from src.compliance import ComplianceReport, audit_blueprint, sanitize_blueprint
from src.config import estimate_flow_credits, get_flow_model_spec, get_gemini_model_override
from src.exporter import save_blueprint_artifacts
from src.history_store import (
    append_product_fingerprint,
    append_product_hook,
    load_product_fingerprints,
    load_product_hooks_by_identity,
)
from src.image_prep import (
    prepare_clean_product_ingredient,
    save_product_reference_images,
)
from src.knowledge_enricher import (
    KnowledgeContext,
    gather_product_knowledge_context,
    reconcile_blueprint_claim_ledger,
)
from src.llm_client import (
    GeminiClient,
    HybridLLMRouter,
    OpenRouterClient,
    assess_model_quality_tier,
    image_bytes_to_data_url,
)
from src.performance_store import recommend_winning_format_exploit_explore
from src.prompts import (
    build_blueprint_messages,
    build_offline_demo_blueprint,
    build_offline_demo_regenerated_hook,
    build_regenerate_hook_messages,
    build_stage1_analysis_messages,
)
from src.qc_engine import evaluate_qc_scorecard
from src.schemas import (
    AudioStrategy,
    BlueprintResponse,
    FlowModelProfile,
    PlatformMode,
    PromoData,
    RegeneratedHookPayload,
    SavedBlueprintRecord,
    Stage1AnalysisPayload,
    TalentSavedProfile,
    UGCFormat,
    VideoGoal,
    WorkflowMode,
)
from src.taxonomy_and_formats import (
    classify_product_taxonomy,
    compute_fingerprint_similarity,
    compute_video_fingerprint,
    select_variation_recipe,
)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")
    return slug[:36] or "produk_affiliate"


def create_project_dir(cfg: dict[str, Any], product_name: str) -> Path:
    base = Path(cfg.get("paths", {}).get("projects_dir", "projects"))
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    proj = base / f"{slugify(product_name)}_{ts}"
    proj.mkdir(parents=True, exist_ok=True)
    return proj


def _resolve_scene_count(duration_preset: str, ugc_format: UGCFormat | None = None) -> int:
    low = (duration_preset or "").lower()
    if "7 scene" in low or "7-beat" in low or "40-45" in low:
        return 7
    if "5 scene" in low or "5-beat" in low or "24" in low or "30" in low:
        return 5
    if ugc_format == UGCFormat.BEDAH_DETAIL and "15" not in low:
        return 7
    if ugc_format == UGCFormat.REASON_TO_BELIEVE and "15" not in low:
        return 5
    return 3


def _auto_sanitize_blocked_blueprint(
    bp: BlueprintResponse,
    profile: TalentSavedProfile,
    platform_mode: PlatformMode,
    promo_data: PromoData | None = None,
    has_avatar_photo: bool = False,
) -> tuple[BlueprintResponse, ComplianceReport, list[str]]:
    """Automatically neutralize rewritable BLOCKED text/visual claims while preserving hard identity gates."""
    report = audit_blueprint(
        bp,
        promo_data=promo_data,
        profile=profile,
        has_avatar_photo=has_avatar_photo,
    )
    if report.status != "BLOCKED":
        return bp, report, []

    blocked_phrases = list(
        dict.fromkeys(
            iss.matched_phrase
            for iss in report.issues
            if iss.severity == "BLOCKED" and iss.category != "avatar_consent_missing"
        )
    )
    sanitized_bp = sanitize_blueprint(bp, promo_data=promo_data)
    rebuilt_bp = enforce_commercial_mechanisms(
        sanitized_bp,
        is_faceless=profile.is_faceless,
        platform_mode=platform_mode,
        profile=profile,
        flow_model=bp.flow_model,
        audio_strategy=bp.audio_strategy,
        video_goal=bp.video_goal,
        ugc_format=bp.ugc_format,
        promo_data=promo_data,
    )
    new_report = audit_blueprint(
        rebuilt_bp,
        promo_data=promo_data,
        profile=profile,
        has_avatar_photo=has_avatar_photo,
    )
    notes: list[str] = []
    if blocked_phrases:
        notes.append(
            "Kepatuhan otomatis: pola berisiko ("
            + ", ".join(f"`{p}`" for p in blocked_phrases[:4])
            + ") telah diubah ke bahasa aman kebijakan Shopee/TikTok."
        )
    return rebuilt_bp, new_report, notes


def _call_structured_llm(
    messages: list[dict[str, Any]],
    pydantic_cls: type,
    engine_mode: str,
    cfg: dict[str, Any],
    gemini_key: str,
    openrouter_key: str,
    use_vision: bool = True,
    temperature: float = 0.3,
    require_high_quality: bool = False,
) -> tuple[Any, str, str]:
    """Return `(validated_obj, used_model_label, fallback_reason)`."""
    gem_cfg = cfg.get("gemini", {})
    or_cfg = cfg.get("openrouter", {})
    presets = or_cfg.get("presets", {})
    free_cfg = presets.get("free_router", {})
    pro_cfg = presets.get("budget_pro", {})

    if engine_mode == "gemini_then_openrouter":
        gem_client = (
            GeminiClient(
                api_key=gemini_key,
                base_url=gem_cfg.get("base_url", "https://generativelanguage.googleapis.com/v1beta/openai/"),
                timeout_sec=float(gem_cfg.get("timeout_sec", 60)),
                max_retries=int(gem_cfg.get("max_retries", 1)),
            )
            if gemini_key
            else None
        )
        or_client = (
            OpenRouterClient(
                api_key=openrouter_key,
                base_url=or_cfg.get("base_url", "https://openrouter.ai/api/v1"),
                timeout_sec=float(or_cfg.get("timeout_sec", 90)),
                max_retries=int(or_cfg.get("max_retries", 2)),
            )
            if openrouter_key
            else None
        )
        router = HybridLLMRouter(gemini_client=gem_client, openrouter_client=or_client)
        model_key = "vision_model" if use_vision else "text_model"
        fb_key = "vision_fallbacks" if use_vision else "text_fallbacks"
        gem_primary = get_gemini_model_override() or gem_cfg.get(
            model_key, "gemini-3.8-flash"
        )
        res, used_m = router.chat_json(
            messages=messages,
            pydantic_model=pydantic_cls,
            gemini_primary=gem_primary,
            gemini_fallbacks=gem_cfg.get("fallback_models", []),
            openrouter_primary=free_cfg.get(model_key, "google/gemma-3-27b-it:free"),
            openrouter_fallbacks=free_cfg.get(fb_key, []),
            temperature=temperature,
            require_high_quality=require_high_quality,
        )
        return res, used_m, router.last_fallback_reason

    if not openrouter_key:
        raise ValueError("OPENROUTER_API_KEY belum diisi (atau pilih Mode demo offline di sidebar).")

    if require_high_quality and engine_mode == "free_router":
        raise ValueError(
            "Mode Kualitas Tinggi aktif: pilih Gemini 3.8 Flash atau OpenRouter Pro (bukan preset Free)."
        )

    chosen_cfg = pro_cfg if engine_mode == "budget_pro" else free_cfg
    model_key = "vision_model" if use_vision else "text_model"
    fb_key = "vision_fallbacks" if use_vision else "text_fallbacks"
    client = OpenRouterClient(
        api_key=openrouter_key,
        base_url=or_cfg.get("base_url", "https://openrouter.ai/api/v1"),
        timeout_sec=float(or_cfg.get("timeout_sec", 90)),
        max_retries=int(or_cfg.get("max_retries", 2)),
    )
    res, used_m = client.chat_json(
        messages=messages,
        primary_model=chosen_cfg.get(model_key, "google/gemma-3-27b-it:free"),
        fallback_models=chosen_cfg.get(fb_key, []),
        pydantic_model=pydantic_cls,
        temperature=temperature,
    )
    return res, f"openrouter:{used_m}", ""


def _build_blueprint_fingerprint(bp: BlueprintResponse) -> dict[str, Any]:
    return compute_video_fingerprint(
        ugc_format=bp.ugc_format.value,
        hook_type=bp.hook_variants[0].hook_type.value if bp.hook_variants else "criteria_warning",
        durations=[s.duration_sec for s in bp.scenes],
        setting_en=bp.flow_setup.locked_visual_bible_en,
        camera_list=[s.flow_prompt_en[:45] for s in bp.scenes],
        outfit=bp.strategy_summary_id.split("Outfit:")[-1].strip() if "Outfit:" in bp.strategy_summary_id else "",
        ending_shot_id=bp.scenes[-1].shot_id if bp.scenes else "",
        vo_text=bp.capcut_finishing.full_vo_script_id,
        shot_ids=[s.shot_id for s in bp.scenes if s.shot_id],
    )


def generate_blueprint_service(
    product_images_bytes: list[bytes],
    profile: TalentSavedProfile,
    duration_preset: str,
    extra_note: str,
    engine_mode: str,
    cfg: dict[str, Any],
    gemini_key: str,
    openrouter_key: str,
    previous_hooks: list[str],
    platform_mode: PlatformMode = PlatformMode.SHOPEE,
    product_url: str = "",
    raw_specs_text: str = "",
    auto_web_enrich: bool = True,
    variation_index: int = 0,
    existing_project_dir: Path | None = None,
    workflow_mode: WorkflowMode = WorkflowMode.STORYBOARD_FIRST,
    flow_model: FlowModelProfile = FlowModelProfile.OMNI_1_2,
    audio_strategy: AudioStrategy = AudioStrategy.VEO_LIPSYNC,
    video_goal: VideoGoal = VideoGoal.FAST_SALES,
    ugc_format: UGCFormat | None = None,
    promo_data: PromoData | None = None,
    product_name_hint: str = "",
    require_high_quality: bool = False,
    use_two_stage_llm: bool = True,
    has_avatar_photo: bool = False,
) -> tuple[SavedBlueprintRecord, ComplianceReport, Path, dict[str, Path], list[str]]:
    """Run 2-stage product analysis + creative blueprint generation with QC gate & uniqueness guard."""
    projects_base = Path(cfg.get("paths", {}).get("projects_dir", "projects"))
    effective_promo = promo_data or PromoData()

    # T05: Load cross-session hook history & video fingerprints using image hash + URL + product name hint
    identity_name_seed = product_name_hint.strip() or extra_note.strip()
    historical_hooks = load_product_hooks_by_identity(
        product_name=identity_name_seed,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
        projects_dir=projects_base,
    )
    combined_hooks = list(dict.fromkeys([*historical_hooks, *previous_hooks]))

    past_fps = load_product_fingerprints(
        product_name=identity_name_seed,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
        projects_dir=projects_base,
    )

    # T20: If user didn't force a format, check performance scoreboard (70% exploit / 30% explore)
    tax_guess = classify_product_taxonomy(identity_name_seed, "", raw_specs_text)
    effective_format = ugc_format or recommend_winning_format_exploit_explore(
        category=tax_guess.taxonomy_id,
        video_goal=video_goal,
        seed_key=f"{identity_name_seed}:{variation_index}",
        projects_dir=projects_base,
    )
    scene_count = _resolve_scene_count(duration_preset, effective_format)

    k_ctx = KnowledgeContext()
    fallback_reason = ""
    stage1_res: Stage1AnalysisPayload | None = None

    if engine_mode == "offline_demo":
        k_ctx = gather_product_knowledge_context(
            product_url="",
            raw_specs_text=raw_specs_text,
            auto_web_search=False,
            search_hint=extra_note,
            product_name_query=product_name_hint,
        )
        if product_url.strip():
            k_ctx.sources_used.append("URL Produk (Demo)")
        if product_images_bytes:
            k_ctx.sources_used.insert(0, "Analisis Gambar Produk")

        raw_bp = build_offline_demo_blueprint(
            profile=profile,
            scene_count=scene_count,
            extra_note=product_name_hint or extra_note,
            variation_index=variation_index,
            platform_mode=platform_mode,
            flow_model=flow_model,
            audio_strategy=audio_strategy,
            video_goal=video_goal,
            ugc_format=effective_format,
            promo_data=effective_promo,
            raw_specs_text=raw_specs_text,
            past_fingerprints=past_fps,
        )
        used_model = "offline-demo"
    else:
        k_ctx = gather_product_knowledge_context(
            product_url=product_url,
            raw_specs_text=raw_specs_text,
            auto_web_search=auto_web_enrich,
            search_hint=extra_note,
            product_name_query=product_name_hint,
        )
        if product_images_bytes:
            k_ctx.sources_used.insert(0, "Vision Gambar Produk")

        prod_urls = [
            image_bytes_to_data_url(prepare_clean_product_ingredient(b)[0], max_dim=896)
            for b in product_images_bytes
        ]

        # T10 Stage A: Low-temperature factual analysis + Claim Ledger
        if use_two_stage_llm:
            try:
                s1_msgs = build_stage1_analysis_messages(
                    product_image_urls=prod_urls,
                    extra_note=extra_note,
                    verified_context_text=k_ctx.verified_text,
                    quarantined_web_text=k_ctx.quarantined_web_text,
                )
                stage1_res, _, _ = _call_structured_llm(
                    messages=s1_msgs,
                    pydantic_cls=Stage1AnalysisPayload,
                    engine_mode=engine_mode,
                    cfg=cfg,
                    gemini_key=gemini_key,
                    openrouter_key=openrouter_key,
                    use_vision=True,
                    temperature=0.2,
                    require_high_quality=require_high_quality,
                )
                # Load any additional hooks/fingerprints matched by the newly analyzed product_name!
                extra_name_hooks = load_product_hooks_by_identity(
                    product_name=stage1_res.product_analysis.product_name,
                    projects_dir=projects_base,
                )
                for h in extra_name_hooks:
                    if h not in combined_hooks:
                        combined_hooks.append(h)
            except Exception:
                stage1_res = None

        analyzed_name = (
            stage1_res.product_analysis.product_name
            if stage1_res is not None
            else (product_name_hint or extra_note or "produk_affiliate")
        )
        recipe = select_variation_recipe(
            product_key=analyzed_name,
            variation_index=variation_index,
            scene_count=scene_count,
            taxonomy_spec=classify_product_taxonomy(analyzed_name, "", raw_specs_text),
            preferred_goal=video_goal,
            preferred_format=effective_format,
            buyer_segment=profile.buyer_segment,
            past_fingerprints=past_fps,
        )
        chosen_fmt: UGCFormat = effective_format or recipe["ugc_format"]

        # T10 Stage B: Higher-temperature creative concept generation
        messages = build_blueprint_messages(
            product_image_urls=prod_urls,
            profile=profile,
            scene_count=scene_count,
            extra_note=extra_note,
            previous_hooks=combined_hooks,
            platform_mode=platform_mode,
            knowledge_context_text=k_ctx.combined_text,
            workflow_mode=workflow_mode,
            flow_model=flow_model,
            audio_strategy=audio_strategy,
            video_goal=video_goal,
            ugc_format=chosen_fmt,
            promo_data=effective_promo,
            stage1_analysis=stage1_res,
            variation_recipe=recipe,
        )
        raw_bp, used_model, fallback_reason = _call_structured_llm(
            messages=messages,
            pydantic_cls=BlueprintResponse,
            engine_mode=engine_mode,
            cfg=cfg,
            gemini_key=gemini_key,
            openrouter_key=openrouter_key,
            use_vision=True,
            temperature=0.72,
            require_high_quality=require_high_quality,
        )

    # Merge external Claim Ledger + enforce Flow model, taxonomy, & variation rules
    merged_external_ledger = [
        *k_ctx.claim_ledger,
        *(stage1_res.claim_ledger if stage1_res is not None else []),
    ]
    raw_bp = reconcile_blueprint_claim_ledger(raw_bp, external_ledger=merged_external_ledger)

    # Also check historical fingerprints under the final resolved product_name
    prod_name = raw_bp.product_analysis.product_name
    all_past_fps = load_product_fingerprints(
        product_name=prod_name,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
        projects_dir=projects_base,
    )

    # T06 Uniqueness Guard: if similarity > 0.70 against recent 20 videos, rotate variation offset
    final_bp = raw_bp
    max_sim = 0.0
    for bump in range(6):
        candidate_bp = (
            build_offline_demo_blueprint(
                profile=profile,
                scene_count=scene_count,
                extra_note=product_name_hint or extra_note,
                variation_index=variation_index + bump,
                platform_mode=platform_mode,
                flow_model=flow_model,
                audio_strategy=audio_strategy,
                video_goal=video_goal,
                ugc_format=effective_format if bump == 0 else None,
                promo_data=effective_promo,
                raw_specs_text=raw_specs_text,
                past_fingerprints=all_past_fps,
            )
            if (engine_mode == "offline_demo" and bump > 0)
            else raw_bp
        )
        candidate_bp = reconcile_blueprint_claim_ledger(candidate_bp, external_ledger=merged_external_ledger)
        enforced_bp = enforce_commercial_mechanisms(
            candidate_bp,
            is_faceless=profile.is_faceless,
            platform_mode=platform_mode,
            profile=profile,
            flow_model=flow_model,
            audio_strategy=audio_strategy,
            video_goal=video_goal,
            ugc_format=effective_format if bump == 0 else None,
            promo_data=effective_promo,
            variation_index=variation_index + bump,
            past_fingerprints=all_past_fps,
        )
        cand_fp = _build_blueprint_fingerprint(enforced_bp)
        max_sim = max(
            (compute_fingerprint_similarity(cand_fp, old_fp) for old_fp in all_past_fps[-20:]),
            default=0.0,
        )
        hook_collision = enforced_bp.scenes[0].vo_script_id.strip() in combined_hooks
        final_bp = enforced_bp
        if max_sim <= 0.70 and not hook_collision:
            break

    final_bp, comp_report, sanitize_notes = _auto_sanitize_blocked_blueprint(
        final_bp,
        profile=profile,
        platform_mode=platform_mode,
        promo_data=effective_promo,
        has_avatar_photo=has_avatar_photo,
    )
    if sanitize_notes:
        k_ctx.warnings.extend(sanitize_notes)

    # T10 Stage C: Automated QC Scorecard (0-100)
    qc_card = evaluate_qc_scorecard(
        bp=final_bp,
        compliance_report=comp_report,
        promo_data=effective_promo,
        similarity_score=max_sim,
    )
    final_bp = final_bp.model_copy(update={"qc_scorecard": qc_card})

    # T05 & T06: Persist hook & video fingerprint under ALL identity keys (name + image hash + URL)
    persisted_hooks = append_product_hook(
        product_name=prod_name,
        hook_text=final_bp.scenes[0].vo_script_id,
        projects_dir=projects_base,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
    )
    for h in combined_hooks:
        if h not in persisted_hooks:
            persisted_hooks.insert(0, h)

    append_product_fingerprint(
        fingerprint=_build_blueprint_fingerprint(final_bp),
        product_name=prod_name,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
        projects_dir=projects_base,
    )

    proj_dir = existing_project_dir or create_project_dir(cfg, prod_name)

    # T08: Export clean individual reference images (do not merge into 1 turnaround sheet!)
    cropped_path_str = ""
    ref_paths_str: list[str] = []
    ing_warnings: list[str] = []
    if product_images_bytes:
        model_spec = get_flow_model_spec(flow_model.value, cfg)
        max_ing = max(1, int(model_spec.get("max_ingredients", 3) or 3))
        saved_refs, _, ing_warnings = save_product_reference_images(
            product_images_bytes[:max_ing],
            output_dir=proj_dir / "input",
            max_refs=max_ing,
        )
        cropped_path_str = str(saved_refs[0])
        ref_paths_str = [str(p) for p in saved_refs]
        k_ctx.warnings.extend(ing_warnings)

    quality_tier, _ = assess_model_quality_tier(used_model)
    credit_est = estimate_flow_credits(
        flow_model=flow_model.value,
        durations_sec=[s.duration_sec for s in final_bp.scenes],
        cfg=cfg,
    )

    record = SavedBlueprintRecord(
        project_id=proj_dir.name,
        created_at=datetime.now().isoformat(timespec="seconds"),
        platform_mode=platform_mode,
        workflow_mode=workflow_mode,
        flow_model=flow_model,
        audio_strategy=audio_strategy,
        video_goal=video_goal,
        ugc_format=final_bp.ugc_format,
        duration_preset=duration_preset,
        persona=profile.persona.value,
        talent_preset_name=profile.talent_name,
        model_used=used_model,
        quality_tier=quality_tier,
        fallback_reason=fallback_reason,
        knowledge_sources=k_ctx.sources_used,
        cropped_ingredient_path=cropped_path_str,
        reference_image_paths=ref_paths_str,
        ingredient_warnings=ing_warnings,
        promo_data=effective_promo,
        similarity_score=max_sim,
        estimated_credits_720p=credit_est["credits_720p"],
        estimated_credits_360p=credit_est["credits_360p_draft"],
        previous_hooks=persisted_hooks,
        blueprint=final_bp,
    )
    artifacts = save_blueprint_artifacts(record, comp_report, proj_dir)
    return record, comp_report, proj_dir, artifacts, k_ctx.warnings


def regenerate_hook_service(
    record: SavedBlueprintRecord,
    profile: TalentSavedProfile,
    engine_mode: str,
    cfg: dict[str, Any],
    gemini_key: str,
    openrouter_key: str,
    variation_index: int,
    project_dir: Path,
    product_images_bytes: list[bytes] | None = None,
    has_avatar_photo: bool = False,
) -> tuple[SavedBlueprintRecord, ComplianceReport, dict[str, Path]]:
    """Regenerate Scene 1 Hook + 3 HookVariants while updating QC Scorecard & cross-session history."""
    projects_base = Path(cfg.get("paths", {}).get("projects_dir", "projects"))
    prod_name = record.blueprint.product_analysis.product_name

    historical_hooks = load_product_hooks_by_identity(
        product_name=prod_name,
        product_images_bytes=product_images_bytes,
        projects_dir=projects_base,
    )
    all_prev_hooks = list(dict.fromkeys([*historical_hooks, *record.previous_hooks]))

    fallback_reason = ""
    if engine_mode == "offline_demo":
        payload = build_offline_demo_regenerated_hook(
            blueprint=record.blueprint,
            variation_index=variation_index,
        )
        used_model = "offline-demo"
    else:
        messages = build_regenerate_hook_messages(
            blueprint=record.blueprint,
            profile=profile,
            previous_hooks=all_prev_hooks,
            platform_mode=record.platform_mode,
        )
        payload, used_model, fallback_reason = _call_structured_llm(
            messages=messages,
            pydantic_cls=RegeneratedHookPayload,
            engine_mode=engine_mode,
            cfg=cfg,
            gemini_key=gemini_key,
            openrouter_key=openrouter_key,
            use_vision=False,
            temperature=0.75,
        )

    merged_bp = apply_regenerated_hook(
        bp=record.blueprint,
        payload=payload,
        is_faceless=profile.is_faceless,
        platform_mode=record.platform_mode,
        profile=profile,
        promo_data=record.promo_data,
    )
    merged_bp, comp_report, _ = _auto_sanitize_blocked_blueprint(
        merged_bp,
        profile=profile,
        platform_mode=record.platform_mode,
        promo_data=record.promo_data,
        has_avatar_photo=has_avatar_photo,
    )
    qc_card = evaluate_qc_scorecard(
        bp=merged_bp,
        compliance_report=comp_report,
        promo_data=record.promo_data,
        similarity_score=record.similarity_score,
    )
    merged_bp = merged_bp.model_copy(update={"qc_scorecard": qc_card})

    persisted_hooks = append_product_hook(
        product_name=prod_name,
        hook_text=merged_bp.scenes[0].vo_script_id,
        projects_dir=projects_base,
        product_images_bytes=product_images_bytes,
    )
    quality_tier, _ = assess_model_quality_tier(used_model)

    updated_record = record.model_copy(
        update={
            "model_used": used_model,
            "quality_tier": quality_tier,
            "fallback_reason": fallback_reason,
            "previous_hooks": persisted_hooks,
            "blueprint": merged_bp,
        }
    )
    artifacts = save_blueprint_artifacts(updated_record, comp_report, project_dir)
    return updated_record, comp_report, artifacts
