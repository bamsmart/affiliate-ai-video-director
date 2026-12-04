🌐 [English](README.md) | **Bahasa Indonesia** · 📖 **Dokumen:** [Panduan (ID)](docs/USER_GUIDE.id.md) | [User Guide (EN)](docs/USER_GUIDE.md) | [Flow Playbook](docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md) | [Sumber Kebijakan](docs/POLICY_SOURCES.md)

# Affiliate AI Video Director

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B%20(3.12%20disarankan)-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Studio%20UI-FF4B4B?logo=streamlit&logoColor=white)
![Google Flow](https://img.shields.io/badge/Google%20Flow-Omni%201.2%20%2B%20Veo%203.1-4285F4?logo=google&logoColor=white)
![Compliance](https://img.shields.io/badge/Policy%20Gate-TikTok%20Shop%20ID%20%26%20Shopee%20ID-00A86B)
![Tests](https://img.shields.io/badge/pytest-passing-brightgreen)

**Studio Perencana & Prompt Video Affiliate Aman Kebijakan** untuk **Shopee Video & TikTok Shop Indonesia** (`App → Google Flow → CapCut`), ditenagai sistem direktur tunggal [`affiliate-video-director-pro`](.agents/skills/affiliate-video-director-pro/SKILL.md).

Tanpa membebani server lokal untuk render video, aplikasi ini bertindak sebagai **AI Video Director, Scriptwriter, dan Gerbang Kepatuhan** — mengubah foto produk & spesifikasi toko menjadi naskah Bahasa Indonesia terverifikasi, **3 varian Hook A/B/C**, **QC Scorecard `0–100`**, serta prompt siap tempel untuk **Google Flow** (**Gemini Omni Flash 1.2** & **Veo 3.1**) dan **CapCut**. **Berjalan di kuota gratis (*free tier*) secara default** (kuota gratis Gemini API / fallback OpenRouter `:free`, ditambah **Mode Demo Offline** tanpa API key).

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
<summary><b>🎬 Lihat Contoh Output Nyata (Prompt Omni Flash 1.2 + 3 Varian Hook)</b></summary>

**Prompt Siap Tempel Google Flow (`Gemini Omni Flash 1.2`, 15 dtk, Frasa Positif Resmi Google):**
```text
Featuring @me Indonesian female presenter presents @ProductAuthority clearly in the first second facing camera (0-3s), holds the bottle near shoulder height and tilts it gently so soft morning light highlights the authentic label while speaking naturally (3-9s), and finishes with a genuine closing nod while holding it steady in crisp center focus, set in a warm wooden Indonesian bedroom vanity table beside morning window light. Continuous 15-second 9:16 vertical medium close-up with smooth continuous single-take pacing, handheld smartphone shot with subtle natural sway. Soft morning window daylight, photorealistic UGC smartphone style. Audio: She says in natural casual Indonesian: Sebelum beli serum harian, wajib cek satu detail penting ini dulu. Di LumiGlass Niacinamide, label kemasan Niacinamide 5 persen dan Ceramide NP bikin pemakaian pagi terasa ringkas. Detail ukurannya aku taruh di komentar, produknya di Keranjang Oranye. Isolated dialogue with subtle natural indoor room ambience only. Clean unbranded background, plain surfaces, blank screens.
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
| **Profil Model Google Flow & Estimator Kredit** | Mendukung **Gemini Omni Flash 1.2** (`3–15` detik klip bicara, maks 7 referensi, *Characters*) dan **Veo 3.1 Fast/Quality** (Ingredients `8` detik, `First + Last Frame` `4/6/8` detik, rantai `Save frame -> Start frame` di Scenebuilder), lengkap dengan estimasi kredit `720p` vs draft `360p`. | [Flow Playbook](docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md) |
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
    MODE -- "Direct / Omni 1.2" --> FLOW["Render Google Flow<br/>Omni 1.2 (3-15d) atau Veo 3.1 (8d + Scenebuilder)"]
    MODE -- "Pro Storyboard" --> GRID["Nano Banana Grid -> Auto-Split Keyframes ZIP -> Frames to Video"]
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
| `config.yaml` | Model LLM perencana (`gemini-3.8-flash`, preset OpenRouter), matriks kapabilitas & tarif kredit Google Flow (`omni_1_2`, `veo_3_1_*`), suara TTS, dan path |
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

## FAQ, Troubleshooting & Glosarium Singkat

- **Error HTTP `429` / `404` pada Gemini:** Router otomatis beralih ke model cadangan (`gemini-3.6-flash`, `gemini-3.1-flash-lite`) atau OpenRouter, serta menampilkan *badge* peringatan bila jatuh ke model `:free` kecil.
- **Kotak prompt terkunci (`BLOCKED`):** Ditemukan pelanggaran keras (mis. klaim menyembuhkan, merendahkan merek lain, atau izin wajah avatar belum dicentang). Klik **`Perbaiki klaim & visual otomatis`** atau centang izin wajah.
- **Bedanya mode `15s`, `10s`, dan `8s`:** Klip tunggal `15s` (`~60` kredit di 720p) dan `10s` (`~30` kredit, ramah akun gratis) berjalan di **Gemini Omni Flash 1.2**. Untuk **Veo 3.1**, klip *Ingredients* dibatasi `8s` — sambung klip berikutnya memakai `Save frame -> Start frame` di **Scenebuilder**.
- **Gagal membuat MP3 `edge-tts` saat offline:** `edge-tts` membutuhkan koneksi internet; file subtitle `.SRT` tetap dibuat secara lokal.

**Glosarium Singkat:** **`@ProductAuthority`** = foto produk utuh berlatar bersih pengunci bentuk di Flow · **`@me`** = tag wajah avatar dewasa berizin di Flow · **Gemini Omni Flash 1.2** = model Flow `3–15` detik multi-referensi · **Veo 3.1** = model Flow `4/6/8` detik pendukung transisi `First + Last Frame` · **Nano Banana** = model gambar Flow untuk packshot bersih & grid storyboard · **Hybrid Real** = gabungan 2–3 klip HP asli + *cutaway* AI · **Claim Ledger** = tabel verifikasi sumber klaim sebelum masuk naskah · **BYOK** = *Bring Your Own Key* di memori sesi browser.

---

## ⚖️ Disclaimer, Kepatuhan & Kredit

- **Tanggung Jawab Hukum:** Aplikasi ini adalah **alat bantu** perencanaan dan penyaringan kepatuhan, bukan pengganti tinjauan hukum atau jaminan lolos moderasi. Pengguna tetap **100% bertanggung jawab** atas kebenaran klaim produk (BPOM, Halal, SNI, ukuran), izin wajah, serta kewajiban menyalakan toggle **"Konten Dihasilkan AI" / "AI-generated content"** di Shopee Video & TikTok Shop.
- **Biaya API & Kredit:** Berjalan di kuota gratis (*free tier*) secara default; pemakaian di atas kuota gratis mengikuti tarif resmi penyedia API/Google Flow masing-masing.
- **Kredit Ekosistem:** Dibangun menggunakan [Streamlit](https://streamlit.io), [Pydantic](https://docs.pydantic.dev), [Google Gemini](https://ai.google.dev) & [Google Flow](https://labs.google/fx/tools/flow), [OpenRouter](https://openrouter.ai), dan [edge-tts](https://github.com/rany2/edge-tts).

Jika repositori ini membantu alur produksi konten Anda, jangan lupa berikan **⭐ Star** di GitHub!

🌐 [English](README.md) | **Bahasa Indonesia**
