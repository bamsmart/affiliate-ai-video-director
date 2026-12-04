🌐 [English](README.md) | **Bahasa Indonesia** · 📖 **Dokumen:** [Panduan (ID)](docs/USER_GUIDE.id.md) | [User Guide (EN)](docs/USER_GUIDE.md) | [Flow Playbook](docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md) | [Sumber Kebijakan](docs/POLICY_SOURCES.md)

# Affiliate AI Video Director

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B%20(3.12%20disarankan)-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Studio%20UI-FF4B4B?logo=streamlit&logoColor=white)
![Google Flow](https://img.shields.io/badge/Google%20Flow-Prompt%20per%20Scene%20(%E2%89%A415s)-4285F4?logo=google&logoColor=white)
![Compliance](https://img.shields.io/badge/Policy%20Gate-TikTok%20Shop%20ID%20%26%20Shopee%20ID-00A86B)
![Tests](https://img.shields.io/badge/pytest-passing-brightgreen)

**Studio Perencana & Prompt Video Affiliate Aman Kebijakan** untuk **Shopee Video & TikTok Shop Indonesia** (`App → Google Flow → CapCut`), ditenagai sistem direktur tunggal [`affiliate-video-director-pro`](.agents/skills/affiliate-video-director-pro/SKILL.md).

Tanpa membebani server lokal untuk render video, aplikasi ini bertindak sebagai **AI Video Director, Scriptwriter, dan Gerbang Kepatuhan** — mengubah foto produk & spesifikasi toko menjadi naskah Bahasa Indonesia terverifikasi, **3 varian Hook A/B/C**, **QC Scorecard `0–100`**, serta prompt siap tempel untuk **Google Flow** (per scene ≤15 detik: Hook, Pain Point, Detail Produk, Solusi, Before-After, CTA) dan **CapCut**. **Berjalan di kuota gratis (*free tier*) secara default** (kuota gratis Gemini API / fallback OpenRouter `:free`, ditambah **Mode Demo Offline** tanpa API key).

---

## Untuk Siapa Aplikasi Ini?

- **Kreator Affiliate Pemula & Harian:** Ubah foto produk bersih + deskripsi etalase menjadi naskah aman kebijakan, prompt Google Flow, caption, dan *pinned comment* dalam waktu kurang dari 2 menit.
- **Penjual Kategori Sensitif (Skincare, Suplemen, Makanan, Pakaian, Ibu & Bayi):** Gunakan mode **Hybrid Real** (2–3 klip tangan/suara asli dari HP + *cutaway* AI) agar tetap otentik dan terhindar dari pembatasan AIGC maupun risiko komisi.
- **Tim & Operator Affiliate:** Pantau batas 7 hari *Content Posting Limit*, jaga keunikan naskah & shot lintas sesi, serta masukkan metrik konversi & komisi cair kembali ke generator.

---

## 🚀 Mulai dalam 3 Langkah (Bisa Dicoba Tanpa API Key)

1. **Buka aplikasi** di lokal (`streamlit run app.py`) atau Streamlit Community Cloud, lalu klik **`Coba mode demo gratis`** pada panel API Key teratas — atau tempel Gemini / OpenRouter API key gratis Anda.
2. **Upload 1 foto produk utuh berlatar bersih** (dan centang persetujuan izin wajah dewasa bila memakai foto avatar `@me`).
3. **Klik `Buat Prompt & Blueprint Siap Pakai`** → periksa tabel **Claim Ledger** & **Skor QC** → salin prompt ke [Google Flow](https://labs.google/fx/tools/flow).

> **Akses dari HP (`Mobile / HP`):** Buka URL Streamlit Cloud di Chrome/Safari HP, buka **Sidebar → Pengaturan aplikasi**, lalu pilih **`Mobile / HP (1-Kolom)`**.
> **Catatan Mode Demo Offline:** Berjalan 100% tanpa koneksi/kuota API menggunakan templat deterministik per kategori sehingga Anda dapat menguji seluruh alur UI, Claim Ledger, Auto-Splitter Grid, ekspor `.SRT`, dan Gerbang Kepatuhan sebelum memasang API key.

<details>
<summary><b>🎬 Lihat Contoh Output Nyata (Prompt per Scene + 3 Varian Hook)</b></summary>

**Scene 1 · Hook (6 detik, `New Scene`) — siap tempel di Google Flow:**
```text
Featuring @me Indonesian female presenter tilts @ProductAuthority a quarter turn in the first second catching window light and speaks straight to camera, product fully visible by the first second, set in a green Indonesian home courtyard lawn in golden afternoon daylight. Continuous 6-second 9:16 vertical medium close-up, steady handheld close-up with natural micro-movement. Bright diffused midday daylight, photorealistic UGC smartphone style. Audio: She says in natural casual Indonesian: Punya spek 5 persen, ini alasan LumiGlass Niacinamide 5 persen fungsional banget. Isolated dialogue with subtle natural outdoor breeze ambience only. Clean unbranded background, plain surfaces, blank screens.
```

**Scene 5 · Sebelum–Sesudah Rutinitas (7 detik) — kategori sensitif: kontras situasi, tangan + meja saja:**
```text
Featuring a single continuous clip where first half shows a crowded plain tabletop routine, second half shows a simplified tidy routine with only @ProductAuthority in frame, framed on natural adult Indonesian hands and the tabletop only, set in a green Indonesian home courtyard lawn in golden afternoon daylight. Continuous 7-second 9:16 vertical close-up, overhead top-down smartphone shot with a clean mid-clip cut. Bright diffused midday daylight, photorealistic UGC smartphone style. Audio: She says in natural casual Indonesian: Dulu rutinitasku banyak langkah, sekarang lebih ringkas dengan LumiGlass Niacinamide 5 persen. Isolated dialogue with subtle natural outdoor breeze ambience only. Clean unbranded background, plain surfaces, blank screens.
```

**3 Varian Hook Berbeda Tipe (Gunakan Body Sama untuk Uji A/B):**
- `specific_number` — Teks Layar: `Spek nyata 5%` · VO: *"Punya spek 5 persen, ini alasan LumiGlass Niacinamide fungsional banget."*
- `criteria_warning` — Teks Layar: `Cek ini sebelum beli!` · VO: *"Sebelum beli LumiGlass Niacinamide, wajib cek satu detail penting ini dulu."*
- `pain_mirror` — Teks Layar: `Sering ngalamin ini juga?` · VO: *"Sering kesel karena tekstur serum terlalu kental bikin sunscreen menggumpal?"*
</details>

---

## Kapabilitas Utama

| Fitur | Manfaat Utama | Rujukan |
| :--- | :--- | :--- |
| **Prompt per Scene (≤15 detik) Tanpa Pilihan Model** | Setiap video dipecah jadi scene terpisah (default **6 scene**: Hook · Pain Point · Detail Produk · Solusi · Before-After · CTA; opsi gabungan **4** atau **3 scene**). Tiap scene punya prompt siap tempel, durasi 3–15 detik dari panjang VO, dan langkah Google Flow (`New Scene`, `Save frame -> Start frame`, `First + Last Frame`, `Real Phone Clip`) — berlaku untuk model video apa pun di Flow. | [Flow Playbook](docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md) |
| **Compliance-by-Design Indonesia (Naskah + Visual + Identitas)** | Memeriksa naskah Indonesia **sekaligus** prompt visual Inggris terhadap aturan AIGC TikTok Shop ID (Okt 2026), Shopee Video ID, & BPOM No. 18/2024. Memblokir pembandingan merendahkan produk lain, *before-after* sensitif, efek wajah/tubuh AI, cerita krisis fiktif, persona dokter/nakes, dan anak `<18` tahun. **Mengunci tombol salin saat `BLOCKED`.** | [Sumber Kebijakan](docs/POLICY_SOURCES.md) |
| **Claim Ledger & Karantina Snippet Web** | Melacak sumber setiap spesifikasi (`label_foto`, `listing`, `catatan_user` = `VERIFIED`). Hasil pencarian web publik dikarantina (`verified=false`) agar tidak masuk ke VO tanpa verifikasi. | `src/knowledge_enricher.py` |
| **LLM 2 Tahap (`gemini-3.8-flash`) + Juri QC `0–100`** | Tahap 1 (`temp=0.2`) mengekstrak fakta & Claim Ledger; Tahap 2 (`temp=0.72`) merancang **3 tipe hook berbeda**; Tahap 3 menilai **7 area QC (`0–100`)**, menjaga tempo `<= 2,3 kata/detik`, dan menampilkan peringatan jujur bila jatuh ke model fallback `:free` kecil. | `src/qc_engine.py`, `src/llm_client.py` |
| **15 Taksonomi Kategori, 12 Format UGC & Mesin Variasi** | Menyesuaikan *framing* & aksi aman pada 15 kategori (mis. jatuh kain pada pakaian, wajib tangan dewasa pada mainan/bayi), 12 format UGC, dan `shot_library.yaml`. Riwayat lintas sesi dikunci memakai **hash SHA-256 gambar + URL + nama produk** (merotasi otomatis bila kemiripan `> 0,70`). | `src/taxonomy_and_formats.py` |
| **Pipeline Ingredient Bersih & Mode Hybrid Real** | Mengekspor multi-sudut produk sebagai **file referensi terpisah** (mencegah produk ganda di 1 frame), mendeteksi banner promo seller, memotong Storyboard Grid menjadi `.zip`, dan menyusun daftar rekam HP asli (**Hybrid Real**). | `src/image_prep.py` |
| **Perencana Posting Anti-Ban & Loop Komisi** | Memantau log unggahan 7 hari (peringatan sebelum batas `5 video non-interaktif / 7 hari` TikTok & anti-spam harian Shopee), impor CSV metrik (`70% exploit / 30% explore`), serta deteksi komisi Rp 0 pada video Full AI. | `src/posting_planner.py`, `src/performance_store.py` |

---

## Arsitektur Alur Kerja

```mermaid
flowchart TD
    IN["Upload Packshot Produk + Spesifikasi Toko + Gerbang Izin Wajah"] --> KEY{"Mode Koneksi?"}
    KEY -- "BYOK / .env" --> S1["Tahap 1 Analisis Faktual (gemini-3.8-flash, temp 0.2)<br/>Taksonomi 15 Kategori + Claim Ledger Verified"]
    KEY -- "Tanpa Key" --> DEMO["Mode Demo Offline<br/>Templat Deterministik per Kategori & Format"]
    S1 --> S2["Tahap 2 Direktur Kreatif (temp 0.72)<br/>12 Format UGC + 3 Varian Hook + Mesin Variasi"]
    DEMO --> COMP
    S2 --> COMP["Gerbang Kepatuhan & Juri QC 0-100<br/>Cek Naskah + Visual + Anak/Nakes/Izin Wajah"]
    COMP --> MODE{"Alur Produksi?"}
    MODE -- "Direct" --> FLOW["Google Flow per Scene<br/>6 scene (atau 4/3 gabungan), tiap scene maks 15d"]
    MODE -- "Pro Storyboard" --> GRID["Flow Image Grid -> Auto-Split Keyframes ZIP -> Frames to Video"]
    MODE -- "Hybrid Real" --> HYB["2-3 Klip HP Asli + AI Lifestyle Cutaway"]
    FLOW --> CAP["Finishing CapCut (1 Sumber Suara: Suara Asli / Suara Flow / edge-tts MP3+SRT)"]
    GRID --> CAP
    HYB --> CAP
    CAP --> PUB["Upload Aman (Toggle Konten AI + Pinned Spek + Log Posting 7 Hari & Komisi)"]
```

---

## Struktur Repositori

| Path | Peran |
| :--- | :--- |
| `app.py` | Antarmuka Streamlit Studio (Laptop 2-Kolom & HP 1-Kolom), `APP_PIN`, panel sesi BYOK, Claim Ledger, QC Scorecard, Auto-Splitter Grid, tab Posting & Performa |
| `config.yaml` | Model LLM perencana (`gemini-3.8-flash`, preset OpenRouter), suara TTS, dan path |
| `src/` | Modul inti: `schemas.py`, `config.py`, `compliance.py`, `knowledge_enricher.py`, `taxonomy_and_formats.py`, `shot_library.yaml`, `blueprint_engine.py`, `prompts.py`, `llm_client.py`, `qc_engine.py`, `image_prep.py`, `history_store.py`, `posting_planner.py`, `performance_store.py`, `service.py`, `exporter.py`, `voiceover.py`, `srt_export.py`, `talent_store.py` |
| `docs/` | [USER_GUIDE.id.md](docs/USER_GUIDE.id.md), [USER_GUIDE.md](docs/USER_GUIDE.md), [GOOGLE_FLOW_PROMPT_PLAYBOOK.md](docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md), [POLICY_SOURCES.md](docs/POLICY_SOURCES.md), serta dokumen audit di `docs/tasks/` |
| `.agents/skills/` | Definisi skill agen AI (konvensi `SKILL.md` untuk pengembangan berbantuan AI; opsional saat runtime). [`affiliate-video-director-pro`](.agents/skills/affiliate-video-director-pro/SKILL.md) menjadi rujukan tunggal |
| `scripts/` | Utilitas `copy_secrets_for_cloud.py` untuk menyalin `.env` menjadi format TOML Streamlit Cloud |
| `tests/` | Suite pengujian otomatis `pytest` (unit, UI `AppTest`, kepatuhan, dan *golden set* regresi 10 produk) |

---

## Prasyarat & Instalasi Cepat

### Prasyarat
- **Python `3.11+`** (`3.12` disarankan sesuai `.python-version`) dan `pip` terbaru.
- **Akun Google** untuk mengakses [Google Flow](https://labs.google/fx/tools/flow).
- **API Key (Opsional untuk mencoba):** [Google AI Studio (Gemini)](https://aistudio.google.com/apikey) dan/atau [OpenRouter](https://openrouter.ai/keys) — atau gunakan **Mode Demo Offline** tanpa API key.

> ⚠️ **KEAMANAN API KEY & PRIVASI — WAJIB BACA**
> - **JANGAN PERNAH** melakukan *commit* file `.env`, `.streamlit/secrets.toml`, atau API key asli ke Git.
> - **Mode BYOK Sesi Browser:** Key yang ditempel di halaman web hanya hidup di memori `st.session_state` dan **otomatis terhapus saat tab ditutup/di-refresh** (*by design* demi keamanan).
> - **Catatan Privasi:** Pada mode AI aktif, foto produk dikirim terenkripsi ke API provider pilihan Anda (Google Gemini / OpenRouter) untuk dianalisis. Foto avatar (`profile/avatar_photo.jpg`) disimpan lokal untuk diunduh ke Google Flow dan dapat dihapus kapan saja lewat tombol **`Hapus foto avatar`**.
> - **Peringatan Clipboard:** `scripts/copy_secrets_for_cloud.py` menyalin *secrets* ke *clipboard* — segera tempel ke Streamlit Cloud Secrets lalu bersihkan *clipboard* Anda.

### 1. Menjalankan di Lokal (macOS / Linux / Windows)

```bash
# 1. Buat & aktifkan virtual environment
python3 -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows (PowerShell / CMD)

# 2. Pasang dependensi & test runner
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e ".[dev]"

# 3. Verifikasi instalasi dengan pytest
pytest -q

# 4. Jalankan aplikasi
cp .env.example .env               # Opsional: isi GEMINI_API_KEY / OPENROUTER_API_KEY
streamlit run app.py
```

**Cara Reset Riwayat & Preset Lokal:** Hapus `projects/hook_history.json`, `projects/video_fingerprints.json`, `profile/talent_presets.json`, atau `profile/avatar_photo.jpg` (atau klik **`Mulai produk baru`** / **`Hapus foto avatar`** di aplikasi).

### 2. Deploy ke Streamlit Community Cloud

1. Push repositori ke GitHub (`.gitignore` sudah memblokir `.env`, `.streamlit/secrets.toml`, `profile/`, dan `projects/`).
2. Buka [share.streamlit.io](https://share.streamlit.io) → pilih `app.py` pada branch `main` (Python `3.12`).
3. **Demo Publik BYOK:** Kosongkan **Settings → Secrets** agar pengunjung memakai key sesi mereka sendiri atau Mode Demo Offline.
4. **Pemakaian Pribadi:** Isi key Anda beserta `APP_PIN` di **Settings → Secrets**:
   ```toml
   GEMINI_API_KEY = "isi-gemini-key-anda"
   GEMINI_MODEL = "gemini-3.8-flash"
   OPENROUTER_API_KEY = "isi-openrouter-key-anda"
   APP_PIN = "isi-pin-6-digit"
   ```

---

## 🔒 Versi PUBLIC vs Versi PRIVATE (Finalisasi Claude)

| | Versi PUBLIC | Versi PRIVATE (default) |
|---|---|---|
| Cara aktif | Matikan toggle **Versi PRIVATE** di atas halaman, atau kunci dengan `APP_MODE=public` | Otomatis aktif (toggle menyala) |
| Prompt per scene | Dari Gemini / OpenRouter, ditampilkan apa adanya | Prompt Gemini + tombol **Finalisasi dengan Claude** |
| Biaya | API key Gemini/OpenRouter | Tambahan: kuota langganan Claude Pro/Max Anda |
| Boleh di-deploy / dibagikan | Ya | **Tidak.** Hanya untuk laptop sendiri |

Di atas halaman ada toggle **Versi PRIVATE (Finalisasi dengan Claude)** dan banner yang menunjukkan versi aktif. Kalau `APP_MODE=public` diisi (wajib di Streamlit Cloud), aplikasi dikunci ke PUBLIC dan toggle-nya disembunyikan.

**Setup versi PRIVATE (sekali saja):**
1. Install Claude Code: `npm install -g @anthropic-ai/claude-code`.
2. Ketik `claude` di terminal, lalu login dengan akun Claude Anda (Pro/Max).
3. Pastikan `APP_MODE` di `.env` kosong (bukan `public`), lalu jalankan `streamlit run app.py`.
4. Setelah prompt Gemini jadi, klik **Finalisasi dengan Claude**.
5. Pilih **Sumber suara VO**: *Suara AI di dalam prompt* (VO ikut di-generate Google Flow) atau *Rekam suara sendiri* (prompt hanya berisi ambience, naskah VO untuk direkam ditampilkan per scene). TikTok Shop Amerika sudah melarang suara AI di video belanja, jadi cek aturan Indonesia terbaru sebelum produksi besar.

Cara kerjanya: aplikasi menjalankan `claude -p --output-format json` di laptop Anda dengan skill `src/skills/flow_prompt_enhancer.md`. Hasilnya dicek otomatis (budget kata VO, durasi valid per model, tag `@ProductAuthority`, VO sama persis di dalam prompt). Kalau ada yang gagal, Claude diminta memperbaiki sekali lagi. Hasil final disimpan ke `projects/<project>/flow_prompts_claude.md` dan `.json`.

Model default untuk finalisasi adalah **Claude Opus 5.5** (`claude-opus-5-5`), ditambah referensi `category-playbook`, `veo-flow-production`, dan `policy-antiban` dari skill director. Ganti lewat `CLAUDE_MODEL` di `.env` (misalnya `sonnet`) kalau paketmu belum mendukung Opus di Claude Code.

Catatan: variabel `ANTHROPIC_API_KEY` sengaja tidak diteruskan ke Claude Code, jadi pemakaiannya selalu memotong kuota langganan, bukan saldo API. Kalau Claude Code belum terinstal, belum login, atau kuota habis, aplikasi menampilkan alasannya dan prompt Gemini tetap bisa dipakai.

## FAQ, Troubleshooting & Glosarium Singkat

- **Error HTTP `429` / `404` pada Gemini:** Router otomatis beralih ke model cadangan (`gemini-3.6-flash`, `gemini-3.1-flash-lite`) atau OpenRouter, serta menampilkan *badge* peringatan bila jatuh ke model `:free` kecil.
- **Kotak prompt terkunci (`BLOCKED`):** Ditemukan pelanggaran keras (mis. klaim menyembuhkan, merendahkan merek lain, atau izin wajah avatar belum dicentang). Klik **`Perbaiki klaim & visual otomatis`** atau centang izin wajah.
- **Kenapa dipecah per scene?** Google Flow membatasi satu kali generate maksimal 15 detik, jadi cerita Hook → Pain → Detail → Solusi → Before-After → CTA dibuat scene demi scene dengan ingredient yang sama lalu disusun di CapCut. Bila durasi persis tidak tersedia di Flow, pakai yang terdekat lalu potong di CapCut.
- **Gagal membuat MP3 `edge-tts` saat offline:** `edge-tts` membutuhkan koneksi internet; file subtitle `.SRT` tetap dibuat secara lokal.

**Glosarium Singkat:** **`@ProductAuthority`** = foto produk utuh berlatar bersih pengunci bentuk di Flow · **`@me`** = tag wajah avatar dewasa berizin di Flow · **Hybrid Real** = gabungan 2–3 klip HP asli + *cutaway* AI · **Claim Ledger** = tabel verifikasi sumber klaim sebelum masuk naskah · **BYOK** = *Bring Your Own Key* di memori sesi browser.

---

## ⚖️ Disclaimer, Kepatuhan & Kredit

- **Tanggung Jawab Hukum:** Aplikasi ini adalah **alat bantu** perencanaan dan penyaringan kepatuhan, bukan pengganti tinjauan hukum atau jaminan lolos moderasi. Pengguna tetap **100% bertanggung jawab** atas kebenaran klaim produk (BPOM, Halal, SNI, ukuran), izin wajah, serta kewajiban menyalakan toggle **"Konten Dihasilkan AI" / "AI-generated content"** di Shopee Video & TikTok Shop.
- **Biaya API & Kredit:** Berjalan di kuota gratis (*free tier*) secara default; pemakaian di atas kuota gratis mengikuti tarif resmi penyedia API/Google Flow masing-masing.
- **Kredit Ekosistem:** Dibangun menggunakan [Streamlit](https://streamlit.io), [Pydantic](https://docs.pydantic.dev), [Google Gemini](https://ai.google.dev) & [Google Flow](https://labs.google/fx/tools/flow), [OpenRouter](https://openrouter.ai), dan [edge-tts](https://github.com/rany2/edge-tts).

Jika repositori ini membantu alur produksi konten Anda, jangan lupa berikan **⭐ Star** di GitHub!

🌐 [English](README.md) | **Bahasa Indonesia**
