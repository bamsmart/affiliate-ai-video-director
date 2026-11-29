🌐 [English](README.md) | **Bahasa Indonesia** · 📖 **Panduan:** [User Guide (EN)](docs/USER_GUIDE.md) | [Panduan Pengguna (ID)](docs/USER_GUIDE.id.md)

# Affiliate AI Video Director

**Studio `1× Copy-Paste` Berkelas Komersial (Laptop-First & Cloud-Mobile)** untuk alur kerja produksi video affiliate **Hybrid (`App → Google Flow → CapCut`)** pada Shopee Video & TikTok Shop Indonesia.

Aplikasi ini tidak membuang *resource* untuk render video di backend. Sebagai gantinya, sistem bertugas sebagai **Senior AI Video Director, UGC Creator & Scriptwriter Specialist** — menghasilkan **1 kotak prompt siap tempel (`1× Copy-Paste`)** dengan wajah **Avatar `@me`**, kunci produk **`@ProductAuthority`**, dan **suara Bahasa Indonesia natural yang menjelaskan produk**, lengkap dengan alur narasi emosional serta **Mode Pro opsional** (`Storyboard Grid`, `Auto-Splitter ZIP`, `Start-to-End Frame`, MP3 & `.SRT` CapCut).

> 📖 **Butuh panduan operasional harian langkah demi langkah untuk Laptop & HP?** Baca [Panduan Pengguna Komersial (Bahasa Indonesia)](docs/USER_GUIDE.id.md) atau [Commercial User Guide (English)](docs/USER_GUIDE.md).

---

## Fitur & Keunggulan Utama

1. **Studio `1× Copy-Paste` Anti-Bingung (Default `15 Detik Utuh` + Avatar & Suara Indonesia)**
   - Upload foto produk (1–4 sudut) + upload **Foto Avatar Anda 1 kali saja** (`profile/avatar_photo.jpg` otomatis tersimpan persisten).
   - Tersedia pilihan cepat **`15 detik utuh` (*default*)** dan **`8 detik`**: mode `15s` menggabungkan naskah adegan 1–3 (*Hook → Solusi Produk → Before vs After + CTA*) mengikuti **rumus resmi 6 bagian Google Flow (Veo 3.1)** (`[Subjek & Aksi Spesifik] + [Lingkungan/Latar] + [Kamera & Sudut] + [Pencahayaan & Gaya Visual] + [Kalimat Audio: terpisah]`) dengan normalisasi satuan lisan (`150kg` → `150 kg`, `5%` → `5 persen`) dan `"no looping"`.
   - Dilengkapi indikator langsung **Pacing VO 15s** (jumlah kata & perkiraan detik), lipatan **`Edit cepat naskah suara (0 kuota AI)`** untuk revisi instan tanpa buang kuota API, tombol **`Buka Google Flow`**, pemulihan gambar saat membuka Riwayat, dan audio gratis **`edge-tts`** mode **`Otomatis sesuai Avatar`** (`ArdiNeural` / `GadisNeural` + durasi MP3 aktual).
2. **Storyboard Narasi Emosional Bernilai Tambah (`ugc-director-prompt-studio`)**
   - Mengungguli affiliator biasa (yang cuma membaca judul produk) dengan alur konversi terstruktur di `COMMERCIAL_DIRECTOR_SYSTEM_PROMPT` & `.agents/skills/ugc-director-prompt-studio/`:
     **Sentuh Emosi & Painful Nyata → Apa yang Di-Solve (Solusi & Bukti Bahan) → Kontras Before vs After yang Aman → Objection Killer → CTA Platform**.
3. **Kunci Anti-Halu Minimalis & Blocking Pintar per Kategori (`@ProductAuthority` + `@me`)**
   - `src/blueprint_engine.py` menyesuaikan framing & gestur aman per kategori (kursi/furnitur/tas memakai **`medium shot`** + duduk/tepuk sisi penyangga; skincare & tumbler/gadget memakai **`medium close-up`** + genggaman/tilt cahaya), menyinkronkan *ambience* latar (`outdoor breeze` vs `indoor room`), memangkas pengulangan kalimat (`_dedupe_vo_sentences()`), serta membuang kata kerja pemicu halu (`walks toward`, `folding`/`unfolding`, deskripsi warna/part).
4. **Mode Pro Opsional (`Visual Storyboard Grid`, `Auto-Splitter ZIP`, `Start-to-End Frame`, `Cropper`)**
   - Tersimpan rapi di lipatan tertutup **Alat tambahan → Mode Pro** agar pemula tetap fokus, sementara pengguna lanjutan bisa menyalin prompt **Contact Sheet Grid (`2x2` / `3x2` / `3x3`)**, memotong gambar Grid otomatis menjadi `keyframe_1..N.jpg` + ZIP (`split_storyboard_grid()` & `build_frames_zip()`), atau mengatur ulang *slider crop* screenshot HP.
5. **Efisiensi Nol Biaya Tambahan & Hybrid AI Routing (`Gemini → OpenRouter Gratis → Demo Offline`)**
   - `src/prompts.py` & `src/service.py` memadatkan schema JSON (~35% hemat token) dan membersihkan/mengecilkan gambar Vision LLM (`896px`) tanpa mengurangi resolusi tajam `ProductAuthority.jpg` (`1440px`), diperkaya `src/knowledge_enricher.py` (`JSON-LD`, proteksi SSRF, batas 3 *redirect*, batas 512 KB).
   - Memprioritaskan **Google Gemini API** (`gemini-2.5-flash` → `gemini-2.5-flash-lite` → `gemini-2.5-pro`) dengan failover cepat (`OpenRouterClient._is_fail_fast_error()` pada error `429`/`404`) ke model `:free` **OpenRouter**, plus **Mode Demo Offline** tanpa API key.
6. **Tampilan Ganda Laptop (`2-Kolom`) / HP (`1-Kolom`), Web BYOK Open-Source & Auto-Sanitize**
   - Siap dibagikan ke publik/LinkedIn sebagai aplikasi *open-source*: panel **BYOK (*Bring Your Own Key*) di halaman utama** memungkinkan tiap pengunjung menempelkan **Gemini** / **OpenRouter API key** gratis mereka sendiri hanya di memori sesi browser (tidak pernah disimpan ke `.env`/GitHub) atau langsung mencoba **Mode Demo Gratis** dalam 1 klik.
   - Fitur **Auto-Sanitize (`src/compliance.py` + `src/service.py`)** otomatis memperhalus klaim berisiko `BLOCKED` (*klaim medis, `auto kurus`, `bebas jerawat total`, `chat wa`/`dm ig`, harga palsu*) sekaligus menyusun ulang prompt suara ke status `SAFE`; dilengkapi gerbang **`APP_PIN`** (*constant-time* `hmac.compare_digest`), batas unggahan (`4` gambar / `10 MB`), dan `redact_secrets`.

---

## Arsitektur Alur Kerja

```mermaid
flowchart TD
    IN["Input 1 Langkah (Foto Produk + Foto Avatar Tersimpan + Opsional Pengaturan Tambahan)"]
    --> ENR["Product Knowledge Enricher (JSON-LD + SSRF Guard + Spek Toko + Riset Web)"]

    ENR --> LLM["Hybrid LLM Router (Gemini Utama -> Fallback OpenRouter :free -> Demo Offline)"]

    LLM --> ENG["Blueprint Engine (Narasi Emosional + Prompt Suara 15d Utuh / 8d + Kunci Anti-Halu + Audit Kepatuhan)"]

    ENG --> FLOW["Google Flow 9:16 (1x Copy-Paste + Upload Produk & Avatar -> Video 15s) atau Mode Pro Grid Auto-Split"]
    FLOW --> CAP["Upload & Finishing (Opsional MP3/SRT CapCut + Caption + Pinned Comment FAQ + Label Konten AI)"]
```

---

## Struktur Repositori

| Path | Peran |
| :--- | :--- |
| `app.py` | Antarmuka Studio `1× Copy-Paste` (Laptop 2-Kolom & Mobile 1-Kolom), pemilih klip `15s`/`8s`, `APP_PIN`, & lipatan Mode Pro |
| `config.yaml` | Daftar endpoint & prioritas model Gemini, OpenRouter (`free_router`, `budget_pro`), suara TTS, dan path |
| `requirements.txt` | Dependensi runtime ringan untuk Streamlit Community Cloud |
| `pyproject.toml` | Konfigurasi `pytest` dan optional `[project.optional-dependencies].dev` |
| `.python-version` | Target Python `3.12` untuk Streamlit Community Cloud |
| `.env.example` | Template variabel environment lokal (`GEMINI_API_KEY`, `GEMINI_MODEL`, `OPENROUTER_API_KEY`, `APP_PIN`) |
| `.streamlit/config.toml` | Tema light/dark bawaan (aksen Shopee Coral, tanpa CSS hack) |
| `.streamlit/secrets.toml.example` | Template TOML siap tempel ke **Streamlit Cloud → Settings → Secrets** |
| `scripts/copy_secrets_for_cloud.py` | Utilitas CLI Mac untuk menyalin `.env` lokal ke clipboard sebagai TOML Cloud Secrets |
| `docs/USER_GUIDE.md` | Commercial Operations Playbook (**English**) |
| `docs/USER_GUIDE.id.md` | Panduan Operasional Komersial (**Bahasa Indonesia**) |
| `docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md` | Playbook Terpadu `15s` Suara & Avatar + Storyboard Narasi/Visual + Formula Anti-Halu |
| `.agents/skills/affiliate-ai-video-director/SKILL.md` | Skill agen **Affiliate AI Video Director** (Veo 3.1 anti-halu & 3 Peran Ingredients) |
| `.agents/skills/ugc-director-prompt-studio/SKILL.md` | Skill agen **Senior AI Video Director, UGC Creator & Scriptwriter Specialist** (+ `references/` kerangka narasi, templat, QC) |
| `src/schemas.py` | Skema Pydantic v2 (`WorkflowMode`, `TalentSavedProfile`, `ProductKnowledgeBrief`, `FlowSetup`, `FlowScene`, `BlueprintResponse`) |
| `src/prompts.py` | System prompt terpadu (Narasi Emosional + Anti-Halu), pemecah tag `@me`, & *Offline Demo builder* |
| `src/blueprint_engine.py` | Normalisasi anti-halu, `compose_talking_voice_flow_prompt()`, `compose_full_15s_flow_prompt()`, & normalizer grid Storyboard |
| `src/knowledge_enricher.py` | Ekstraksi URL & JSON-LD dengan proteksi SSRF, batas redirect & 512 KB, plus riset web |
| `src/llm_client.py` | Klien `GeminiClient`, `OpenRouterClient`, dan `HybridLLMRouter` dengan JSON healing |
| `src/service.py` | Orkestrasi pembuatan blueprint, *regenerate hook*, dan penyimpanan artefak |
| `src/compliance.py` | Auditor risiko klaim platform, perbaikan 1-klik, dan normalizer CTA/hashtag |
| `src/image_prep.py` | Cropper screenshot aman, `build_product_turnaround_sheet()` multi-sudut, + `split_storyboard_grid()` & `build_frames_zip()` |
| `src/srt_export.py` | Pembuat file subtitle `.SRT` siap impor ke CapCut |
| `src/voiceover.py` | Pembuat audio VO MP3 + subtitle `.SRT` sinkron per kata via `edge-tts` |
| `src/exporter.py` | Eksportir `blueprint.json`, `blueprint.md`, dan `capcut_subtitles.srt` |
| `src/history_store.py` | Penyimpan riwayat hook lintas sesi (`hook_history.json`) dan pemuat proyek tersimpan |
| `src/talent_store.py` | Penyimpan preset karakter (`talent_presets.json`) & foto Avatar persisten (`avatar_photo.jpg`) |
| `src/config.py` | Loader `.env` + `st.secrets` (aman huruf besar/kecil & TOML bersarang) serta `redact_secrets` |
| `tests/test_*.py` | 6 suite pengujian otomatis (`pytest`: `40 passed`) untuk UI `AppTest`, panel BYOK web, rumus 6 bagian Google Flow, blocking kategori & fitur, durasi fleksibel per-beat, edit VO 0-token, auto-sanitize, fail-fast OpenRouter, & compliance |

---

## Cara Memulai Cepat

### 1. Menjalankan di Lokal

```bash
cd path/to/video_affliate_generator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Opsional: isi GEMINI_API_KEY / OPENROUTER_API_KEY di .env, atau tempel langsung di halaman web
streamlit run app.py
```

### 2. Deploy Gratis ke Streamlit Community Cloud (Publik Open-Source / LinkedIn atau Pribadi)

1. Push repositori ini ke **GitHub** (Repo **Public** jika ingin dibagikan ke LinkedIn sebagai *open-source*, atau **Private** untuk pakai sendiri — `.gitignore` otomatis memblokir `.env`, `.streamlit/secrets.toml`, `profile/`, dan `projects/`).
2. Buka [share.streamlit.io](https://share.streamlit.io) → **Create app** → pilih repo Anda, branch `main`, main file `app.py`, dan Python `3.12`.
3. **Mode Open-Source Publik (LinkedIn Demo):** Biarkan **Secrets kosong** agar kuota pribadi Anda aman — setiap pengunjung cukup menempel **Gemini / OpenRouter API key gratis** mereka di panel BYOK halaman utama (hanya tersimpan di sesi browser) atau klik **Coba mode demo gratis**.
4. *(Opsional Mode Pribadi)* Jika dipakai sendiri, isi **Settings → Secrets** dengan key Anda + `APP_PIN`:

```toml
# Opsional hanya untuk hosting pribadi (biarkan kosong untuk demo publik BYOK):
GEMINI_API_KEY = "AIzaSy..."
GEMINI_MODEL = "gemini-2.5-flash"
OPENROUTER_API_KEY = "sk-or-v1-..."
APP_PIN = "123456"
```

---

## Pengujian Otomatis (`pytest`)

Pasang *dev dependencies* lalu jalankan seluruh tes (`40 passed`):

```bash
pip install -e ".[dev]"
pytest -v tests/
```
