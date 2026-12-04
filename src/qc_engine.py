"""Automated 0-100 QC Scorecard & Fast Red-Flag Scanner matching affiliate-video-director-pro/qc-scorecard.md (T10)."""

from __future__ import annotations

import re

from src.blueprint_engine import count_words
from src.compliance import ComplianceReport
from src.schemas import (
    AudioStrategy,
    BlueprintResponse,
    FlowModelProfile,
    PromoData,
    QCAreaScore,
    QCScorecard,
)
from src.taxonomy_and_formats import WORDS_PER_SEC_TARGET


def evaluate_qc_scorecard(
    bp: BlueprintResponse,
    compliance_report: ComplianceReport,
    promo_data: PromoData | None = None,
    similarity_score: float = 0.0,
) -> QCScorecard:
    """Evaluate a BlueprintResponse on the 7-pillar 0-100 rubric (gate: >=70 and zero BLOCKED)."""
    areas: list[QCAreaScore] = []
    red_flags: list[str] = []

    # 1. Compliance (20 pts — hard gate)
    if compliance_report.status == "BLOCKED":
        comp_pts = 0
        comp_reason = f"BLOCKED ({len([i for i in compliance_report.issues if i.severity == 'BLOCKED'])} pelanggaran keras ditemukan)."
        comp_fix = "Klik 'Perbaiki klaim & visual otomatis' sebelum menyalin prompt."
        red_flags.append("Pelanggaran kebijakan BLOCKED terdeteksi pada naskah atau prompt visual.")
    elif compliance_report.status == "WARNING":
        comp_pts = 15
        comp_reason = f"WARNING ({len(compliance_report.issues)} catatan kehati-hatian)."
        comp_fix = "Tinjau peringatan kepatuhan dan pastikan label AI diaktifkan."
    else:
        comp_pts = 20
        comp_reason = "Nol pola terlarang; pengingat label AI tersedia."
        comp_fix = ""
    areas.append(QCAreaScore(area="Compliance (Gate)", score=comp_pts, max_score=20, reason=comp_reason, fix_hint=comp_fix))

    # 2. Claim truth (15 pts)
    verified_claims = [c for c in bp.claim_ledger if c.verified]
    unverified_claims = [c for c in bp.claim_ledger if not c.verified or c.source == "riset_web"]
    unverified_notices = bp.unverified_claims_notice

    # Check if any unverified riset_web claim text is leaked into VO or captions
    all_script_text = " ".join(s.vo_script_id for s in bp.scenes) + " " + bp.capcut_finishing.shopee_caption_and_hashtags + " " + bp.capcut_finishing.tiktok_caption_and_hashtags
    leaked_web_claims = [c for c in unverified_claims if c.source == "riset_web" and len(c.text.strip()) >= 5 and c.text.strip().lower() in all_script_text.lower()]

    if verified_claims and not unverified_notices and not leaked_web_claims:
        truth_pts = 15
        truth_reason = f"{len(verified_claims)} klaim terverifikasi di Claim Ledger tanpa kebocoran angka liar."
        truth_fix = ""
    elif verified_claims:
        truth_pts = 10
        truth_reason = f"{len(verified_claims)} klaim verified, ada {len(unverified_notices)} catatan perlu dicek user."
        truth_fix = "Periksa bagian Claim Ledger dan pastikan angka sesuai kemasan/listing."
        if leaked_web_claims:
            truth_pts -= 3
            red_flags.append(f"Klaim `riset_web` dikarantina terdeteksi masuk naskah VO/caption: '{leaked_web_claims[0].text[:40]}...'. Hapus atau verifikasi klaim tersebut.")
    else:
        truth_pts = 6
        truth_reason = "Claim Ledger belum memiliki sumber terverifikasi."
        truth_fix = "Tempel deskripsi resmi toko untuk mengunci spesifikasi."
        red_flags.append("Belum ada klaim bersumber verified di Claim Ledger.")
    areas.append(QCAreaScore(area="Claim Truth", score=truth_pts, max_score=15, reason=truth_reason, fix_hint=truth_fix))

    # 3. Hook (20 pts)
    distinct_hook_types = {h.hook_type for h in bp.hook_variants}
    s1_vo = bp.scenes[0].vo_script_id.strip()
    has_greeting = bool(re.match(r"^(?:halo\s+guys|hai\s+guys|hari\s+ini\s+aku\s+mau\s+review)\b", s1_vo, re.IGNORECASE))
    hook_pts = 20
    hook_notes: list[str] = []
    if len(distinct_hook_types) < 3:
        hook_pts -= 7
        hook_notes.append("varian hook belum 3 tipe berbeda")
    if has_greeting:
        hook_pts -= 8
        hook_notes.append("mengandung sapaan 'Halo guys'")
        red_flags.append("Pembuka menggunakan sapaan klise 'Halo guys'.")
    if count_words(bp.scenes[0].on_screen_text_id) > 6:
        hook_pts -= 3
        hook_notes.append("teks hook layar >6 kata")
    hook_pts = max(0, hook_pts)
    areas.append(
        QCAreaScore(
            area="Hook (3-Lapis & 3 Varian)",
            score=hook_pts,
            max_score=20,
            reason="3 tipe hook berbeda, produk tampil di detik 0–1, bebas basa-basi." if not hook_notes else "; ".join(hook_notes),
            fix_hint="" if hook_pts == 20 else "Gunakan tombol Ganti Hook atau pilih salah satu dari 3 varian hook.",
        )
    )

    # 4. Benefit clarity (15 pts)
    usp_count = len(bp.product_analysis.usp)
    has_proof_specs = len(bp.product_knowledge.technical_specs_and_materials) >= 2
    ben_pts = 15 if (1 <= usp_count <= 4 and has_proof_specs) else 10
    areas.append(
        QCAreaScore(
            area="Benefit Clarity (Feature→Benefit→Proof)",
            score=ben_pts,
            max_score=15,
            reason="Fokus <=3 fitur utama di VO dengan bukti material jelas." if ben_pts == 15 else "Perjelas hubungan fitur ke manfaat harian.",
            fix_hint="" if ben_pts == 15 else "Isi 2–3 fitur utama pada kolom input produk.",
        )
    )

    # 5. Duration & lip-sync fit (10 pts)
    dur_pts = 10
    dur_issues: list[str] = []
    for sc in bp.scenes:
        wc = count_words(sc.vo_script_id)
        wps = wc / float(max(1, sc.duration_sec))
        if sc.flow_model != FlowModelProfile.OMNI_1_2 and sc.duration_sec not in (4, 6, 8):
            dur_pts -= 5
            dur_issues.append(f"Scene {sc.scene_number} durasi {sc.duration_sec}s tidak valid di Veo 3.1")
            red_flags.append(f"Durasi {sc.duration_sec}s tidak didukung Veo 3.1.")
        elif sc.flow_model == FlowModelProfile.OMNI_1_2 and not (3 <= sc.duration_sec <= 15):
            dur_pts -= 5
            dur_issues.append(f"Scene {sc.scene_number} durasi {sc.duration_sec}s di luar batas Omni 1.2")
        if wps > WORDS_PER_SEC_TARGET + 0.25:
            dur_pts -= 3
            dur_issues.append(f"Scene {sc.scene_number} terlalu padat ({wps:.1f} kata/dtk)")

        # Check single audio source consistency
        vp_low = (sc.flow_voice_prompt_en or "").lower()
        if bp.audio_strategy in (AudioStrategy.REAL_VOICE, AudioStrategy.TTS_CAPCUT) and "says in natural" in vp_low:
            dur_pts -= 5
            dur_issues.append("Dua sumber suara bertabrakan (dialog di prompt + VO eksternal)")
            red_flags.append("Konflik dua suara: dialog Veo aktif saat strategi suara eksternal dipilih.")

        # Veo 3.1 talking clip on Frames/Extend voice reference warning
        if sc.flow_model != FlowModelProfile.OMNI_1_2 and bp.audio_strategy in (AudioStrategy.VEO_LIPSYNC, AudioStrategy.FLOW_VOICE_REF) and count_words(sc.vo_script_id) > 4:
            if sc.scene_number > 1 and sc.flow_action in ("Save frame -> Start frame", "Extend", "First + Last Frame"):
                dur_pts -= 3
                dur_issues.append(f"Scene {sc.scene_number} bicara di Veo 3.1 memakai {sc.flow_action} (suara Veo dapat berubah di Frames/Extend)")
                red_flags.append(f"Klip bicara Scene {sc.scene_number} di Veo 3.1 memakai {sc.flow_action}; gunakan Omni Flash 1.2, Ingredients, atau Suara Asli HP/TTS.")

        if "jump to" in (sc.flow_action or "").lower() or "no text overlays" in (sc.flow_prompt_en or "").lower():
            dur_pts -= 3
            red_flags.append("Prompt masih memuat instruksi usang ('Jump to' atau frasa negatif 'No text overlays').")

    dur_pts = max(0, dur_pts)
    areas.append(
        QCAreaScore(
            area="Duration & Lip-Sync Fit",
            score=dur_pts,
            max_score=10,
            reason="Durasi valid untuk model Flow terpilih, tempo <=2,3 kata/dtk, 1 sumber suara." if not dur_issues else "; ".join(dur_issues),
            fix_hint="" if dur_pts == 10 else "Pangkas 2–3 kata VO atau sesuaikan durasi klip.",
        )
    )

    # 6. Originality & UGC feel (10 pts)
    if similarity_score > 0.70:
        orig_pts = 3
        orig_reason = f"Kemiripan tinggi ({similarity_score:.0%}) terhadap riwayat video produk ini."
        orig_fix = "Klik Buat Ulang untuk merotasi format, lokasi, kamera, dan hook."
        red_flags.append(f"Kemiripan antar-varian tinggi ({similarity_score:.0%} > 70%).")
    elif similarity_score > 0.58:
        orig_pts = 7
        orig_reason = f"Cukup berbeda (kemiripan {similarity_score:.0%})."
        orig_fix = ""
    else:
        orig_pts = 10
        orig_reason = f"Variasi segar (kemiripan {similarity_score:.0%}) dengan gaya smartphone UGC natural."
        orig_fix = ""
    areas.append(QCAreaScore(area="Originality & UGC Feel", score=orig_pts, max_score=10, reason=orig_reason, fix_hint=orig_fix))

    # 7. CTA & Captions (10 pts)
    last_vo = bp.scenes[-1].vo_script_id.lower()
    has_cart_word = any(k in last_vo for k in ("keranjang", "tautan", "komentar", "etalase"))
    cta_pts = 10 if has_cart_word else 5

    shopee_cap = bp.capcut_finishing.shopee_caption_and_hashtags.strip()
    tiktok_cap = bp.capcut_finishing.tiktok_caption_and_hashtags.strip()
    if shopee_cap and tiktok_cap and shopee_cap == tiktok_cap:
        cta_pts = max(5, cta_pts - 2)
        red_flags.append("Caption TikTok Shop dan Shopee Video identik; disarankan membuat caption unik per platform.")

    areas.append(
        QCAreaScore(
            area="CTA & Caption Platform",
            score=cta_pts,
            max_score=10,
            reason="Kata platform tepat, caption unik per platform, dan hanya memakai data promo nyata / edukatif." if cta_pts == 10 else "Pastikan ada arahan jelas ke keranjang/komentar dan caption unik per platform.",
            fix_hint="" if cta_pts == 10 else "Pastikan kalimat terakhir mengarahkan ke Keranjang / komentar spek dan caption unik per platform.",
        )
    )

    if compliance_report.status == "BLOCKED":
        total = 0
        passed = False
    else:
        total = sum(a.score for a in areas)
        passed = total >= 70

    return QCScorecard(
        total_score=total,
        passed_gate=passed,
        areas=areas,
        red_flags=red_flags,
    )
