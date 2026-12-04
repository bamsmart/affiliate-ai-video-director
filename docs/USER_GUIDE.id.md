🌐 [English](USER_GUIDE.md) | **Bahasa Indonesia** · 🏠 [Kembali ke README](../README.id.md)

# Panduan Operasional — Affiliate AI Video Director Studio

Selamat datang di **Affiliate AI Video Director** — studio produksi video affiliate **Shopee Video & TikTok Shop Indonesia** berbasis skill resmi **[affiliate-video-director-pro](../.agents/skills/affiliate-video-director-pro/SKILL.md)** (`App → Google Flow → CapCut`).

---

## Prasyarat Produksi

1. **Foto Produk Utuh & Bersih (`@ProductAuthority`)** — alas/kaki produk terlihat utuh, bebas watermark atau banner promo seller.
2. **Persetujuan Wajah Avatar (`>=18` Tahun)** — bila memakai wajah Avatar, wajib wajah sendiri atau berizin tertulis dan bukan persona dokter/tenaga kesehatan (BPOM 18/2024). Untuk kategori sensitif, gunakan mode **Hybrid Real** (rekam 2–3 klip HP asli + AI cutaway).
3. **Akun Google Flow** (`https://labs.google/fx/tools/flow`) — mendukung **Gemini Omni Flash 1.2** (3–15 detik) dan **Veo 3.1** (4/6/8 detik).
4. **API Key AI** (`gemini-3.8-flash` utama + OpenRouter cadangan).

---

## 1. Menjalankan Aplikasi

```bash
.venv/bin/streamlit run app.py
```

Konfigurasi **Streamlit Cloud Secrets** opsional:
```toml
GEMINI_API_KEY = "AIzaSy..."
GEMINI_MODEL = "gemini-3.8-flash"
OPENROUTER_API_KEY = "sk-or-v1-..."
APP_PIN = "123456"
```

---

## 2. SOP Produksi 3 Tahap (Safe → True → Watchable → Sells)

### Tahap 1: Input Produk, Gerbang Identitas & Opsi Direktur
1. Unggah 1 foto produk bersih (atau beberapa sudut yang otomatis diekspor sebagai **file referensi terpisah** agar AI tidak menggandakan produk di dalam satu frame).
2. Isi **Nama Produk** dan tempel **Deskripsi/Spesifikasi Toko** untuk mengisi **Claim Ledger (`VERIFIED`)**.
3. Buka **Opsi Direktur** bila ingin mengatur:
   - **Model Google Flow:** `Gemini Omni Flash 1.2` (klip bicara 10–15 detik) atau `Veo 3.1 Fast/Quality` (Ingredients 8 detik + `First + Last Frame` 4/6/8 detik).
   - **Tujuan & 12 Format UGC:** *Problem→Solution, 3 Alasan Beli, Bedah Detail, Kenapa Harus Pakai, Tutorial, Mitos vs Fakta, Balas Komentar, POV, First Impression, ASMR Detail, Day-in-My-Life, Ide Kado*.
   - **Strategi 1 Sumber Suara:** Dialog langsung di Flow (`says:`), `Flow Character Voice`, `@Voice Reference`, **Suara Asli HP** (direkomendasikan), atau `TTS CapCut`.
   - **Data Promo Nyata:** Harga promo, voucher, batas promo, rating, terjual, atau kebijakan retur toko.

### Tahap 2: Cek Claim Ledger, Skor QC & Eksekusi di Google Flow
1. Periksa **Skor QC (`0–100`)**, **Estimasi Kredit Flow (`720p` vs draft `360p`)**, tabel **Claim Ledger**, serta **3 Varian Hook A/B/C**. *(Bila status kepatuhan `BLOCKED`, kotak prompt otomatis dikunci sampai diperbaiki.)*
2. Unduh `ProductAuthority.jpg` (serta ZIP sudut tambahan bila mengunggah multi-sudut).
3. Di **Google Flow**, pilih model sesuai rencana (`Omni Flash 1.2` untuk 10–15 detik sekali jalan, atau `Veo 3.1` 8 detik lalu sambung dengan **`Save frame -> Start frame`** di **Scenebuilder**). Buat draft di **360p** lebih dulu untuk menghemat kredit, lalu *upscale* klip pemenang ke **720p**.

### Tahap 3: Finishing CapCut, Perencana Posting & Loop Performa
1. Gunakan hanya **1 sumber suara**, letakkan teks hook di *safe-zone* atas-tengah, turunkan BGM ke `-22dB`, dan tempel **Pinned Comment** spek terverifikasi.
2. Pada tab **Posting Anti-Ban**, centang aktivasi toggle resmi **"Konten Dihasilkan AI"** (Shopee) / **"AI-generated content"** (TikTok) dan pantau kuota 7 hari agar video non-interaktif TikTok tidak menyentuh batas `5 video / 7 hari`.
3. Catat atau impor CSV metrik tayang, retensi 3 detik, klik keranjang, order, dan **komisi cair** di tab **Performa & Komisi** agar generator otomatis memprioritaskan kombinasi pemenang (70% *exploit* / 30% *explore*).
