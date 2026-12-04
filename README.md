🌐 **English** | [Bahasa Indonesia](README.id.md) · 📖 **Docs:** [User Guide (EN)](docs/USER_GUIDE.md) | [Panduan (ID)](docs/USER_GUIDE.id.md) | [Flow Playbook](docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md) | [Policy Sources](docs/POLICY_SOURCES.md)

# Affiliate AI Video Director

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B%20(3.12%20recommended)-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Studio%20UI-FF4B4B?logo=streamlit&logoColor=white)
![Google Flow](https://img.shields.io/badge/Google%20Flow-Omni%201.2%20%2B%20Veo%203.1-4285F4?logo=google&logoColor=white)
![Compliance](https://img.shields.io/badge/Policy%20Gate-TikTok%20Shop%20ID%20%26%20Shopee%20ID-00A86B)
![Tests](https://img.shields.io/badge/pytest-passing-brightgreen)

**Policy-Safe AI Affiliate Video Planning & Prompt Studio** for **Shopee Video & TikTok Shop Indonesia** (`App → Google Flow → CapCut`), powered by the [`affiliate-video-director-pro`](.agents/skills/affiliate-video-director-pro/SKILL.md) director workflow.

Instead of rendering video on your server, this app acts as your **AI Video Director, Scriptwriter, and Compliance Gate**—turning product photos and store specs into verified Indonesian scripts, **3 A/B/C hook variants**, **0–100 QC Scorecards**, and copy-ready prompts calibrated for **Google Flow** (**Gemini Omni Flash 1.2** & **Veo 3.1**) and **CapCut**. Runs on **free tiers by default** (Gemini API free tier / OpenRouter `:free` fallback, plus a zero-key **Offline Demo Mode**).

---

## Who Is This For?

- **Solo Affiliate Creators:** Turn a product packshot + store description into a policy-safe script, Flow prompt, caption, and pinned comment in under 2 minutes.
- **Sensitive-Category Sellers (Skincare, Supplements, Food, Apparel, Kids/Baby):** Use **Hybrid Real Mode** (2–3 real smartphone hand/voice clips + AI lifestyle cutaways) to stay authentic and avoid AIGC restrictions.
- **Affiliate Teams & Operators:** Track 7-day account posting limits, enforce cross-session hook/shot uniqueness, and feed conversion + commission metrics back into future generations.

---

## 🚀 Start in 3 Steps (Zero API Key Needed to Try)

1. **Launch the app** locally (`streamlit run app.py`) or on Streamlit Community Cloud, and click **`Coba mode demo gratis`** *(Try free demo mode)* in the top API Key panel—or paste your own free Gemini / OpenRouter key.
2. **Upload 1 clean product photo** (and optionally check the adult avatar consent box if uploading your own `@me` avatar photo).
3. **Click `Buat Prompt & Blueprint Siap Pakai`** *(Generate Ready-to-Use Blueprint)* → review the **Claim Ledger** & **QC Score** → copy the prompt into [Google Flow](https://labs.google/fx/tools/flow).

> **Using on Smartphone (`Mobile / HP`):** Open your deployed Streamlit Cloud URL in Chrome/Safari, expand **Sidebar → Pengaturan aplikasi**, and select **`Mobile / HP (1-Kolom)`** *(1-Column layout)*.
> **Offline Demo Mode Note:** Demo mode runs deterministically without network/API calls using category-aware templates so you can test the full UI, Claim Ledger, Storyboard Splitter, `.SRT` export, and Compliance Gate before connecting an API key.

<details>
<summary><b>🎬 View Sample Generated Output (Omni Flash 1.2 Prompt + 3 Hook Variants)</b></summary>

**Copy-Ready Google Flow Prompt (`Gemini Omni Flash 1.2`, 15s, Positive Phrasing):**
```text
Featuring @me Indonesian female presenter presents @ProductAuthority clearly in the first second facing camera (0-3s), holds the bottle near shoulder height and tilts it gently so soft morning light highlights the authentic label while speaking naturally (3-9s), and finishes with a genuine closing nod while holding it steady in crisp center focus, set in a warm wooden Indonesian bedroom vanity table beside morning window light. Continuous 15-second 9:16 vertical medium close-up with smooth continuous single-take pacing, handheld smartphone shot with subtle natural sway. Soft morning window daylight, photorealistic UGC smartphone style. Audio: She says in natural casual Indonesian: Sebelum beli serum harian, wajib cek satu detail penting ini dulu. Di LumiGlass Niacinamide, label kemasan Niacinamide 5 persen dan Ceramide NP bikin pemakaian pagi terasa ringkas. Detail ukurannya aku taruh di komentar, produknya di Keranjang Oranye. Isolated dialogue with subtle natural indoor room ambience only. Clean unbranded background, plain surfaces, blank screens.
```

**3 Hook Variants (Rendered with the Same Body for A/B Testing):**
- `specific_number` — Text: `Spek nyata 5%` · VO: *"Punya spek 5 persen, ini alasan LumiGlass Niacinamide fungsional banget."*
- `criteria_warning` — Text: `Cek ini sebelum beli!` · VO: *"Sebelum beli LumiGlass Niacinamide, wajib cek satu detail penting ini dulu."*
- `pain_mirror` — Text: `Sering ngalamin ini juga?` · VO: *"Sering kesel karena tekstur serum terlalu kental bikin sunscreen menggumpal?"*
</details>

---

## Core Capabilities

| Capability | What You Get | Deep Dive |
| :--- | :--- | :--- |
| **Google Flow Model Profiles & Credit Estimator** | Dedicated profiles for **Gemini Omni Flash 1.2** (`3–15s` talking clips, up to 7 refs, Characters) and **Veo 3.1 Fast/Quality** (`8s` Ingredients, `4/6/8s` `First + Last Frame`, Scenebuilder `Save frame -> Start frame`), plus live `720p` vs `360p` draft credit estimates. | [Flow Playbook](docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md) |
| **Indonesia Compliance-by-Design (Script + Visual + Identity)** | Audits Indonesian copy **and** English visual prompts against TikTok Shop ID AIGC (Oct 2026), Shopee Video ID, & BPOM Reg. 18/2024. Blocks disparaging brand comparisons, sensitive *before-after*, AI skin/body effects, crisis stories, medical personas, and minors `<18`. **Locks prompt copy when `BLOCKED`.** | [Policy Sources](docs/POLICY_SOURCES.md) |
| **Claim Ledger & Web Snippet Quarantine** | Tracks every spec with its source (`label_foto`, `listing`, `catatan_user` = `VERIFIED`). Public DuckDuckGo web snippets are quarantined (`verified=false`) and blocked from entering voiceovers unverified. | `src/knowledge_enricher.py` |
| **2-Stage LLM (`gemini-3.8-flash`) + 0–100 QC Judge** | Stage 1 (`temp=0.2`) extracts factual specs & Claim Ledger; Stage 2 (`temp=0.72`) drafts **3 distinct hook types**; Stage 3 scores **7 QC pillars (`0–100`)** and enforces `<= 2.3 words/sec` Indonesian speech tempo + Google's positive prompt guide. Transparent badge warns if falling back to small `:free` models. | `src/qc_engine.py`, `src/llm_client.py` |
| **15 Categories, 12 UGC Formats & Uniqueness Guard** | Tailors framing & safe micro-actions across 15 categories (e.g., cotton drape for apparel, adult-hands-only for toys/baby), 12 UGC formats, and seeded shot library (`shot_library.yaml`). Cross-session history keys by **image SHA-256 + URL + product name** and rotates variables if similarity `> 0.70`. | `src/taxonomy_and_formats.py` |
| **Clean Multi-Reference Ingredients & Hybrid Real** | Exports multi-angle uploads as **separate clean reference files** (preventing duplicate-product hallucinations), warns on seller promo banners, slices Nano Banana Storyboard Grids into `.zip`, and outputs real phone shot lists for **Hybrid Real** mode. | `src/image_prep.py` |
| **Anti-Ban Posting Planner & Commission Loop** | Tracks rolling 7-day posts per account (warns before TikTok's `5 non-interactive videos / 7 days` limit & Shopee same-day repeats), imports affiliate CSV metrics (`70% exploit / 30% explore`), and alerts on Rp 0 AI commission anomalies. | `src/posting_planner.py`, `src/performance_store.py` |

---

## Architecture Workflow

```mermaid
flowchart TD
    IN["Upload Product Packshot(s) + Store Specs + Identity Consent Gate"] --> KEY{"Engine Mode?"}
    KEY -- "BYOK / .env" --> S1["Stage 1 Analysis (gemini-3.8-flash, temp 0.2)<br/>15-Category Taxonomy + Verified Claim Ledger"]
    KEY -- "No Key" --> DEMO["Offline Demo Builder<br/>Deterministic Category & Format Templates"]
    S1 --> S2["Stage 2 Creative Director (temp 0.72)<br/>12 UGC Formats + 3 Hook Variants + Variation Guard"]
    DEMO --> COMP
    S2 --> COMP["Compliance & 0-100 QC Gate<br/>Script + Visual + Minor/Medical/Consent Check"]
    COMP --> MODE{"Workflow?"}
    MODE -- "Direct / Omni 1.2" --> FLOW["Google Flow Render<br/>Omni 1.2 (3-15s) or Veo 3.1 (8s + Scenebuilder)"]
    MODE -- "Pro Storyboard" --> GRID["Nano Banana Grid -> Auto-Split Keyframes ZIP -> Frames to Video"]
    MODE -- "Hybrid Real" --> HYB["2-3 Real Phone Clips + AI Lifestyle Cutaways"]
    FLOW --> CAP["CapCut Finishing (Single Audio Source: Real Voice / Flow Voice / edge-tts MP3+SRT)"]
    GRID --> CAP
    HYB --> CAP
    CAP --> PUB["Publish (AI Label Toggle + Pinned Spec Comment + 7-Day Posting & Commission Tracker)"]
```

---

## Repository Structure

| Path | Role |
| :--- | :--- |
| `app.py` | Streamlit Studio UI (Laptop 2-Col & Mobile 1-Col), `APP_PIN` lock, BYOK session panel, Claim Ledger, QC Scorecard, Storyboard Splitter, Posting & Performance tabs |
| `config.yaml` | Planner LLM models (`gemini-3.8-flash`, OpenRouter presets), Google Flow model capability/credit matrix (`omni_1_2`, `veo_3_1_*`), TTS voices, and paths |
| `src/` | Core engine modules: `schemas.py`, `config.py`, `compliance.py`, `knowledge_enricher.py`, `taxonomy_and_formats.py`, `shot_library.yaml`, `blueprint_engine.py`, `prompts.py`, `llm_client.py`, `qc_engine.py`, `image_prep.py`, `history_store.py`, `posting_planner.py`, `performance_store.py`, `service.py`, `exporter.py`, `voiceover.py`, `srt_export.py`, `talent_store.py` |
| `docs/` | [USER_GUIDE.md](docs/USER_GUIDE.md), [USER_GUIDE.id.md](docs/USER_GUIDE.id.md), [GOOGLE_FLOW_PROMPT_PLAYBOOK.md](docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md), [POLICY_SOURCES.md](docs/POLICY_SOURCES.md), and audit records in `docs/tasks/` |
| `.agents/skills/` | Agent skill definitions (open `SKILL.md` convention for AI-assisted engineering; optional at runtime). [`affiliate-video-director-pro`](.agents/skills/affiliate-video-director-pro/SKILL.md) is the single active source of truth |
| `scripts/` | `copy_secrets_for_cloud.py` helper to format local `.env` into Streamlit Cloud TOML |
| `tests/` | Automated `pytest` unit, UI (`AppTest`), compliance, and 10-product golden regression suites |

---

## Prerequisites & Quick Start

### Prerequisites
- **Python `3.11+`** (`3.12` pinned in `.python-version` for Streamlit Community Cloud) and updated `pip`.
- **Google Account** with access to [Google Flow](https://labs.google/fx/tools/flow).
- **API Key (Optional to start):** Free [Google AI Studio (Gemini)](https://aistudio.google.com/apikey) key and/or [OpenRouter](https://openrouter.ai/keys) key—or run **Offline Demo Mode** with zero keys.

> ⚠️ **API KEY SECURITY & PRIVACY — READ FIRST**
> - **NEVER commit** `.env`, `.streamlit/secrets.toml`, or real API keys to Git.
> - **BYOK Session Mode:** Keys pasted in the web UI live strictly in `st.session_state` memory and **clear automatically when you close/refresh the browser tab** (by design for public demos).
> - **Privacy Note:** In live AI modes, uploaded product photos are sent over HTTPS to your chosen LLM provider (Google Gemini or OpenRouter) for visual analysis. Avatar photos (`profile/avatar_photo.jpg`) stay on local/session disk for download into Google Flow and can be deleted anytime via **`Hapus foto avatar`** *(Delete avatar photo)*.
> - **Clipboard Warning:** `scripts/copy_secrets_for_cloud.py` copies formatted secrets to your system clipboard—paste immediately into Streamlit Cloud Secrets and clear your clipboard afterward.

### 1. Local Installation (macOS / Linux / Windows)

```bash
# 1. Create & activate virtual environment
python3 -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows (PowerShell / CMD)

# 2. Install dependencies & dev test runner
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e ".[dev]"

# 3. Verify installation with automated tests
pytest -q

# 4. Run the Studio UI
cp .env.example .env               # Optional: add GEMINI_API_KEY / OPENROUTER_API_KEY
streamlit run app.py
```

**Resetting Local History & Presets:** Delete `projects/hook_history.json`, `projects/video_fingerprints.json`, `profile/talent_presets.json`, or `profile/avatar_photo.jpg` (or click **`Mulai produk baru`** / **`Hapus foto avatar`** in the UI) to start fresh.

### 2. Streamlit Community Cloud Deployment

1. Push to GitHub (`.gitignore` excludes `.env`, `.streamlit/secrets.toml`, `profile/`, and `projects/`).
2. At [share.streamlit.io](https://share.streamlit.io), deploy `app.py` on branch `main` (Python `3.12`).
3. **Public BYOK Demo:** Leave **Settings → Secrets** empty so visitors use their own session keys or Offline Demo Mode.
4. **Private Self-Hosting:** Add your keys + `APP_PIN` under **Settings → Secrets**:
   ```toml
   GEMINI_API_KEY = "your-gemini-key-here"
   GEMINI_MODEL = "gemini-3.8-flash"
   OPENROUTER_API_KEY = "your-openrouter-key-here"
   APP_PIN = "set-your-6-digit-pin"
   ```

---

## FAQ, Troubleshooting & Mini-Glossary

- **HTTP `429` / `404` on Gemini:** The router fails over automatically to backup Gemini models (`gemini-3.6-flash`, `gemini-3.1-flash-lite`) or OpenRouter and displays a quality tier badge if a small `:free` fallback was used.
- **Copy box is locked (`BLOCKED`):** A hard policy rule triggered (e.g., medical cure claim, disparaging another brand, or unchecked avatar face consent). Click **`Perbaiki klaim & visual otomatis`** *(Auto-fix claims & visuals)* or check the avatar consent box.
- **`15s` vs `10s` vs `8s` Clip Modes:** `15s` (`~60` credits at 720p) and `10s` (`~30` credits, free-account friendly) run in a single take on **Gemini Omni Flash 1.2**. On **Veo 3.1**, Ingredients clips are `8s` max—chain extra clips via `Save frame -> Start frame` in **Scenebuilder**.
- **`edge-tts` MP3 fails offline:** `edge-tts` requires internet access to Microsoft Edge's free neural speech endpoint; `.SRT` subtitle files are still generated locally offline.

**Mini-Glossary:** **`@ProductAuthority`** = clean uncropped packshot locking exact product geometry in Flow · **`@me`** = your adult personal avatar tag in Flow · **Gemini Omni Flash 1.2** = Flow's `3–15s` multi-reference talking video model · **Veo 3.1** = Flow's `4/6/8s` video model supporting `First + Last Frame` state transitions · **Nano Banana** = Flow's image model for clean packshots & storyboard grids · **Hybrid Real** = combining 2–3 real phone clips with AI cutaways · **Claim Ledger** = table verifying every product claim's source before scripting · **BYOK** = Bring Your Own API Key in browser session memory.

---

## ⚖️ Disclaimer, Compliance & License

- **Legal Responsibility:** This software is a planning and compliance **assistant**, not legal counsel or a guarantee against platform moderation. You remain **100% responsible** for verifying product accuracy, claims (BPOM, Halal, SNI, specs), avatar likeness consent, and enabling mandatory **"Konten Dihasilkan AI" / "AI-generated content"** labels on Shopee Video and TikTok Shop.
- **API & Flow Costs:** Runs on free tiers by default; usage beyond provider free quotas is billed according to Google AI Studio, OpenRouter, or Google Flow pricing.
- **Acknowledgments:** Built with [Streamlit](https://streamlit.io), [Pydantic](https://docs.pydantic.dev), [Google Gemini](https://ai.google.dev) & [Google Flow](https://labs.google/fx/tools/flow), [OpenRouter](https://openrouter.ai), and [edge-tts](https://github.com/rany2/edge-tts).

If this project helps your affiliate workflow, please **⭐ Star this repository** and share feedback via GitHub Issues!

🌐 **English** | [Bahasa Indonesia](README.id.md)
