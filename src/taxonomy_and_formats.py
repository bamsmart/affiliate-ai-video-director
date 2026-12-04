"""15-Category Taxonomy, 6-Element Scene Structures, 12 UGC Formats, Tempo Validator, Data-Driven CTA, & Variation Engine."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import hashlib
from pathlib import Path
import re
from typing import Any

import yaml

from src.schemas import (
    MAX_FLOW_SCENE_SEC,
    MIN_FLOW_SCENE_SEC,
    BuyerSegment,
    HookType,
     HookVariant,
    PhoneCaptureInstruction,
    PlatformMode,
    PromoData,
    UGCFormat,
    VideoGoal,
)

POSITIVE_CLEAN_FRAME_SUFFIX = "Clean unbranded background, plain surfaces, blank screens."
WORDS_PER_SEC_TARGET = 2.3
SPEECH_END_BUFFER_SEC = 0.7

SHOT_LIBRARY_PATH = Path(__file__).resolve().parent / "shot_library.yaml"


@dataclass(frozen=True)
class CategorySpec:
    taxonomy_id: str
    label_id: str
    is_sensitive: bool
    recommend_hybrid_real: bool
    default_framing: str
    default_setting_id: str
    low_risk_action_en: str
    medium_risk_state_change_en: str
    high_risk_real_clip_id: str
    prohibitions_id: str
    keywords: tuple[str, ...]


CATEGORY_TAXONOMY: dict[str, CategorySpec] = {
    "pakaian": CategorySpec(
        taxonomy_id="pakaian",
        label_id="Pakaian & Fashion",
        is_sensitive=False,
        recommend_hybrid_real=True,
        default_framing="three-quarter medium shot",
        default_setting_id="Sudut kamar terang dekat rak pakaian rapi",
        low_risk_action_en="lifts the fabric edge gently to show natural cotton drape, neat collar stitching, and surface weave",
        medium_risk_state_change_en="transitions cleanly from folded garment on table to upright hanger display",
        high_risk_real_clip_id="Rekam HP 4 detik: pegang serat kain dari dekat dan bentangkan lebar bahu/dada asli tanpa klaim ukuran pasti pas.",
        prohibitions_id="Dilarang mengklaim ukuran pasti pas di semua bentuk tubuh lewat AI; sebutkan ukuran cm aktual dari deskripsi.",
        keywords=("kaos", "baju", "kemeja", "jaket", "hoodie", "celana", "rok", "gamis", "dress", "pakaian", "cardigan", "oversize", "kain", "katun", "hijab", "jilbab", "pashmina"),
    ),
    "sepatu": CategorySpec(
        taxonomy_id="sepatu",
        label_id="Sepatu & Alas Kaki",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium close-up",
        default_setting_id="Teras rumah Indonesia teduh sore hari",
        low_risk_action_en="turns the footwear a quarter turn at eye level showing sole profile, upper stitching, and heel shape",
        medium_risk_state_change_en="transitions from side profile on clean floor to angled sole tread view",
        high_risk_real_clip_id="Rekam HP 4 detik: tekan bantalan insole dengan ibu jari dan tunjukkan kelenturan outsole asli.",
        prohibitions_id="Jangan klaim anti-pegel medis; jelaskan material sol dan panduan panjang insole (cm).",
        keywords=("sepatu", "sneakers", "sandal", "loafers", "heels", "boots", "flatshoes", "slip on", "alas kaki"),
    ),
    "tas": CategorySpec(
        taxonomy_id="tas",
        label_id="Tas & Dompet",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium shot",
        default_setting_id="Ruang tengah rumah Indonesia dekat jendela pagi",
        low_risk_action_en="holds the bag by its strap at waist-to-chest height showing clean silhouette, strap stitching, and side proportions",
        medium_risk_state_change_en="transitions using first and last frame from zipped exterior view to open main compartment view",
        high_risk_real_clip_id="Rekam HP 4 detik: buka-tutup resleting utama dan masukkan laptop/buku asli untuk bukti muatan.",
        prohibitions_id="Aksi buka resleting multi-kompartemen wajib memakai First+Last Frame atau rekaman tangan asli.",
        keywords=("tas", "ransel", "backpack", "totebag", "slingbag", "selempang", "dompet", "koper", "pouch"),
    ),
    "kecantikan": CategorySpec(
        taxonomy_id="kecantikan",
        label_id="Kecantikan & Skincare",
        is_sensitive=True,
        recommend_hybrid_real=True,
        default_framing="medium close-up",
        default_setting_id="Meja rias kayu hangat dekat jendela kamar",
        low_risk_action_en="holds the bottle near shoulder height and tilts it gently so soft morning light highlights the authentic label",
        medium_risk_state_change_en="transitions cleanly from capped bottle upright on vanity to dropper resting beside a single clear drop on back of adult hand",
        high_risk_real_clip_id="Rekam HP 4 detik: teteskan/oleskan tekstur asli di punggung tangan sendiri dekat cahaya jendela (tanpa filter).",
        prohibitions_id="DILARANG Before-After wajah, dilarang efek kulit memutih/mulus dengan AI, dilarang persona dokter/nakes (BPOM 18/2024).",
        keywords=("serum", "skincare", "sunscreen", "moisturizer", "toner", "cushion", "lip", "lipstik", "tint", "foundation", "bedak", "cleanser", "facial", "niacinamide", "retinol", "ceramide", "kosmetik", "wajah"),
    ),
    "perawatan_diri": CategorySpec(
        taxonomy_id="perawatan_diri",
        label_id="Perawatan Diri & Tubuh",
        is_sensitive=True,
        recommend_hybrid_real=True,
        default_framing="medium close-up",
        default_setting_id="Meja rias kayu hangat dekat jendela kamar",
        low_risk_action_en="presents the bottle cleanly at chest height with a gentle quarter turn showing packaging size and nozzle",
        medium_risk_state_change_en="transitions from closed bottle on clean counter to neat lotion texture swatch on adult wrist",
        high_risk_real_clip_id="Rekam HP 4 detik: tekan pump sekali di telapak tangan asli untuk memperlihatkan tekstur.",
        prohibitions_id="Dilarang Before-After tubuh/rambut/kulit dengan AI dan dilarang klaim menyembuhkan masalah medis.",
        keywords=("parfum", "perfume", "body lotion", "shampoo", "sampo", "sabun", "body wash", "deodorant", "hair tonic", "hair mist", "pasta gigi", "scrub"),
    ),
    "kesehatan_suplemen": CategorySpec(
        taxonomy_id="kesehatan_suplemen",
        label_id="Kesehatan & Suplemen",
        is_sensitive=True,
        recommend_hybrid_real=True,
        default_framing="medium close-up",
        default_setting_id="Meja makan kayu bersih dengan cahaya siang alami",
        low_risk_action_en="holds the sealed container steadily in clean daylight showing authentic front nutrition label clearly",
        medium_risk_state_change_en="transitions from sealed container beside a clean glass of water to tidy daily table setup",
        high_risk_real_clip_id="Rekam HP 4 detik: tunjukkan kemasan asli, nomor izin edar tercetak di kemasan, dan cara penyajian.",
        prohibitions_id="DILARANG klaim menyembuhkan/mencegah penyakit, pelangsing instan, persona dokter/apoteker, atau BPOM tanpa bukti kemasan.",
        keywords=("suplemen", "vitamin", "kolagen", "collagen", "herbal", "madu", "probiotik", "protein", "whey", "kesehatan", "imun", "kapsul", "tablet"),
    ),
    "makanan_minuman": CategorySpec(
        taxonomy_id="makanan_minuman",
        label_id="Makanan & Minuman",
        is_sensitive=False,
        recommend_hybrid_real=True,
        default_framing="medium close-up",
        default_setting_id="Meja makan kayu bersih dengan cahaya siang alami",
        low_risk_action_en="presents the sealed food pack cleanly on a tidy wooden dining table in warm natural daylight",
        medium_risk_state_change_en="transitions from sealed pouch upright on table to served portion in a clean ceramic bowl beside the pack",
        high_risk_real_clip_id="Rekam HP 4 detik: buka kemasan asli, tuang ke piring/gelas, dan tunjukkan tekstur makanan sebenarnya.",
        prohibitions_id="Jangan klaim khasiat medis/diet; bahas rasa, tekstur, berat bersih (gram), dan kemudahan saji.",
        keywords=("kopi", "teh", "snack", "cemilan", "keripik", "sambal", "bumbu", "cokelat", "minuman", "makanan", "susu", "oat", "granola"),
    ),
    "dapur": CategorySpec(
        taxonomy_id="dapur",
        label_id="Peralatan Dapur & Masak",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium close-up",
        default_setting_id="Meja dapur minimalis terang di rumah Indonesia",
        low_risk_action_en="holds the kitchenware steadily over a clean bright kitchen counter highlighting handle grip and inner finish",
        medium_risk_state_change_en="transitions from lid-closed pot on counter to lid resting neatly beside it",
        high_risk_real_clip_id="Rekam HP 4 detik: tes tuang air atau angkat gagang di dapur asli untuk membuktikan keseimbangan.",
        prohibitions_id="Jangan memvisualisasikan api besar atau noda menghilang instan dengan AI.",
        keywords=("panci", "wajan", "pisau", "blender", "chopper", "tumbler", "botol minum", "termos", "lunchbox", "kotak makan", "spatula", "air fryer", "dapur", "masak"),
    ),
    "elektronik_kecil": CategorySpec(
        taxonomy_id="elektronik_kecil",
        label_id="Elektronik Kecil Rumah",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium close-up",
        default_setting_id="Meja belajar / kerja rapi dengan lampu hangat",
        low_risk_action_en="holds the compact appliance steadily at chest height showing physical buttons, vents, and cord/port neatly",
        medium_risk_state_change_en="transitions from device resting off on desk to upright active placement in warm light",
        high_risk_real_clip_id="Rekam HP 4 detik: tekan tombol nyala dan rekam suara hembusan/mesin asli tanpa musik latar.",
        prohibitions_id="Hindari layar digital bertuliskan angka baru di AI; gunakan blank screens agar teks tidak berhalusinasi.",
        keywords=("kipas", "fan", "vacuum", "setrika", "steamer", "humidifier", "lampu", "senter", "dispenser", "timbangan", "elektronik"),
    ),
    "aksesoris_hp": CategorySpec(
        taxonomy_id="aksesoris_hp",
        label_id="Aksesoris HP & Gadget",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium close-up",
        default_setting_id="Meja belajar / kerja rapi dengan lampu hangat",
        low_risk_action_en="holds the compact gadget accessory in palm showing port alignment, compact scale, and matte finish",
        medium_risk_state_change_en="transitions from charging case closed on desk to neatly opened case beside device",
        high_risk_real_clip_id="Rekam HP 4 detik: colokkan kabel/pasang ke HP asli dan tunjukkan ukuran genggaman tangan.",
        prohibitions_id="Pastikan layar HP tetap mati/polos (blank screens) agar AI tidak mengarang UI aneh.",
        keywords=("tws", "earbuds", "headset", "powerbank", "charger", "kabel", "casing", "case hp", "tripod", "holder", "mouse", "keyboard", "gadget"),
    ),
    "furnitur": CategorySpec(
        taxonomy_id="furnitur",
        label_id="Furnitur & Rumah Tangga",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium shot",
        default_setting_id="Ruang tengah rumah Indonesia dekat jendela pagi",
        low_risk_action_en="stands or sits naturally beside the furniture piece showing full legs, height scale, and surface stability",
        medium_risk_state_change_en="transitions from empty tidy room corner to organized shelf placement",
        high_risk_real_clip_id="Rekam HP 4 detik: goyangkan pelan rangka asli dengan tangan untuk bukti kekokohan.",
        prohibitions_id="Wajib tampilkan kaki/alas bawah utuh 100%; dilarang merakit/melipat langsung di 1 klip AI.",
        keywords=("meja", "rak", "lemari", "sofa", "kasur", "matras", "bantal", "kursi kerja", "bangku", "stool", "kabinet", "furnitur"),
    ),
    "outdoor": CategorySpec(
        taxonomy_id="outdoor",
        label_id="Outdoor, Camping & Hobi",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium shot",
        default_setting_id="Teras rumah Indonesia teduh sore hari",
        low_risk_action_en="sits comfortably on @ProductAuthority in full medium view and pats the side support calmly to show grounded stability",
        medium_risk_state_change_en="transitions using first and last frame between upright backrest angle and reclined rest angle",
        high_risk_real_clip_id="Rekam HP 4 detik: lipat/buka rangka asli dengan tangan untuk membuktikan kepraktisan mekanisme.",
        prohibitions_id="Dilarang kata kerja folding/unfolding langsung di prompt video tunggal; gunakan First+Last Frame atau klip HP asli.",
        keywords=("kursi lipat", "camping", "outdoor", "tenda", "carrier", "gunung", "pancing", "sepeda", "hiking", "matras lipat", "seekday", "trailtop"),
    ),
    "mainan": CategorySpec(
        taxonomy_id="mainan",
        label_id="Mainan & Edukasi",
        is_sensitive=False,
        recommend_hybrid_real=True,
        default_framing="medium close-up",
        default_setting_id="Meja makan kayu bersih dengan cahaya siang alami",
        low_risk_action_en="adult Indonesian hands only demonstrate the smooth rounded edges and pieces on a clean wooden tabletop, zero children in frame",
        medium_risk_state_change_en="transitions with adult hands only from boxed set on table to neatly arranged pieces",
        high_risk_real_clip_id="Rekam HP 4 detik: tangan orang dewasa memegang kepingan mainan untuk tunjukkan ketebalan dan tepi halus.",
        prohibitions_id="WAJIB tangan orang dewasa saja — Shopee Video melarang keras kemiripan AI anak di bawah 18 tahun.",
        keywords=("mainan", "edukasi", "puzzle", "lego", "balok", "boneka", "board game", "montessori"),
    ),
    "bayi": CategorySpec(
        taxonomy_id="bayi",
        label_id="Perlengkapan Ibu & Bayi",
        is_sensitive=True,
        recommend_hybrid_real=True,
        default_framing="medium close-up",
        default_setting_id="Ruang tengah rumah Indonesia dekat jendela pagi",
        low_risk_action_en="adult Indonesian presenter holds the baby gear item cleanly showing soft material texture and safety buckle, zero children or babies in frame",
        medium_risk_state_change_en="transitions on a clean table with adult hands only showing compact storage shape",
        high_risk_real_clip_id="Rekam HP 4 detik: raba kelembutan bahan dan kunci pengaman menggunakan tangan orang dewasa.",
        prohibitions_id="DILARANG menampilkan bayi/anak AI (<18 tahun) dan dilarang klaim medis; hanya orang dewasa atau produk saja.",
        keywords=("bayi", "stroller", "popok", "botol susu", "gendongan", "mpasi", "selimut bayi", "perlengkapan bayi"),
    ),
    "otomotif": CategorySpec(
        taxonomy_id="otomotif",
        label_id="Otomotif & Aksesoris Kendaraan",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium close-up",
        default_setting_id="Teras rumah Indonesia teduh sore hari",
        low_risk_action_en="holds the automotive accessory steadily in clean outdoor shade showing build thickness and mounting clip",
        medium_risk_state_change_en="transitions from handheld accessory view to neat placement beside parked vehicle interior",
        high_risk_real_clip_id="Rekam HP 4 detik: pasang ke helm/dashboard kendaraan asli dalam kondisi parkir aman.",
        prohibitions_id="Jangan tampilkan adegan berkendara sambil merekam atau noda baret hilang instan dengan AI.",
        keywords=("helm", "jas hujan", "sarung tangan motor", "parfum mobil", "holder motor", "kanebo", "lap microfiber", "otomotif", "mobil", "motor"),
    ),
    "umum": CategorySpec(
        taxonomy_id="umum",
        label_id="Kebutuhan Harian Umum",
        is_sensitive=False,
        recommend_hybrid_real=False,
        default_framing="medium close-up",
        default_setting_id="Ruang tengah rumah Indonesia dekat jendela pagi",
        low_risk_action_en="presents @ProductAuthority steadily at chest height in natural daylight showing true scale and finish",
        medium_risk_state_change_en="transitions smoothly between front packshot angle and angled side detail view",
        high_risk_real_clip_id="Rekam HP 4 detik: pegang produk di cahaya jendela alami untuk memperlihatkan ukuran nyata di tangan.",
        prohibitions_id="Pastikan bentuk, warna, dan jumlah unit sama persis dengan yang dijual di keranjang.",
        keywords=(),
    ),
}


def classify_product_taxonomy(product_name: str, category_text: str = "", specs_text: str = "") -> CategorySpec:
    """Classify product into one of the 15 rich category specs (T12)."""
    blob = f"{product_name} {category_text}".lower()
    # Priority order: check outdoor seating before generic furnitur, mainan/bayi before umum, pakaian before umum
    priority_ids = [
        "mainan",
        "bayi",
        "kecantikan",
        "kesehatan_suplemen",
        "perawatan_diri",
        "pakaian",
        "sepatu",
        "tas",
        "outdoor",
        "dapur",
        "aksesoris_hp",
        "elektronik_kecil",
        "makanan_minuman",
        "otomotif",
        "furnitur",
    ]
    for tid in priority_ids:
        spec = CATEGORY_TAXONOMY[tid]
        if tid == category_text.strip().lower():
            return spec
        for kw in spec.keywords:
            if re.search(rf"\b{re.escape(kw)}\b", blob):
                return spec

    if specs_text:
        spec_blob = specs_text.lower()[:600]
        for tid in priority_ids:
            spec = CATEGORY_TAXONOMY[tid]
            for kw in spec.keywords:
                if re.search(rf"\b{re.escape(kw)}\b", spec_blob):
                    return spec

    return CATEGORY_TAXONOMY["umum"]


# ── 12 UGC Format Beat Specs & Goal Selector (T13, T14) ──────────────────────
@dataclass(frozen=True)
class FormatBeatSpec:
    ugc_format: UGCFormat
    label_id: str
    goal: VideoGoal
    recommended_sec_range: tuple[int, int]
    default_scene_roles: tuple[str, ...]
    summary_id: str


FORMAT_CATALOG: dict[UGCFormat, FormatBeatSpec] = {
    UGCFormat.PROBLEM_SOLUTION: FormatBeatSpec(
        ugc_format=UGCFormat.PROBLEM_SOLUTION,
        label_id="Problem → Solution",
        goal=VideoGoal.FAST_SALES,
        recommended_sec_range=(15, 16),
        default_scene_roles=("Hook", "Kriteria Memilih", "Solusi & CTA"),
        summary_id="Buka keluhan nyata + kriteria memilih -> fitur solusi terverifikasi + CTA.",
    ),
    UGCFormat.TIGA_ALASAN: FormatBeatSpec(
        ugc_format=UGCFormat.TIGA_ALASAN,
        label_id="3 Alasan Beli",
        goal=VideoGoal.FAST_SALES,
        recommended_sec_range=(20, 24),
        default_scene_roles=("Hook", "Alasan #1 (Feature→Benefit)", "Alasan #2 & #3 + Bukti", "CTA"),
        summary_id="Satu alasan konkret per segmen: nama fitur di layar -> manfaat harian -> bukti.",
    ),
    UGCFormat.BALAS_KOMENTAR: FormatBeatSpec(
        ugc_format=UGCFormat.BALAS_KOMENTAR,
        label_id="Balas Komentar Pembeli",
        goal=VideoGoal.FAST_SALES,
        recommended_sec_range=(15, 20),
        default_scene_roles=("Hook Pertanyaan Komentar", "Bukti Jawaban Faktual", "CTA"),
        summary_id="Jawab keraguan terbesar pembeli secara langsung dengan bukti visual + CTA.",
    ),
    UGCFormat.POV: FormatBeatSpec(
        ugc_format=UGCFormat.POV,
        label_id="POV Situasi Harian",
        goal=VideoGoal.FAST_SALES,
        recommended_sec_range=(12, 15),
        default_scene_roles=("Hook POV", "Momen Pakai Produk", "CTA Ringkas"),
        summary_id="'POV: akhirnya nemu...' -> situasi relatable -> momen produk bekerja + CTA.",
    ),
    UGCFormat.BEDAH_DETAIL: FormatBeatSpec(
        ugc_format=UGCFormat.BEDAH_DETAIL,
        label_id="Bedah Detail Spesifikasi",
        goal=VideoGoal.EXPLAIN_DETAILS,
        recommended_sec_range=(30, 45),
        default_scene_roles=(
            "Hook Spesifikasi",
            "Bedah Spek #1 (Macro)",
            "Demo Fitur #2",
            "Detail Material #3",
            "Objection Killer",
            "CTA & Pinned Spek",
        ),
        summary_id="1 fitur = 1 klip detail/makro (Feature→Benefit→Proof) + tabel spek lengkap di Pinned Comment.",
    ),
    UGCFormat.TUTORIAL: FormatBeatSpec(
        ugc_format=UGCFormat.TUTORIAL,
        label_id="Tutorial / Cara Pakai",
        goal=VideoGoal.EXPLAIN_DETAILS,
        recommended_sec_range=(20, 30),
        default_scene_roles=("Hook Hasil Rapi", "Langkah 1 & 2", "Tips Hindari Salah Pakai", "CTA"),
        summary_id="Tunjukkan kemudahan langkah 1-2-3 + tips pemakaian agar awet + CTA.",
    ),
    UGCFormat.ASMR_DETAIL: FormatBeatSpec(
        ugc_format=UGCFormat.ASMR_DETAIL,
        label_id="ASMR Tekstur & Detail",
        goal=VideoGoal.EXPLAIN_DETAILS,
        recommended_sec_range=(10, 15),
        default_scene_roles=("Hook Suara/Tekstur", "Macro Detail Spek", "CTA Tenang"),
        summary_id="Shot makro tekstur dan bunyi alami produk dengan VO tipis dan teks spek jelas.",
    ),
    UGCFormat.REASON_TO_BELIEVE: FormatBeatSpec(
        ugc_format=UGCFormat.REASON_TO_BELIEVE,
        label_id="Kenapa Harus Pakai / Reason-to-Believe",
        goal=VideoGoal.WHY_BUY,
        recommended_sec_range=(24, 35),
        default_scene_roles=(
            "Hook Kebutuhan Nyata",
            "Kriteria Wajib Cek",
            "Bukti Spek Terverifikasi",
            "Value Math & Kebijakan Toko",
            "CTA",
        ),
        summary_id="Job-to-be-done -> kriteria memilih -> bukti spek -> hitung value harian / kebijakan retur -> CTA.",
    ),
    UGCFormat.MITOS_FAKTA: FormatBeatSpec(
        ugc_format=UGCFormat.MITOS_FAKTA,
        label_id="Mitos vs Fakta Produk",
        goal=VideoGoal.WHY_BUY,
        recommended_sec_range=(20, 24),
        default_scene_roles=("Hook 'Katanya...'", "Fakta #1 Terverifikasi", "Fakta #2 + Bukti", "CTA"),
        summary_id="Patahkan salah kaprah umum dengan fakta teknis terverifikasi tanpa menyebut merek lain.",
    ),
    UGCFormat.DAY_IN_MY_LIFE: FormatBeatSpec(
        ugc_format=UGCFormat.DAY_IN_MY_LIFE,
        label_id="Day-in-My-Life Rutinitas",
        goal=VideoGoal.AWARENESS_UGC,
        recommended_sec_range=(20, 30),
        default_scene_roles=("Hook Aktivitas Pagi", "Momen Pakai #1", "Momen Pakai #2", "CTA Santai"),
        summary_id="3–4 potongan rutinitas harian di mana produk hadir secara natural tanpa kesan iklan keras.",
    ),
    UGCFormat.FIRST_IMPRESSION: FormatBeatSpec(
        ugc_format=UGCFormat.FIRST_IMPRESSION,
        label_id="First Impression / Unboxing Jujur",
        goal=VideoGoal.AWARENESS_UGC,
        recommended_sec_range=(18, 25),
        default_scene_roles=("Hook Kesan Pertama", "Detail Kejutan + Catatan Jujur", "CTA"),
        summary_id="Sentuhan pertama produk + 1 detail mengejutkan + 1 catatan jujur (meningkatkan trust) + CTA.",
    ),
    UGCFormat.IDE_KADO: FormatBeatSpec(
        ugc_format=UGCFormat.IDE_KADO,
        label_id="Rekomendasi Ide Kado",
        goal=VideoGoal.AWARENESS_UGC,
        recommended_sec_range=(15, 20),
        default_scene_roles=("Hook Cocok Buat Siapa", "Alasan Bakal Terpakai & Kemasan", "CTA"),
        summary_id="Siapa penerimanya -> kenapa fungsional -> tampilan rapi & rentang harga listing -> CTA.",
    ),
}

GOAL_RECOMMENDED_FORMATS: dict[VideoGoal, list[UGCFormat]] = {
    VideoGoal.FAST_SALES: [
        UGCFormat.PROBLEM_SOLUTION,
        UGCFormat.TIGA_ALASAN,
        UGCFormat.BALAS_KOMENTAR,
        UGCFormat.POV,
    ],
    VideoGoal.EXPLAIN_DETAILS: [
        UGCFormat.BEDAH_DETAIL,
        UGCFormat.TUTORIAL,
        UGCFormat.ASMR_DETAIL,
    ],
    VideoGoal.WHY_BUY: [
        UGCFormat.REASON_TO_BELIEVE,
        UGCFormat.MITOS_FAKTA,
        UGCFormat.TIGA_ALASAN,
    ],
    VideoGoal.AWARENESS_UGC: [
        UGCFormat.DAY_IN_MY_LIFE,
        UGCFormat.FIRST_IMPRESSION,
        UGCFormat.IDE_KADO,
    ],
}


def recommend_formats_for_goal(goal: VideoGoal) -> list[FormatBeatSpec]:
    """Return recommended UGC formats for a selected VideoGoal (T13)."""
    return [FORMAT_CATALOG[fmt] for fmt in GOAL_RECOMMENDED_FORMATS.get(goal, [UGCFormat.PROBLEM_SOLUTION])]


# ── 6-Element Scene Structure (Hook → Pain → Detail → Solusi → Before-After → CTA) ──
@dataclass(frozen=True)
class SceneElementSpec:
    key: str
    label_id: str
    sensitive_label_id: str
    default_sec: int
    shot_role: str
    vo_guide_id: str
    on_screen_guide_id: str


SCENE_ELEMENT_ORDER: tuple[str, ...] = ("hook", "pain", "detail", "solusi", "before_after", "cta")

SCENE_ELEMENTS: dict[str, SceneElementSpec] = {
    "hook": SceneElementSpec(
        key="hook",
        label_id="Hook",
        sensitive_label_id="Hook",
        default_sec=4,
        shot_role="hook",
        vo_guide_id="Kalimat pembuka <=8 kata yang langsung menyentil; produk terlihat di detik 0–1, tanpa 'Halo guys'.",
        on_screen_guide_id="Teks hook <=6 kata.",
    ),
    "pain": SceneElementSpec(
        key="pain",
        label_id="Pain Point",
        sensitive_label_id="Pain Point",
        default_sec=6,
        shot_role="pain",
        vo_guide_id=(
            "Keluhan harian yang relatable dan ringan (bukan cerita sedih/krisis karangan, "
            "tanpa menjelekkan produk/merek lain, tanpa klaim penyakit)."
        ),
        on_screen_guide_id="Teks masalah <=6 kata, mis. 'Sering ngalamin ini?'",
    ),
    "detail": SceneElementSpec(
        key="detail",
        label_id="Detail Produk",
        sensitive_label_id="Detail Produk",
        default_sec=8,
        shot_role="detail",
        vo_guide_id="1–2 fitur terverifikasi dari Claim Ledger (bahan, ukuran, isi, konstruksi) — sebut fiturnya, bukan janji hasil.",
        on_screen_guide_id="Nama fitur/spek terverifikasi <=6 kata.",
    ),
    "solusi": SceneElementSpec(
        key="solusi",
        label_id="Solusi",
        sensitive_label_id="Solusi",
        default_sec=7,
        shot_role="demo",
        vo_guide_id="Fitur -> manfaat harian -> bukti: tunjukkan cara produk menjawab pain point di atas.",
        on_screen_guide_id="Manfaat harian <=6 kata.",
    ),
    "before_after": SceneElementSpec(
        key="before_after",
        label_id="Before-After",
        sensitive_label_id="Sebelum–Sesudah Rutinitas",
        default_sec=7,
        shot_role="before_after",
        vo_guide_id=(
            "Bandingkan SITUASI sebelum & sesudah memakai produk (ribet -> praktis, berantakan -> rapi). "
            "DILARANG hasil di wajah/kulit/tubuh, angka hasil, atau produk/merek lain."
        ),
        on_screen_guide_id="Kontras situasi <=6 kata, mis. 'Dulu ribet, sekarang ringkas'.",
    ),
    "cta": SceneElementSpec(
        key="cta",
        label_id="CTA",
        sensitive_label_id="CTA",
        default_sec=5,
        shot_role="cta",
        vo_guide_id="Ajakan ke keranjang; urgensi/social proof HANYA dari data promo nyata, selain itu CTA edukatif netral.",
        on_screen_guide_id="Arahan keranjang/komentar <=6 kata.",
    ),
}


@dataclass(frozen=True)
class SceneStructureSpec:
    key: str
    label_id: str
    scenes: tuple[tuple[str, ...], ...]


SCENE_STRUCTURES: dict[str, SceneStructureSpec] = {
    "6_scene": SceneStructureSpec(
        key="6_scene",
        label_id="6 scene · 1 unsur per scene (default)",
        scenes=(("hook",), ("pain",), ("detail",), ("solusi",), ("before_after",), ("cta",)),
    ),
    "4_scene": SceneStructureSpec(
        key="4_scene",
        label_id="4 scene · Hook+Pain & Solusi+Before-After digabung",
        scenes=(("hook", "pain"), ("detail",), ("solusi", "before_after"), ("cta",)),
    ),
    "3_scene": SceneStructureSpec(
        key="3_scene",
        label_id="3 scene · ringkas (2 unsur per scene)",
        scenes=(("hook", "pain"), ("detail", "solusi"), ("before_after", "cta")),
    ),
}
DEFAULT_SCENE_STRUCTURE = "6_scene"


def resolve_scene_structure(key_or_label: str | None = None) -> SceneStructureSpec:
    """Resolve a structure by key or label (falls back to the 6-scene default)."""
    raw = (key_or_label or "").strip()
    if raw in SCENE_STRUCTURES:
        return SCENE_STRUCTURES[raw]
    for spec in SCENE_STRUCTURES.values():
        if raw and raw == spec.label_id:
            return spec
    m = re.search(r"\b([346])\s*scene", raw.lower())
    if m and f"{m.group(1)}_scene" in SCENE_STRUCTURES:
        return SCENE_STRUCTURES[f"{m.group(1)}_scene"]
    return SCENE_STRUCTURES[DEFAULT_SCENE_STRUCTURE]


def structure_for_scene_count(scene_count: int) -> SceneStructureSpec:
    """Pick the structure matching a scene count (nearest by count, never dropping an element)."""
    for spec in SCENE_STRUCTURES.values():
        if len(spec.scenes) == scene_count:
            return spec
    if scene_count >= 5:
        return SCENE_STRUCTURES["6_scene"]
    return SCENE_STRUCTURES["3_scene"] if scene_count <= 3 else SCENE_STRUCTURES["4_scene"]


def normalize_scene_elements(raw: list[str] | tuple[str, ...] | None) -> list[str]:
    """Map free-form element names (from an LLM or legacy role labels) onto the 6 canonical keys, in story order."""
    aliases = {
        "hook": "hook",
        "pain": "pain",
        "pain_point": "pain",
        "painpoint": "pain",
        "masalah": "pain",
        "keluhan": "pain",
        "detail": "detail",
        "detail_produk": "detail",
        "produk_detail": "detail",
        "solusi": "solusi",
        "solution": "solusi",
        "before_after": "before_after",
        "before-after": "before_after",
        "beforeafter": "before_after",
        "sebelum_sesudah": "before_after",
        "cta": "cta",
    }
    found: set[str] = set()
    for item in raw or []:
        key = re.sub(r"[\s/]+", "_", str(item).strip().lower())
        if key in aliases:
            found.add(aliases[key])
    return [k for k in SCENE_ELEMENT_ORDER if k in found]


def scene_role_label(elements: list[str] | tuple[str, ...], is_sensitive: bool = False) -> str:
    """Human label for a (possibly blended) scene, e.g. 'Hook + Pain Point'."""
    labels = []
    for key in elements:
        spec = SCENE_ELEMENTS.get(key)
        if spec:
            labels.append(spec.sensitive_label_id if is_sensitive else spec.label_id)
    return " + ".join(labels) or "Scene"


def default_scene_duration(elements: list[str] | tuple[str, ...]) -> int:
    """Default length for a scene covering `elements`, capped to the per-generation Flow limit."""
    total = sum(SCENE_ELEMENTS[k].default_sec for k in elements if k in SCENE_ELEMENTS) or 6
    return max(MIN_FLOW_SCENE_SEC, min(MAX_FLOW_SCENE_SEC, total))


# ── Tempo & Scene Duration Validator (T07) ───────────────────────────────────
def max_words_for_duration(duration_sec: int, words_per_sec: float = WORDS_PER_SEC_TARGET) -> int:
    """Calculate safe spoken Indonesian word cap leaving speech finish buffer (2.3 words/sec)."""
    return max(5, int(round(duration_sec * words_per_sec)))


def calibrate_scene_duration(vo_word_count: int, requested_duration_sec: int) -> int:
    """Lengthen a scene just enough for its VO at 2.3 words/sec, always within the 3–15 s Flow limit."""
    natural_dur = (
        int(round((vo_word_count / WORDS_PER_SEC_TARGET) + SPEECH_END_BUFFER_SEC)) if vo_word_count > 0 else 0
    )
    chosen = max(int(requested_duration_sec or 0), natural_dur)
    return max(MIN_FLOW_SCENE_SEC, min(MAX_FLOW_SCENE_SEC, chosen))


def trim_vo_to_word_budget(vo_text: str, max_words: int) -> str:
    """Trim spoken VO cleanly at clause/word boundary while preserving trailing cart CTA (T07)."""
    words = [w for w in (vo_text or "").strip().split() if w]
    if len(words) <= max_words:
        return " ".join(words)

    tail_m = re.search(
        r"\b(?:di\s+)?(?:keranjang\s+(?:kuning|oranye|di\s+bawah)|tautan\s+produk\s+di\s+bawah)[.!?]*$",
        " ".join(words),
        flags=re.IGNORECASE,
    )
    if tail_m:
        tail_words = tail_m.group(0).split()
        head_budget = max(3, max_words - len(tail_words))
        clipped_head = " ".join(words[:head_budget]).rstrip(",;:-.")
        rejoined = f"{clipped_head}, {' '.join(tail_words)}"
        if not rejoined.endswith((".", "!", "?")):
            rejoined += "."
        return rejoined

    clipped = " ".join(words[:max_words]).rstrip(",;:-")
    if not clipped.endswith((".", "!", "?")):
        clipped += "."
    return clipped


# ── Positive Phrasing Transformer (T19 — Google Prompt Guide) ────────────────
_NEGATIVE_PHRASE_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"No text overlays,\s*no additional logos,\s*no readable screens\.?",
            re.IGNORECASE,
        ),
        POSITIVE_CLEAN_FRAME_SUFFIX,
    ),
    (re.compile(r"\bno background music,?\s*", re.IGNORECASE), ""),
    (re.compile(r"\bwith smooth pacing and no looping\b", re.IGNORECASE), "with smooth continuous single-take pacing"),
    (re.compile(r"\bno looping\b", re.IGNORECASE), "continuous single-take flow"),
    (re.compile(r"\bno speech\b", re.IGNORECASE), "pure ambient room tone"),
    (re.compile(r"\bno extra text\b", re.IGNORECASE), "clean unbranded surfaces"),
    (re.compile(r"\bdon't\s+\w+[^.,;]*", re.IGNORECASE), ""),
]


def rewrite_negative_to_positive_prompt(prompt_en: str) -> str:
    """Replace 'no/don't' negative constraints with Google-recommended positive descriptions (T19)."""
    out = prompt_en or ""
    for pat, repl in _NEGATIVE_PHRASE_REPLACEMENTS:
        out = pat.sub(repl, out)
    # Remove all existing occurrences of POSITIVE_CLEAN_FRAME_SUFFIX so we append it strictly once
    out = re.sub(
        r"\s*Clean unbranded background,\s*plain surfaces,\s*blank screens\.?",
        "",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(r",\s*,+", ", ", out)
    out = re.sub(r"\.\s*\.+", ".", out)
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r"[ \t]{2,}", " ", out).strip(" ,.")
    return f"{out}. {POSITIVE_CLEAN_FRAME_SUFFIX}" if out else POSITIVE_CLEAN_FRAME_SUFFIX


# ── Data-Backed CTA Selector (T15) ───────────────────────────────────────────
def platform_cart_phrase(platform_mode: PlatformMode) -> str:
    if platform_mode == PlatformMode.TIKTOK:
        return "Keranjang Kuning"
    if platform_mode == PlatformMode.BOTH:
        return "keranjang di bawah"
    return "Keranjang Oranye"


def select_data_backed_cta(
    platform_mode: PlatformMode,
    promo_data: PromoData | None = None,
    variation_seed: int = 0,
) -> tuple[str, str]:
    """Return `(vo_cta_sentence, cta_style_label)` backed strictly by real PromoData (T15)."""
    cart = platform_cart_phrase(platform_mode)
    p = promo_data or PromoData()

    candidates: list[tuple[str, str]] = []
    if p.voucher_info.strip() or p.promo_end_date.strip():
        v_txt = p.voucher_info.strip() or "promo aktifnya"
        end_txt = f" sampai {p.promo_end_date.strip()}" if p.promo_end_date.strip() else ""
        candidates.append(
            (f"Ada {v_txt}{end_txt}, langsung cek detailnya di {cart}.", "time_bound_verified")
        )
    if p.rating.strip() or p.sold_count.strip():
        parts = []
        if p.rating.strip():
            parts.append(f"rating {p.rating.strip()}")
        if p.sold_count.strip():
            parts.append(f"{p.sold_count.strip()}")
        joined = " dari ".join(parts)
        candidates.append(
            (f"Sudah tercatat {joined}, cek ulasan dan produknya di {cart}.", "social_proof_verified")
        )
    if p.return_policy.strip():
        candidates.append(
            (f"Toko menyediakan {p.return_policy.strip()}, cek ketentuannya di {cart}.", "risk_reversal_verified")
        )
    if p.variants_info.strip():
        candidates.append(
            (f"Tersedia pilihan {p.variants_info.strip()}, pilih varianmu di {cart}.", "variant_choice_verified")
        )

    if candidates:
        return candidates[variation_seed % len(candidates)]

    # Neutral educational CTAs when no promo/urgency/social data is entered
    edu_pool = [
        (f"Detail ukurannya aku taruh di komentar, produknya di {cart}.", "educational_neutral"),
        (f"Rincian bahannya sudah di komentar pertama, cek di {cart}.", "educational_neutral"),
        (f"Spek lengkapnya ada di komentar, langsung cek di {cart}.", "educational_neutral"),
        (f"Kalau cocok buat harianmu, detailnya cek lewat {cart}.", "educational_neutral"),
    ]
    return edu_pool[variation_seed % len(edu_pool)]


# ── Hybrid Real Smartphone Shot List Builder (T16) ───────────────────────────
def build_hybrid_real_clips(product_name: str, taxonomy_spec: CategorySpec) -> list[PhoneCaptureInstruction]:
    """Generate 3 quick smartphone capture instructions for Hybrid Real authenticity & safety (T16)."""
    return [
        PhoneCaptureInstruction(
            clip_number=1,
            duration_sec=4,
            shot_instruction_id=f"Pegang {product_name} di tangan pada detik pertama sambil rekam kalimat pembuka dengan suara asli.",
            lighting_and_angle_tip_id="Menghadap jendela siang hari (cahaya dari depan-samping, tanpa filter kecantikan).",
        ),
        PhoneCaptureInstruction(
            clip_number=2,
            duration_sec=5,
            shot_instruction_id=taxonomy_spec.high_risk_real_clip_id,
            lighting_and_angle_tip_id="Dekatkan kamera HP 15–20 cm, kunci fokus (tap layar pada produk) agar label & tekstur tajam.",
        ),
        PhoneCaptureInstruction(
            clip_number=3,
            duration_sec=4,
            shot_instruction_id=f"Letakkan {product_name} utuh di meja rapi sebagai penutup (hero shot) sambil arahkan ke keranjang.",
            lighting_and_angle_tip_id="Tahan kamera stabil 1–2 detik di akhir klip supaya penonton jelas melihat wujud asli produk.",
        ),
    ]


# ── Shot Library Loader & Variation Engine (T06) ─────────────────────────────
@lru_cache(maxsize=1)
def load_shot_library() -> dict[str, Any]:
    with SHOT_LIBRARY_PATH.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def build_three_hook_variants(
    product_name: str,
    taxonomy_spec: CategorySpec,
    specs_list: list[str],
    pain_points: list[str],
    variation_seed: int = 0,
) -> list[HookVariant]:
    """Generate 3 distinct 3-layer hook variants of DIFFERENT HookTypes (T10, formats-hooks-cta.md)."""
    short_name = " ".join(product_name.split()[:3]) or "produk ini"
    first_spec = specs_list[0] if specs_list else f"detail material {short_name}"
    first_pain = pain_points[0] if pain_points else f"salah pilih {taxonomy_spec.label_id.lower()}"

    # Extract any real number from specs if available
    num_match = re.search(r"\d+(?:[.,]\d+)?\s*(?:%|persen|ml|gr|kg|cm|mm|posisi|jam|liter)", first_spec, re.IGNORECASE)
    num_snippet = num_match.group(0) if num_match else ""

    all_templates: list[HookVariant] = [
        HookVariant(
            hook_type=HookType.CRITERIA_WARNING,
            visual_hook_0_1s=f"Tangan mengetuk {short_name} dua kali tepat di detik 0–1 di depan kamera.",
            on_screen_text_id="Cek ini sebelum beli!",
            verbal_hook_id=f"Sebelum beli {short_name}, wajib cek satu detail penting ini dulu.",
        ),
        HookVariant(
            hook_type=HookType.PAIN_MIRROR,
            visual_hook_0_1s=f"{short_name} langsung diangkat ke fokus utama pada detik pertama dekat cahaya jendela.",
            on_screen_text_id="Sering ngalamin ini juga?",
            verbal_hook_id=f"Sering kesel karena {first_pain.lower().rstrip('.')} pas dipakai harian?",
        ),
        HookVariant(
            hook_type=HookType.CURIOSITY_GAP,
            visual_hook_0_1s=f"Kamera push-in cepat ke permukaan {short_name} sambil diputar seperempat putaran.",
            on_screen_text_id="Jarang yang bahas detailnya",
            verbal_hook_id=f"Ternyata detail ini yang bikin {short_name} nyaman dipakai tiap hari.",
        ),
        HookVariant(
            hook_type=HookType.POV,
            visual_hook_0_1s=f"Sudut pandang tangan pengguna langsung menata {short_name} di meja terang pada 0–1 detik.",
            on_screen_text_id=f"POV: ketemu {short_name[:18]}",
            verbal_hook_id=f"POV: akhirnya ketemu {short_name} dengan {first_spec[:42].lower().rstrip('.')}.",
        ),
        HookVariant(
            hook_type=HookType.COMMENT_REPLY,
            visual_hook_0_1s=f"Presenter menunjuk detail {short_name} di detik pertama sambil menatap lensa.",
            on_screen_text_id="Jawab pertanyaan paling ramai",
            verbal_hook_id=f"Banyak yang nanya soal kualitas {short_name}, langsung aku tunjukin detailnya.",
        ),
        HookVariant(
            hook_type=HookType.PATTERN_INTERRUPT,
            visual_hook_0_1s=f"Shot makro dekat memperlihatkan tekstur asli {short_name} bergerak masuk fokus di 0,5 detik.",
            on_screen_text_id="Lihat detail aslinya dulu",
            verbal_hook_id=f"Perhatiin detail konstruksi {short_name} ini dari jarak dekat.",
        ),
    ]
    if num_snippet:
        all_templates.insert(
            0,
            HookVariant(
                hook_type=HookType.SPECIFIC_NUMBER,
                visual_hook_0_1s=f"{short_name} tampil utuh di detik 0–1 sambil menunjuk bagian {num_snippet}.",
                on_screen_text_id=f"Spek nyata {num_snippet}",
                verbal_hook_id=f"Punya spek {num_snippet}, ini alasan {short_name} fungsional banget.",
            ),
        )

    picked: list[HookVariant] = []
    seen_types: set[HookType] = set()
    n = len(all_templates)
    for offset in range(n):
        cand = all_templates[(variation_seed + offset) % n]
        if cand.hook_type not in seen_types:
            seen_types.add(cand.hook_type)
            # Enforce <= 6 words on-screen text
            ost_words = cand.on_screen_text_id.split()[:6]
            picked.append(cand.model_copy(update={"on_screen_text_id": " ".join(ost_words)}))
        if len(picked) == 3:
            break
    return picked


def compute_video_fingerprint(
    ugc_format: str,
    hook_type: str,
    durations: list[int],
    setting_en: str,
    camera_list: list[str],
    outfit: str,
    ending_shot_id: str,
    vo_text: str,
    shot_ids: list[str],
) -> dict[str, Any]:
    """Create a serializable fingerprint of a video plan for T06 uniqueness guard."""
    vo_tokens = sorted(set(re.findall(r"[a-z0-9]{3,}", (vo_text or "").lower())))
    return {
        "ugc_format": ugc_format,
        "hook_type": hook_type,
        "total_duration": sum(durations),
        "durations": durations,
        "setting_en": setting_en,
        "cameras": camera_list,
        "outfit": outfit,
        "ending_shot_id": ending_shot_id,
        "shot_ids": shot_ids,
        "vo_tokens": vo_tokens[:60],
    }


def compute_fingerprint_similarity(fp_a: dict[str, Any], fp_b: dict[str, Any]) -> float:
    """Compute weighted similarity [0.0..1.0] across VO tokens, shots, format, hook, duration, & context (T06)."""
    toks_a = set(fp_a.get("vo_tokens", []))
    toks_b = set(fp_b.get("vo_tokens", []))
    vo_sim = (len(toks_a & toks_b) / len(toks_a | toks_b)) if (toks_a or toks_b) else 0.0

    shots_a = set(fp_a.get("shot_ids", []))
    shots_b = set(fp_b.get("shot_ids", []))
    shot_sim = (len(shots_a & shots_b) / len(shots_a | shots_b)) if (shots_a or shots_b) else 0.0

    attr_matches = 0
    attr_total = 6
    if fp_a.get("ugc_format") == fp_b.get("ugc_format"):
        attr_matches += 1
    if fp_a.get("hook_type") == fp_b.get("hook_type"):
        attr_matches += 1
    if abs(int(fp_a.get("total_duration", 15)) - int(fp_b.get("total_duration", 15))) <= 1:
        attr_matches += 1
    if fp_a.get("setting_en") == fp_b.get("setting_en"):
        attr_matches += 1
    if fp_a.get("outfit") == fp_b.get("outfit"):
        attr_matches += 1
    if fp_a.get("ending_shot_id") == fp_b.get("ending_shot_id"):
        attr_matches += 1
    attr_sim = attr_matches / float(attr_total)

    return round(0.45 * vo_sim + 0.25 * shot_sim + 0.30 * attr_sim, 3)


def _shot_fits_category(shot: dict[str, Any], taxonomy_spec: CategorySpec | None, product_key: str = "") -> bool:
    """Keep category-specific shots (drop on hand, fabric drape, sitting) away from products they don't fit."""
    cats = shot.get("categories")
    if cats and not (taxonomy_spec and taxonomy_spec.taxonomy_id in cats):
        return False
    needs = shot.get("requires_keywords")
    if needs and not any(k in (product_key or "").lower() for k in needs):
        return False
    return True


def select_variation_recipe(
    product_key: str,
    variation_index: int = 0,
    scene_count: int = 6,
    taxonomy_spec: CategorySpec | None = None,
    preferred_goal: VideoGoal = VideoGoal.FAST_SALES,
    preferred_format: UGCFormat | None = None,
    buyer_segment: BuyerSegment = BuyerSegment.UMUM,
    past_fingerprints: list[dict[str, Any]] | None = None,
    scene_plan: list[tuple[str, ...]] | tuple[tuple[str, ...], ...] | None = None,
) -> dict[str, Any]:
    """Select a diverse combination of shots (one per story element), setting, light, outfit, format & hook (T06)."""
    lib = load_shot_library()
    shots = [s for s in lib.get("shots", []) if _shot_fits_category(s, taxonomy_spec, product_key)]
    plan = [tuple(p) for p in (scene_plan or structure_for_scene_count(scene_count).scenes)]
    plan_durations = [default_scene_duration(p) for p in plan]
    settings_pool = lib.get("settings_pool", [])
    outfits_pool = lib.get("outfits_pool", [])
    lighting_pool = lib.get("lighting_pool", [])

    by_role: dict[str, list[dict[str, Any]]] = {}
    for s in shots:
        by_role.setdefault(s["role"], []).append(s)

    base_hash = int(hashlib.sha256(product_key.encode("utf-8")).hexdigest()[:8], 16)
    goal_formats = GOAL_RECOMMENDED_FORMATS.get(preferred_goal, list(UGCFormat))
    all_formats = list(UGCFormat)

    best_recipe: dict[str, Any] | None = None
    best_max_sim = 1.0

    for attempt in range(12):
        step = variation_index + attempt
        seed = base_hash + step * 7

        chosen_format = (
            preferred_format
            if (preferred_format is not None and attempt == 0)
            else (goal_formats[step % len(goal_formats)] if attempt < 4 else all_formats[step % len(all_formats)])
        )
        hook_types = list(HookType)
        chosen_hook_type = hook_types[(base_hash + step * 3) % len(hook_types)]

        # Filter outdoor vs indoor preference gently on attempt 0, then rotate broadly for originality
        setting_item = settings_pool[(base_hash + step * 2) % len(settings_pool)]
        if attempt == 0 and taxonomy_spec and taxonomy_spec.taxonomy_id == "outdoor":
            outdoor_opts = [st for st in settings_pool if st.get("outdoor")]
            if outdoor_opts:
                setting_item = outdoor_opts[step % len(outdoor_opts)]

        outfit = outfits_pool[(base_hash + step * 5) % len(outfits_pool)]
        if buyer_segment == BuyerSegment.PEKERJA_KANTORAN and attempt == 0:
            outfit = "kemeja kasual rapi warna earth-tone"
        elif buyer_segment == BuyerSegment.MAHASISWA and attempt == 0:
            outfit = "kaos katun polos warna krem dengan outer tipis"

        light_cue = lighting_pool[(base_hash + step * 3) % len(lighting_pool)]

        # Pick one distinct shot per story element (Hook, Pain, Detail, Solusi, Before-After, CTA)
        element_shots: dict[str, dict[str, Any]] = {}
        for e_idx, elem in enumerate(SCENE_ELEMENT_ORDER):
            role = SCENE_ELEMENTS[elem].shot_role
            pool = by_role.get(role) or by_role.get("lifestyle") or shots
            element_shots[elem] = pool[(seed + e_idx * 3 + step) % len(pool)]
        selected_shots = [element_shots[p[0]] for p in plan]

        cand_fp = compute_video_fingerprint(
            ugc_format=chosen_format.value,
            hook_type=chosen_hook_type.value,
            durations=plan_durations,
            setting_en=setting_item["en_phrase"],
            camera_list=[s["camera"] for s in selected_shots],
            outfit=outfit,
            ending_shot_id=element_shots["cta"]["id"],
            vo_text=f"{chosen_format.value} {chosen_hook_type.value} {setting_item['id']} step_{step}",
            shot_ids=[s["id"] for s in selected_shots],
        )

        recent = (past_fingerprints or [])[-20:]
        max_sim = max((compute_fingerprint_similarity(cand_fp, old) for old in recent), default=0.0)
        # Ensure consecutive video never repeats the exact same ending gesture shot
        repeated_last_ending = bool(
            recent and recent[-1].get("ending_shot_id") == element_shots["cta"]["id"]
        )

        recipe = {
            "seed": step,
            "hash_seed": seed,
            "variation_step": step,
            "ugc_format": chosen_format,
            "hook_type": chosen_hook_type,
            "setting_id_label": setting_item["id_label"],
            "setting_en": setting_item["en_phrase"],
            "is_outdoor": bool(setting_item.get("outdoor")),
            "outfit_id": outfit,
            "lighting_en": light_cue,
            "shots": selected_shots,
            "element_shots": element_shots,
            "scene_plan": plan,
            "ending_shot_id": element_shots["cta"]["id"],
            "estimated_similarity": max_sim,
        }
        if max_sim < best_max_sim:
            best_max_sim = max_sim
            best_recipe = recipe

        if max_sim <= 0.65 and not repeated_last_ending:
            return recipe

    return best_recipe or recipe
