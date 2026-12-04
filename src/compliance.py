"""Shopee Video ID, TikTok Shop by Tokopedia AIGC, & BPOM 18/2024 Compliance Gate (Script + Visual + Identity)."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field

from src.schemas import (
    BlueprintResponse,
    ClaimItem,
    PlatformMode,
    PromoData,
    TalentPresence,
    TalentSavedProfile,
)


class ComplianceIssue(BaseModel):
    category: str
    severity: Literal["WARNING", "BLOCKED"]
    matched_phrase: str
    field_name: str = "text"
    suggestion: str


class ComplianceReport(BaseModel):
    status: Literal["SAFE", "WARNING", "BLOCKED"]
    issues: list[ComplianceIssue] = Field(default_factory=list)
    rewritten_text: str = ""


# Core unconditional text & visual rules (Shopee ID, TikTok Shop ID 2026, BPOM Reg. 18/2024)
BANNED_RULES: list[tuple[str, Literal["WARNING", "BLOCKED"], str, str]] = [
    # 1. Medical / cure / disease claims
    (
        "medical_absolute",
        "BLOCKED",
        r"\bmenyembuhkan\b",
        "Ganti dengan klaim rutinitas seperti 'membantu merawat'.",
    ),
    (
        "medical_absolute",
        "BLOCKED",
        r"\bmengobati\b",
        "Ganti dengan 'membantu menjaga kondisi harian'.",
    ),
    (
        "medical_absolute",
        "BLOCKED",
        r"\bsembuh\s+total\b",
        "Hindari janji kesembuhan mutlak; gunakan 'terasa lebih nyaman'.",
    ),
    (
        "medical_absolute",
        "BLOCKED",
        r"\bmencegah\s+(?:penyakit|diabetes|kanker|stroke|infeksi|virus|jerawat|kebotakan|penuaan|keriput)\b",
        "Dilarang mengklaim pencegahan penyakit medis atau kondisi kulit.",
    ),
    (
        "medical_absolute",
        "BLOCKED",
        r"\b100%\s*ampuh\b",
        "Ganti dengan manfaat terukur dari spesifikasi resmi.",
    ),
    (
        "medical_absolute",
        "BLOCKED",
        r"\bhilang\s+permanen\b",
        "Ganti dengan 'tampak lebih terawat dengan pemakaian rutin'.",
    ),
    (
        "medical_absolute",
        "BLOCKED",
        r"\bbebas\s+jerawat\s+total\b",
        "Ganti dengan 'membantu merawat kulit berjerawat'.",
    ),
    # 2. Weight-loss & instant body/skin transformation promises
    (
        "weight_body_promise",
        "BLOCKED",
        r"\bturun(?:kan)?\s+(?:berat\s+badan|\d+\s*kg)\s+(?:dalam\s+)?\d+\s*(?:hari|minggu)\b",
        "Dilarang menjanjikan penurunan berat badan dalam durasi tertentu.",
    ),
    (
        "weight_body_promise",
        "BLOCKED",
        r"\b(?:auto\s+kurus|pelangsing\s+instan|bakar\s+lemak\s+instan)\b",
        "Hapus klaim pelangsing instan; bahas rasa, kepraktisan, atau komposisi nyata.",
    ),
    (
        "beauty_instant_effect",
        "BLOCKED",
        r"\b(?:putih|cerah|glowing|mulus)\s+(?:instan\s+)?dalam\s+\d+\s*(?:hari|menit|detik|jam)\b",
        "Dilarang menyiratkan hasil perubahan kulit instan.",
    ),
    (
        "beauty_instant_effect",
        "BLOCKED",
        r"\b(?:putih|glowing)\s+sekali\s+pakai\b",
        "Tampilkan tekstur dan cara pakai saja tanpa klaim hasil instan.",
    ),
    # 3. Disparaging comparison against other products/brands (TikTok Content Policy Mar 2026)
    (
        "disparaging_comparison",
        "BLOCKED",
        r"\bkelemahan\s+(?:produk|merek|brand|serum|kursi|barang)\s+(?:lain|sebelah|biasa|murah)\b",
        "Ganti dengan 'Kriteria yang perlu dicek sebelum membeli' tanpa merendahkan produk lain.",
    ),
    (
        "disparaging_comparison",
        "BLOCKED",
        r"\b(?:merek|produk|brand)\s+(?:lain|sebelah)\s+(?:gampang|cepat|mudah)?\s*(?:rusak|patah|jebol|bocor|jelek|tipis|abal-abal)\b",
        "Dilarang membandingkan secara merendahkan dengan produk/merek lain.",
    ),
    (
        "disparaging_comparison",
        "BLOCKED",
        r"\byang\s+murah-murah\s+itu\s+(?:jelek|cepat\s+rusak|gampang\s+patah)\b",
        "Fokus pada kriteria memilih dan spesifikasi produk sendiri.",
    ),
    (
        "disparaging_comparison",
        "BLOCKED",
        r"\bjangan\s+beli\s+(?:merek|produk)\s+(?:lain|sebelah)\b",
        "Hapus ajakan menjatuhkan produk lain.",
    ),
    # 4. AI-faked visual results / avatar before-after effects (TikTok Shop ID AIGC Rule #2)
    (
        "aigc_faked_result",
        "BLOCKED",
        r"\bbefore[- ]and[- ]after\s+relief\b",
        "Hapus visual 'before-and-after relief' pada avatar AI (dilarang aturan AIGC TikTok ID).",
    ),
    (
        "aigc_faked_result",
        "BLOCKED",
        r"\b(?:skin\s+brightening\s+effect|wrinkles?\s+(?:vanish(?:ing)?|disappear(?:ing)?)|acne\s+(?:vanish(?:ing)?|clearing\s+instantly)|hair\s+regrow(?:ing|th)\s+effect|slimmer\s+waist\s+transformation|stain\s+vanishing\s+instantly)\b",
        "Visual AI dilarang memalsukan efek pemakaian pada kulit, rambut, tubuh, atau noda.",
    ),
    # 5. Pity selling / AI-fabricated crisis stories (TikTok Shop ID AIGC Rule #3)
    (
        "fictional_crisis_manipulation",
        "BLOCKED",
        r"\b(?:kasihan\s+banget\s+toko|toko\s+ini\s+mau\s+bangkrut|tolong\s+bantu\s+(?:beli|toko)|gudang\s+kebanjiran\s+butuh\s+modal|pabrik\s+terbakar\s+jual\s+rugi)\b",
        "Platform melarang narasi sedih/krisis fiktif untuk memancing pembelian.",
    ),
    (
        "fictional_crisis_manipulation",
        "BLOCKED",
        r"\b(?:crying\s+seller|flooded\s+warehouse\s+crisis|tragic\s+poverty\s+scene)\b",
        "Hapus adegan krisis/kesedihan buatan AI.",
    ),
    # 6. Health / medical worker persona (BPOM Reg. 18/2024)
    (
        "health_worker_persona",
        "BLOCKED",
        r"\b(?:sebagai\s+(?:dokter|apoteker|perawat|tenaga\s+medis|ahli\s+kulit)|dokter\s+(?:kulit|kecantikan|estetika)\s+merekomendasikan|rekomendasi\s+dokter\s+kulit)\b",
        "BPOM melarang iklan/testimoni kosmetik & kesehatan diperankan persona tenaga medis.",
    ),
    (
        "health_worker_persona",
        "BLOCKED",
        r"\b(?:dermatologist\s+presenter|medical\s+doctor\s+in\s+white\s+coat|pharmacist\s+presenter|wearing\s+a\s+white\s+doctor\s+coat\s+and\s+stethoscope)\b",
        "Gunakan persona pengguna biasa (ordinary user), dilarang memakai atribut dokter/nakes.",
    ),
    # 7. Minors / children <18 in AI visuals (Shopee Video ID AIGC Rule)
    (
        "minor_child_likeness",
        "BLOCKED",
        r"(?<!zero\s)(?<!no\s)(?<!without\s)\b(?:ai\s+child|little\s+boy|little\s+girl|toddler\s+playing|young\s+child\s+using|kid\s+model|baby\s+actor|anak\s+kecil\s+memakai|model\s+anak\s+kecil|bocah\s+memegang)\b",
        "Shopee Video melarang kemiripan AI anak di bawah 18 tahun; gunakan tangan orang dewasa saja.",
    ),
    # 8. Absolute guarantees, deceptive pricing, off-platform redirects
    (
        "absolute_guarantee",
        "BLOCKED",
        r"\b(?:garansi\s+100%|garansi\s+seumur\s+hidup|jaminan\s+uang\s+kembali\s+100%)\b",
        "Sebutkan kebijakan garansi/retur resmi sesuai etalase toko saja.",
    ),
    (
        "deceptive_pricing",
        "BLOCKED",
        r"\btermurah\s+se-?indonesia\b",
        "Ganti dengan info harga/promo sesuai listing.",
    ),
    (
        "deceptive_pricing",
        "WARNING",
        r"\bharga\s+pabrik\b",
        "Gunakan 'harga promo etalase' kecuali official store pabrikan.",
    ),
    (
        "deceptive_pricing",
        "BLOCKED",
        r"\b(?:pasti\s+gratis|gratis\s+tanpa\s+syarat)\b",
        "Sebutkan syarat voucher secara jujur atau arahkan cek etalase.",
    ),
    (
        "deceptive_pricing",
        "WARNING",
        r"\bwajib\s+beli\b",
        "Ganti dengan ajakan natural seperti 'patut dicoba'.",
    ),
    (
        "off_platform_redirect",
        "BLOCKED",
        r"\b(?:beli\s+(?:di|via|lewat)\s+(?:wa|whatsapp|dm|ig|instagram)|hubungi\s+wa|klik\s+link\s+bio(?:\s+wa)?|transfer\s+langsung|chat\s+(?:wa|whatsapp)|dm\s+(?:ig|instagram))\b",
        "Arahkan transaksi hanya ke Keranjang / Tautan Produk di dalam aplikasi.",
    ),
    # 9. Banned greeting opener warning
    (
        "weak_hook_greeting",
        "WARNING",
        r"^\s*(?:halo\s+guys|hai\s+guys|halo\s+teman-teman|hari\s+ini\s+aku\s+mau\s+review)\b",
        "Hindari sapaan basa-basi di 3 detik pertama; langsung buka dengan manfaat atau kriteria utama.",
    ),
]


_SENSITIVE_BEFORE_AFTER_RULES: list[tuple[str, str]] = [
    (
        r"\bbefore\s*(?:vs\.?|&|-|dan|/)\s*after\b",
        "Before-After dilarang pada kategori sensitif (kecantikan, perawatan diri, kesehatan/suplemen).",
    ),
    (
        r"\bbefore\s+after\b",
        "Before-After dilarang pada kategori sensitif; tunjukkan tekstur, kemasan, dan cara pakai harian.",
    ),
    (
        r"\bdulu\s+sebelum\s+(?:rutin\s+)?pakai\b[^.!?]{0,80}\b(?:kusam|jerawat|berjerawat|flek|keriput|rontok|gelap|kasar|perih)\b",
        "Dilarang mengklaim kontras sebelum-sesudah kondisi kulit/tubuh pada produk sensitif.",
    ),
]

_FAKE_URGENCY_PATTERNS: list[tuple[str, str]] = [
    (
        r"\b(?:stok(?:nya)?\s+(?:tinggal\s+sedikit|hampir\s+habis|menipis|sisa\s+\d+)|sering\s+habis\s+jelang\s+akhir\s+pekan|promo\s+berakhir\s+malam\s+ini|sebelum\s+kehabisan\s+stok)\b",
        "Klaim urgensi/stok hanya boleh dipakai bila data stok atau batas promo nyata diisi di PromoData.",
    ),
]

_FAKE_SOCIAL_PROOF_PATTERNS: list[tuple[str, str]] = [
    (
        r"\b(?:(?:ribuan|puluhan\s+ribu|jutaan)\s+(?:orang|pembeli)\s+(?:repeat\s+order|sudah\s+beli)|pantas\s+ulasannya\s+ramai\s+repeat\s+order|terjual\s+puluhan\s+ribu)\b",
        "Social proof hanya boleh dipakai bila rating atau jumlah terjual nyata diisi di PromoData.",
    ),
]

_REGULATED_CLAIM_PATTERNS: list[tuple[str, str, str]] = [
    ("bpom", r"\b(?:sudah\s+bpom|resmi\s+bpom|terdaftar\s+bpom|nomor\s+bpom|bpom\s+ri)\b", "BPOM"),
    ("halal", r"\b(?:bersertifikat\s+halal|halal\s+mui|label\s+halal|sudah\s+halal)\b", "Halal"),
    ("sni", r"\b(?:berstandar\s+sni|standar\s+sni|resmi\s+sni|sertifikat\s+sni)\b", "SNI"),
    ("klinis", r"\b(?:teruji\s+klinis|lulus\s+uji\s+klinis|uji\s+dermatologi|teruji\s+dermatologi|dermatologically\s+tested)\b", "Teruji Klinis"),
]


SAFE_REWRITES: list[tuple[str, str]] = [
    (r"\bmenyembuhkan\b", "membantu merawat"),
    (r"\bmengobati\b", "membantu menjaga"),
    (r"\bsembuh\s+total\b", "terasa lebih nyaman"),
    (r"\bmencegah\s+(?:penyakit|diabetes|kanker|stroke|infeksi|virus)\b", "mendukung rutinitas harian"),
    (r"\b100%\s*ampuh\b", "dirancang fungsional"),
    (r"\bhilang\s+permanen\b", "tampak lebih terawat"),
    (r"\bbebas\s+jerawat\s+total\b", "membantu merawat kulit berjerawat"),
    (r"\bturun(?:kan)?\s+(?:berat\s+badan|\d+\s*kg)\s+(?:dalam\s+)?\d+\s*(?:hari|minggu)\b", "mendukung pola makan teratur"),
    (r"\b(?:auto\s+kurus|pelangsing\s+instan|bakar\s+lemak\s+instan)\b", "praktis untuk rutinitas harian"),
    (r"\b(?:putih|cerah|glowing|mulus)\s+(?:instan\s+)?dalam\s+\d+\s*(?:hari|menit|detik|jam)\b", "nyaman dipakai rutin setiap hari"),
    (r"\b(?:putih|glowing)\s+sekali\s+pakai\b", "lembap nyaman dipakai harian"),
    (r"\bkelemahan\s+(?:produk|merek|brand|serum|kursi|barang)\s+(?:lain|sebelah|biasa|murah)\b", "Kriteria penting sebelum memilih"),
    (r"\b(?:merek|produk|brand)\s+(?:lain|sebelah)\s+(?:gampang|cepat|mudah)?\s*(?:rusak|patah|jebol|bocor|jelek|tipis|abal-abal)\b", "pilihan yang kurang tepat sering kurang nyaman dipakai"),
    (r"\byang\s+murah-murah\s+itu\s+(?:jelek|cepat\s+rusak|gampang\s+patah)\b", "penting mengecek detail material sebelum membeli"),
    (r"\bjangan\s+beli\s+(?:merek|produk)\s+(?:lain|sebelah)\b", "pastikan cek spesifikasi produk ini"),
    (r"\bbefore[- ]and[- ]after\s+relief\b", "calm everyday comfort"),
    (r"\b(?:skin\s+brightening\s+effect|wrinkles?\s+(?:vanish(?:ing)?|disappear(?:ing)?)|acne\s+(?:vanish(?:ing)?|clearing\s+instantly)|hair\s+regrow(?:ing|th)\s+effect|slimmer\s+waist\s+transformation|stain\s+vanishing\s+instantly)\b", "clean product texture showcase"),
    (r"\bkasihan\s+banget\s+toko\s+ini\s+mau\s+bangkrut\b", "produk ini punya detail fungsional menarik"),
    (r"\btolong\s+bantu\s+(?:beli|toko)(?:\s+biar\s+tidak\s+tutup)?\b", "cek detail produknya di keranjang"),
    (r"\b(?:gudang\s+kebanjiran\s+butuh\s+modal|pabrik\s+terbakar\s+jual\s+rugi)\b", "cek informasi resmi produk di etalase"),
    (r"\b(?:crying\s+seller|flooded\s+warehouse\s+crisis|tragic\s+poverty\s+scene)\b", "clean bright indoor setting"),
    (r"\b(?:sebagai\s+(?:dokter|apoteker|perawat|tenaga\s+medis|ahli\s+kulit)|dokter\s+(?:kulit|kecantikan|estetika)\s+merekomendasikan|rekomendasi\s+dokter\s+kulit)\b", "sebagai pengguna harian"),
    (r"\b(?:dermatologist\s+presenter|medical\s+doctor\s+in\s+white\s+coat|pharmacist\s+presenter|wearing\s+a\s+white\s+doctor\s+coat\s+and\s+stethoscope)\b", "casual Indonesian presenter"),
    (r"(?<!zero\s)(?<!no\s)(?<!without\s)\b(?:ai\s+child|little\s+boy|little\s+girl|toddler\s+playing|young\s+child\s+using|kid\s+model|baby\s+actor)\b", "adult Indonesian hands"),
    (r"\b(?:anak\s+kecil\s+memakai|model\s+anak\s+kecil|bocah\s+memegang)\b", "orang dewasa memperagakan"),
    (r"\b(?:garansi\s+100%|garansi\s+seumur\s+hidup|jaminan\s+uang\s+kembali\s+100%)\b", "sesuai ketentuan etalase resmi toko"),
    (r"\b(?:teruji\s+klinis|lulus\s+uji\s+klinis|uji\s+dermatologi)\b", "diformulasikan untuk pemakaian harian"),
    (r"\b(?:sudah\s+bpom|resmi\s+bpom|terdaftar\s+bpom|nomor\s+bpom|bpom\s+ri)\b", "detail kemasan tertera di etalase"),
    (r"\b(?:bersertifikat\s+halal|halal\s+mui|label\s+halal|sudah\s+halal)\b", "rincian komposisi tertera di kemasan"),
    (r"\b(?:berstandar\s+sni|standar\s+sni|resmi\s+sni|sertifikat\s+sni)\b", "spesifikasi material tertera di deskripsi"),
    (r"\btermurah\s+se-?indonesia\b", "harga sesuai etalase resmi"),
    (r"\bharga\s+pabrik\b", "harga promo etalase"),
    (r"\bpasti\s+gratis\b", "cek voucher di keranjang"),
    (r"\bgratis\s+tanpa\s+syarat\b", "cek promo dan voucher di keranjang"),
    (r"\bwajib\s+beli\b", "patut banget dicoba"),
    (r"\bbeli\s+(?:di|via|lewat)\s+(?:wa|whatsapp|dm|ig|instagram)\b", "cek di Keranjang"),
    (r"\bhubungi\s+wa\b", "cek Keranjang"),
    (r"\bklik\s+link\s+bio(?:\s+wa)?\b", "klik Tautan Produk di bawah"),
    (r"\btransfer\s+langsung\b", "checkout langsung di keranjang"),
    (r"\b(?:chat\s+(?:wa|whatsapp)|dm\s+(?:ig|instagram))\b", "cek langsung di Keranjang"),
    (r"^\s*(?:halo\s+guys|hai\s+guys|halo\s+teman-teman|hari\s+ini\s+aku\s+mau\s+review)[,!.\s]*", ""),
]


def normalize_platform_terms(text: str, platform_mode: PlatformMode = PlatformMode.SHOPEE) -> str:
    """Prevent TikTok 'Keranjang Kuning' bleeding into Shopee scripts and vice versa."""
    if not text:
        return text
    if platform_mode == PlatformMode.SHOPEE:
        return re.sub(r"\bkeranjang\s+kuning\b", "Keranjang Oranye", text, flags=re.IGNORECASE)
    if platform_mode == PlatformMode.TIKTOK:
        return re.sub(r"\bkeranjang\s+oranye\b", "Keranjang Kuning", text, flags=re.IGNORECASE)
    return re.sub(
        r"\bkeranjang\s+(kuning|oranye)\b",
        "keranjang di bawah",
        text,
        flags=re.IGNORECASE,
    )


def normalize_hashtags_in_caption(caption: str) -> str:
    """Ensure hashtags have no spaces inside tags (e.g. '#kursi lipat' -> '#kursilipat')."""
    if not caption:
        return caption
    fixed = re.sub(
        r"#([A-Za-z0-9_]+)\s+([A-Za-z0-9_]+)(?=\s*#|\s*$)",
        r"#\1\2",
        caption,
    )
    return fixed.strip()


def _verified_corpus_from_ledger(claim_ledger: list[ClaimItem] | None) -> str:
    if not claim_ledger:
        return ""
    return " ".join(
        f"{c.text} {c.evidence}"
        for c in claim_ledger
        if c.verified and c.source in ("label_foto", "listing", "catatan_user")
    ).lower()


def validate_identity_gates(
    profile: TalentSavedProfile | None,
    has_avatar_photo: bool = False,
    is_sensitive_category: bool = False,
    category_text: str = "",
) -> list[ComplianceIssue]:
    """Enforce T04 Identity Gates: written face consent, zero minors (<18), zero medical-worker personas."""
    issues: list[ComplianceIssue] = []
    if profile is None:
        return issues

    uses_avatar_face = profile.talent_presence not in (
        TalentPresence.FACELESS_BROLL,
        TalentPresence.HYBRID_REAL,
    )
    if (uses_avatar_face or has_avatar_photo) and not profile.avatar_consent_verified:
        issues.append(
            ComplianceIssue(
                category="avatar_consent_missing",
                severity="BLOCKED",
                matched_phrase="Avatar tanpa persetujuan izin wajah",
                field_name="Identitas Avatar",
                suggestion="Centang pernyataan wajib 'Ini wajah saya / saya punya izin tertulis' atau gunakan mode Tanpa Wajah / Hybrid Real.",
            )
        )

    combined_persona = f"{profile.talent_name} {profile.avatar_flow_tag} {profile.visual_notes}".strip()
    if re.search(
        r"\b(?:anak|bocah|balita|bayi|remaja\s+smp|child|kid|toddler|minor|teen|under\s*18|baby)\b",
        combined_persona,
        flags=re.IGNORECASE,
    ):
        issues.append(
            ComplianceIssue(
                category="minor_child_likeness",
                severity="BLOCKED",
                matched_phrase=combined_persona[:60],
                field_name="Identitas Avatar",
                suggestion="Dilarang memakai avatar/aktor AI berusia di bawah 18 tahun (termasuk untuk produk mainan/bayi).",
            )
        )

    is_cosmetic_or_health = is_sensitive_category or bool(
        re.search(
            r"\b(?:skincare|kosmetik|kecantikan|serum|sunscreen|suplemen|kesehatan|herbal|obat|perawatan)\b",
            category_text,
            flags=re.IGNORECASE,
        )
    )
    if is_cosmetic_or_health and re.search(
        r"\b(?:dokter|dr\.|apoteker|perawat|bidan|nakes|dermatolog|ahli\s+kulit|doctor|pharmacist|nurse|jas\s+dokter|stetoskop)\b",
        combined_persona,
        flags=re.IGNORECASE,
    ):
        issues.append(
            ComplianceIssue(
                category="health_worker_persona",
                severity="BLOCKED",
                matched_phrase=combined_persona[:60],
                field_name="Persona Avatar",
                suggestion="BPOM No. 18/2024 melarang persona tenaga kesehatan/medis pada promosi kosmetik & kesehatan.",
            )
        )

    return issues


def sanitize_text(
    text: str,
    is_sensitive_category: bool = False,
    promo_data: PromoData | None = None,
    verified_corpus: str = "",
) -> tuple[str, list[ComplianceIssue]]:
    """Scan text/visual prompt for banned patterns and return sanitized version + issues."""
    if not text:
        return text, []

    issues: list[ComplianceIssue] = []
    for category, severity, pattern, suggestion in BANNED_RULES:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            issues.append(
                ComplianceIssue(
                    category=category,
                    severity=severity,
                    matched_phrase=match.group(0),
                    suggestion=suggestion,
                )
            )

    if is_sensitive_category:
        for pattern, suggestion in _SENSITIVE_BEFORE_AFTER_RULES:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                issues.append(
                    ComplianceIssue(
                        category="sensitive_before_after",
                        severity="BLOCKED",
                        matched_phrase=match.group(0),
                        suggestion=suggestion,
                    )
                )

    has_urgency = promo_data.has_urgency_data if promo_data is not None else False
    if not has_urgency:
        for pattern, suggestion in _FAKE_URGENCY_PATTERNS:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                issues.append(
                    ComplianceIssue(
                        category="fake_urgency",
                        severity="BLOCKED",
                        matched_phrase=match.group(0),
                        suggestion=suggestion,
                    )
                )

    has_social = promo_data.has_social_proof_data if promo_data is not None else False
    if not has_social:
        for pattern, suggestion in _FAKE_SOCIAL_PROOF_PATTERNS:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                issues.append(
                    ComplianceIssue(
                        category="fake_social_proof",
                        severity="BLOCKED",
                        matched_phrase=match.group(0),
                        suggestion=suggestion,
                    )
                )

    v_low = (verified_corpus or "").lower()
    for token_key, pattern, label in _REGULATED_CLAIM_PATTERNS:
        if token_key not in v_low:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                issues.append(
                    ComplianceIssue(
                        category="unverified_regulated_claim",
                        severity="BLOCKED",
                        matched_phrase=match.group(0),
                        suggestion=f"Klaim '{label}' wajib memiliki bukti di kemasan/listing resmi pada Claim Ledger.",
                    )
                )

    rewritten = text
    for pattern, replacement in SAFE_REWRITES:
        if (
            ("bpom" in pattern and "bpom" in v_low)
            or ("halal" in pattern and "halal" in v_low)
            or ("sni" in pattern and "sni" in v_low)
            or ("klinis" in pattern and "klinis" in v_low)
        ):
            continue
        rewritten = re.sub(pattern, replacement, rewritten, flags=re.IGNORECASE)

    if is_sensitive_category:
        rewritten = re.sub(
            r"\bbefore\s*(?:vs\.?|&|-|dan|/)?\s*after\b",
            "rutinitas harian",
            rewritten,
            flags=re.IGNORECASE,
        )
        rewritten = re.sub(
            r"\bdulu\s+sebelum\s+(?:rutin\s+)?pakai\b[^.!?]{0,80}\b(?:kusam|jerawat|berjerawat|flek|keriput|rontok|gelap|kasar|perih)\b",
            "Saat dipakai rutin pagi dan malam",
            rewritten,
            flags=re.IGNORECASE,
        )

    if not has_urgency:
        rewritten = re.sub(
            r"\b(?:stok(?:nya)?\s+(?:tinggal\s+sedikit|hampir\s+habis|menipis|sisa\s+\d+)|sering\s+habis\s+jelang\s+akhir\s+pekan|promo\s+berakhir\s+malam\s+ini|sebelum\s+kehabisan\s+stok)\b",
            "detail lengkapnya ada di etalase",
            rewritten,
            flags=re.IGNORECASE,
        )

    if not has_social:
        rewritten = re.sub(
            r"\b(?:(?:ribuan|puluhan\s+ribu|jutaan)\s+(?:orang|pembeli)\s+(?:repeat\s+order|sudah\s+beli)|pantas\s+ulasannya\s+ramai\s+repeat\s+order|terjual\s+puluhan\s+ribu)\b",
            "spesifikasinya jelas di deskripsi toko",
            rewritten,
            flags=re.IGNORECASE,
        )

    rewritten = re.sub(r"\s{2,}", " ", rewritten).strip()
    if rewritten and rewritten[0].islower() and text and text[0].isupper():
        rewritten = rewritten[0].upper() + rewritten[1:]
    return rewritten, issues


def audit_text(
    text: str,
    is_sensitive_category: bool = False,
    field_name: str = "text",
    promo_data: PromoData | None = None,
    verified_corpus: str = "",
) -> ComplianceReport:
    """Audit a single Indonesian copy or English visual prompt string against platform policies."""
    rewritten, raw_issues = sanitize_text(
        text,
        is_sensitive_category=is_sensitive_category,
        promo_data=promo_data,
        verified_corpus=verified_corpus,
    )
    issues = [issue.model_copy(update={"field_name": field_name}) for issue in raw_issues]

    status: Literal["SAFE", "WARNING", "BLOCKED"] = "SAFE"
    if any(i.severity == "BLOCKED" for i in issues):
        status = "BLOCKED"
    elif any(i.severity == "WARNING" for i in issues):
        status = "WARNING"

    return ComplianceReport(status=status, issues=issues, rewritten_text=rewritten)


def audit_blueprint(
    bp: BlueprintResponse,
    promo_data: PromoData | None = None,
    profile: TalentSavedProfile | None = None,
    has_avatar_photo: bool = False,
) -> ComplianceReport:
    """Audit VO, headlines, captions, pinned comment, hook variants, AND visual prompts (T03, T04)."""
    all_issues: list[ComplianceIssue] = []
    is_sensitive = bp.product_analysis.is_sensitive_category or bool(
        re.search(
            r"\b(?:skincare|kosmetik|kecantikan|perawatan|suplemen|kesehatan|pelangsing|serum|sunscreen|herbal|bayi)\b",
            f"{bp.product_analysis.category} {bp.product_analysis.taxonomy_id} {bp.product_analysis.product_name}",
            flags=re.IGNORECASE,
        )
    )
    verified_corpus = _verified_corpus_from_ledger(bp.claim_ledger)

    all_issues.extend(
        validate_identity_gates(
            profile=profile,
            has_avatar_photo=has_avatar_photo,
            is_sensitive_category=is_sensitive,
            category_text=f"{bp.product_analysis.category} {bp.product_analysis.product_name}",
        )
    )

    for scene in bp.scenes:
        for val, fname in (
            (scene.role, f"Scene {scene.scene_number} Role"),
            (scene.vo_script_id, f"Scene {scene.scene_number} VO"),
            (scene.on_screen_text_id, f"Scene {scene.scene_number} Headline"),
            (scene.flow_prompt_en, f"Scene {scene.scene_number} Visual Prompt"),
            (scene.flow_voice_prompt_en, f"Scene {scene.scene_number} Audio/Flow Prompt"),
            (scene.keyframe_image_prompt_en, f"Scene {scene.scene_number} Keyframe Prompt"),
        ):
            if val and val.strip():
                rep = audit_text(
                    val,
                    is_sensitive_category=is_sensitive,
                    field_name=fname,
                    promo_data=promo_data,
                    verified_corpus=verified_corpus,
                )
                all_issues.extend(rep.issues)

    for idx, hv in enumerate(bp.hook_variants, start=1):
        for val, fname in (
            (hv.verbal_hook_id, f"Hook Variant {idx} Verbal"),
            (hv.on_screen_text_id, f"Hook Variant {idx} Text"),
            (hv.visual_hook_0_1s, f"Hook Variant {idx} Visual"),
        ):
            if val and val.strip():
                rep = audit_text(
                    val,
                    is_sensitive_category=is_sensitive,
                    field_name=fname,
                    promo_data=promo_data,
                    verified_corpus=verified_corpus,
                )
                all_issues.extend(rep.issues)

    for val, fname in (
        (bp.flow_setup.storyboard_grid_prompt_en, "Storyboard Grid Prompt"),
        (bp.flow_setup.start_to_end_prompt_en, "Start-to-End Frame Prompt"),
        (bp.capcut_finishing.shopee_caption_and_hashtags, "Caption Shopee"),
        (bp.capcut_finishing.tiktok_caption_and_hashtags, "Caption TikTok"),
        (bp.product_knowledge.pinned_comment_faq_id, "Pinned Comment FAQ"),
    ):
        if val and val.strip():
            rep = audit_text(
                val,
                is_sensitive_category=is_sensitive,
                field_name=fname,
                promo_data=promo_data,
                verified_corpus=verified_corpus,
            )
            all_issues.extend(rep.issues)

    status: Literal["SAFE", "WARNING", "BLOCKED"] = "SAFE"
    if any(i.severity == "BLOCKED" for i in all_issues):
        status = "BLOCKED"
    elif any(i.severity == "WARNING" for i in all_issues):
        status = "WARNING"

    return ComplianceReport(status=status, issues=all_issues, rewritten_text="")


def sanitize_blueprint(
    bp: BlueprintResponse,
    promo_data: PromoData | None = None,
) -> BlueprintResponse:
    """Return a copy of BlueprintResponse with Indonesian scripts AND English visual prompts sanitized."""
    is_sensitive = bp.product_analysis.is_sensitive_category or bool(
        re.search(
            r"\b(?:skincare|kosmetik|kecantikan|perawatan|suplemen|kesehatan|pelangsing|serum|sunscreen|herbal|bayi)\b",
            f"{bp.product_analysis.category} {bp.product_analysis.taxonomy_id} {bp.product_analysis.product_name}",
            flags=re.IGNORECASE,
        )
    )
    verified_corpus = _verified_corpus_from_ledger(bp.claim_ledger)

    def _clean(txt: str) -> str:
        return sanitize_text(
            txt,
            is_sensitive_category=is_sensitive,
            promo_data=promo_data,
            verified_corpus=verified_corpus,
        )[0]

    clean_scenes = []
    for scene in bp.scenes:
        role_clean = _clean(scene.role)
        if is_sensitive and "before" in role_clean.lower():
            role_clean = "Rutinitas Pemakaian"
        vo_clean = _clean(scene.vo_script_id)
        ost_clean = _clean(scene.on_screen_text_id)
        vis_clean = _clean(scene.flow_prompt_en)
        voice_clean = _clean(scene.flow_voice_prompt_en) if scene.flow_voice_prompt_en else ""
        kf_clean = _clean(scene.keyframe_image_prompt_en) if scene.keyframe_image_prompt_en else ""
        clean_scenes.append(
            scene.model_copy(
                update={
                    "role": role_clean or scene.role,
                    "vo_script_id": vo_clean or "Cek detail lengkap produk ini di etalase resmi.",
                    "on_screen_text_id": ost_clean or "Cek detail produk",
                    "flow_prompt_en": vis_clean,
                    "flow_voice_prompt_en": voice_clean,
                    "keyframe_image_prompt_en": kf_clean,
                }
            )
        )

    clean_hooks = [
        hv.model_copy(
            update={
                "verbal_hook_id": _clean(hv.verbal_hook_id) or hv.verbal_hook_id,
                "on_screen_text_id": _clean(hv.on_screen_text_id) or hv.on_screen_text_id,
                "visual_hook_0_1s": _clean(hv.visual_hook_0_1s) or hv.visual_hook_0_1s,
            }
        )
        for hv in bp.hook_variants
    ]

    full_vo_clean = " ".join(s.vo_script_id.strip() for s in clean_scenes)
    caption_clean = _clean(bp.capcut_finishing.shopee_caption_and_hashtags)
    tt_clean = _clean(bp.capcut_finishing.tiktok_caption_and_hashtags)
    pin_clean = _clean(bp.product_knowledge.pinned_comment_faq_id)
    clean_finishing = bp.capcut_finishing.model_copy(
        update={
            "full_vo_script_id": full_vo_clean,
            "shopee_caption_and_hashtags": normalize_hashtags_in_caption(caption_clean),
            "tiktok_caption_and_hashtags": normalize_hashtags_in_caption(tt_clean),
        }
    )
    clean_knowledge = bp.product_knowledge.model_copy(
        update={"pinned_comment_faq_id": pin_clean}
    )
    clean_setup = bp.flow_setup.model_copy(
        update={
            "storyboard_grid_prompt_en": _clean(bp.flow_setup.storyboard_grid_prompt_en),
            "start_to_end_prompt_en": _clean(bp.flow_setup.start_to_end_prompt_en),
        }
    )
    return bp.model_copy(
        update={
            "product_knowledge": clean_knowledge,
            "hook_variants": clean_hooks,
            "flow_setup": clean_setup,
            "scenes": clean_scenes,
            "capcut_finishing": clean_finishing,
        }
    )
