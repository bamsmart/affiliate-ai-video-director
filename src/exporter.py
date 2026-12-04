"""Blueprint artifact exporter matching the 8-part affiliate-video-director-pro deliverable."""

from __future__ import annotations

from pathlib import Path

from src.blueprint_engine import count_words
from src.compliance import ComplianceReport
from src.schemas import SavedBlueprintRecord
from src.srt_export import save_blueprint_srt


def render_blueprint_markdown(
    record: SavedBlueprintRecord,
    compliance_report: ComplianceReport,
) -> str:
    """Render SavedBlueprintRecord into the 8-part affiliate-video-director-pro Markdown guide."""
    bp = record.blueprint
    pa = bp.product_analysis
    pk = bp.product_knowledge
    fs = bp.flow_setup
    cf = bp.capcut_finishing

    lines: list[str] = [
        f"# Blueprint Video Affiliate — {pa.product_name}",
        "",
        "## 1. Ringkasan Strategi",
        f"- **Project ID:** `{record.project_id}`",
        f"- **Tujuan & Format UGC:** `{bp.video_goal.value}` · `{bp.ugc_format.value}`",
        f"- **Model Google Flow:** `{bp.flow_model.value}` | **Strategi Suara:** `{bp.audio_strategy.value}`",
        f"- **Estimasi Kredit Flow:** ~{record.estimated_credits_720p} kredit (720p) / ~{record.estimated_credits_360p} kredit (Draft 360p)",
        f"- **Kategori:** {pa.category} (`{pa.taxonomy_id}`) | **Lokasi:** {pa.recommended_setting_id}",
        f"- **Platform:** `{record.platform_mode.value}` | **Engine AI:** `{record.model_used}` (`{record.quality_tier}`)",
        f"- **Status Kepatuhan:** `{compliance_report.status}` | **Kemiripan Riwayat:** `{record.similarity_score:.0%}`",
    ]
    if bp.strategy_summary_id:
        lines.extend(["", bp.strategy_summary_id])
    if record.fallback_reason:
        lines.append(f"- **Catatan Fallback:** {record.fallback_reason}")

    # 2. Claim Ledger
    lines.extend(["", "---", "", "## 2. Claim Ledger (Sumber Kebenaran Klaim)"])
    if bp.claim_ledger:
        lines.extend(["| Klaim / Spesifikasi | Sumber | Bukti | Status |", "|---|---|---|---|"])
        for c in bp.claim_ledger:
            st_badge = "VERIFIED" if c.verified else "PERLU DICEK USER (Karantina)"
            lines.append(f"| {c.text} | `{c.source}` | {c.evidence} | **{st_badge}** |")
    for note in bp.unverified_claims_notice:
        lines.append(f"- ⚠️ {note}")

    # 3. 3 Hook Variants
    lines.extend(["", "---", "", "## 3. Tiga Varian Hook A/B/C (Tipe Berbeda)"])
    if bp.hook_variants:
        lines.extend(["| # | Tipe Hook | Visual 0–1 Detik | Teks Layar (<=6 Kata) | Verbal Hook |", "|---|---|---|---|---|"])
        for idx, hv in enumerate(bp.hook_variants, start=1):
            lines.append(
                f"| {idx} | `{hv.hook_type.value}` | {hv.visual_hook_0_1s} | `{hv.on_screen_text_id}` | {hv.verbal_hook_id} |"
            )

    # Optional Hybrid Real Phone Capture Plan
    if bp.hybrid_real_clips:
        lines.extend(["", "---", "", "## Panduan Rekam HP Hybrid Real (2–3 Klip Asli)"])
        for hc in bp.hybrid_real_clips:
            lines.append(
                f"- **Klip HP {hc.clip_number} ({hc.duration_sec}s):** {hc.shot_instruction_id} *(Tips: {hc.lighting_and_angle_tip_id})*"
            )

    # Setup Google Flow
    lines.extend(
        [
            "",
            "---",
            "",
            "## Step 1: Setup Google Flow (Ingredients)",
            f"- **Rasio Video:** `{fs.aspect_ratio}`",
            "- **Checklist Ingredients:**",
        ]
    )
    for item in fs.ingredients_checklist:
        lines.append(f"  - [ ] {item}")

    lines.extend(
        [
            "",
            f"**Storyboard Contact Sheet Grid Prompt ({fs.storyboard_grid_layout} — Nano Banana):**",
            "```text",
            fs.storyboard_grid_prompt_en,
            "```",
            "",
            "**Frames First + Last Prompt (Veo 3.1 State Change):**",
            "```text",
            fs.start_to_end_prompt_en,
            "```",
            "",
            "---",
            "",
            "## 4. Shot List & Prompt per Klip",
        ]
    )

    for s in bp.scenes:
        wc = count_words(s.vo_script_id)
        lines.extend(
            [
                "",
                f"### Klip {s.scene_number} ({s.role}) — {s.duration_sec}s · Model `{s.flow_model.value}`",
                f"- **Langkah Scenebuilder:** `{s.flow_action}` | **Shot ID:** `{s.shot_id}` (`risk={s.action_risk_level}`)",
                f"- **Continuity:** {s.continuity_note}",
                "",
                "**Keyframe Image Prompt (Nano Banana):**",
                "```text",
                s.keyframe_image_prompt_en,
                "```",
                "",
                *(
                    [
                        "**Prompt Lengkap Google Flow + Audio:**",
                        "```text",
                        s.flow_voice_prompt_en,
                        "```",
                        "",
                    ]
                    if s.flow_voice_prompt_en
                    else []
                ),
                "**Prompt Visual Ringkas (EN):**",
                "```text",
                s.flow_prompt_en,
                "```",
                f"**VO Bahasa Indonesia ({wc} kata):**",
                "```text",
                s.vo_script_id,
                "```",
                f"**Teks Layar Safe-Zone:** `{s.on_screen_text_id}`",
            ]
        )

    # 5 & 6. CapCut Finishing, Caption, Pinned Comment
    lines.extend(
        [
            "",
            "---",
            "",
            "## 5 & 6. CapCut Finishing, Caption & Pinned Comment",
            "",
            "**Full VO Script:**",
            "```text",
            cf.full_vo_script_id,
            "```",
            f"- **BGM:** {cf.bgm_vibe_suggestion}",
            f"- **Editing CapCut:** {cf.pacing_tips}",
            "",
            "**Pinned Comment (Spek Terverifikasi + FAQ):**",
            "```text",
            pk.pinned_comment_faq_id,
            "```",
            "",
            "**Caption & Hashtag Shopee Video:**",
            "```text",
            cf.shopee_caption_and_hashtags,
            "```",
        ]
    )
    if cf.tiktok_caption_and_hashtags.strip():
        lines.extend(
            [
                "",
                "**Caption & Hashtag TikTok Shop:**",
                "```text",
                cf.tiktok_caption_and_hashtags,
                "```",
            ]
        )

    # 7. Upload Checklist
    lines.extend(["", "---", "", "## 7. Checklist Upload & Anti-Ban"])
    for item in bp.upload_checklist_id:
        lines.append(f"- [ ] {item}")
    lines.append(f"\n> **Kepatuhan Wajib:** {cf.compliance_reminder}")

    # 8. QC Scorecard
    if bp.qc_scorecard is not None:
        qc = bp.qc_scorecard
        lines.extend(
            [
                "",
                "---",
                "",
                f"## 8. QC Scorecard — `{qc.total_score}/100` ({'LULUS' if qc.passed_gate else 'PERLU PERBAIKAN'})",
                "| Area | Skor | Alasan | Saran Perbaikan |",
                "|---|---|---|---|",
            ]
        )
        for a in qc.areas:
            lines.append(f"| {a.area} | `{a.score}/{a.max_score}` | {a.reason} | {a.fix_hint or '-'} |")

    lines.append("")
    return "\n".join(lines)


def save_blueprint_artifacts(
    record: SavedBlueprintRecord,
    compliance_report: ComplianceReport,
    project_dir: Path,
) -> dict[str, Path]:
    """Save blueprint.json, blueprint.md, and capcut_subtitles.srt inside project_dir."""
    project_dir.mkdir(parents=True, exist_ok=True)
    json_path = project_dir / "blueprint.json"
    md_path = project_dir / "blueprint.md"
    srt_path = project_dir / "capcut_subtitles.srt"

    json_path.write_text(record.model_dump_json(indent=2), encoding="utf-8")
    md_path.write_text(
        render_blueprint_markdown(record, compliance_report),
        encoding="utf-8",
    )
    save_blueprint_srt(record.blueprint, srt_path)
    return {
        "blueprint_json": json_path,
        "blueprint_md": md_path,
        "capcut_srt": srt_path,
    }
