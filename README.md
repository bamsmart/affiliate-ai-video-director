🌐 **English** | [Bahasa Indonesia](README.id.md) · 📖 **Playbook:** [User Guide (EN)](docs/USER_GUIDE.md) | [Panduan Pengguna (ID)](docs/USER_GUIDE.id.md)

# Affiliate AI Video Director

**Commercial-Grade, Dual Laptop-First & Cloud-Mobile `1× Copy-Paste` Studio** for the hybrid **`App → Google Flow → CapCut`** affiliate video workflow (Shopee Video & TikTok Shop Indonesia).

Instead of burning local server compute on rendering, this application acts as your **Senior AI Video Director, UGC Creator & Scriptwriter Specialist**—delivering a foolproof 3-step `1× Copy-Paste` prompt (featuring your **`@me` Avatar**, **`@ProductAuthority`** lock, and **natural Indonesian spoken voiceover explaining the product**), an emotional added-value narrative storyboard, plus an optional **Pro Mode** (`Nano Banana Contact Sheet Grid`, `Auto-Splitter ZIP`, `Start-to-End Frame`, and `edge-tts` MP3 + `.SRT`).

> 📖 **Need step-by-step daily SOPs for Laptop & Mobile?** Read the [Commercial User Guide (English)](docs/USER_GUIDE.md) or [Panduan Pengguna Komersial (Bahasa Indonesia)](docs/USER_GUIDE.id.md).

---

## Core Capabilities

1. **Zero-Confusion `1× Copy-Paste` Studio (Default `15s` Talking Avatar + Indonesian Voice)**
   - Upload your uncropped product photo (1–4 angles) + upload your personal **Avatar photo once** (`profile/avatar_photo.jpg` is persisted automatically across sessions).
   - Pick **`15 detik utuh` (default)** or **`8 detik`** right above the main copy box: the `15s` mode combines Scenes 1–3 (*Hook → Solution → Before vs After + CTA*) using the **6-part official Google Flow (Veo 3.1) structure** (`[Subject & Physical Action] + [Setting] + [Camera & Framing] + [Lighting & Photorealistic UGC Style] + [Separate Audio:]`) with automatic spoken-unit normalization (`150kg` → `150 kg`, `5%` → `5 persen`) and `"no looping"`.
   - Includes a live **15s VO Pacing Indicator** (word count & estimated seconds), collapsed **`Edit cepat naskah suara (0 kuota AI)`** for zero-token script tweaks, direct **`Buka Google Flow`** link, saved-history image restoration, and optional **Auto-Gender free `edge-tts`** (`Otomatis sesuai Avatar`: `ArdiNeural` / `GadisNeural` + actual MP3 duration).
2. **Emotional Added-Value Narrative Storyboard (`ugc-director-prompt-studio`)**
   - Beats generic affiliates with a structured conversion arc baked into `COMMERCIAL_DIRECTOR_SYSTEM_PROMPT` and `.agents/skills/ugc-director-prompt-studio/`:
     **Touch Emotion & Real Pain (`Painful Nyata`) → What It Solves (`Apa yang Di-Solve`) → Safe `Before vs After` Contrast → `Objection Killer` → Platform CTA**.
3. **Minimalist Anti-Halu Lock & Category-Smart Blocking (`@ProductAuthority` + Standalone `@me`)**
   - `src/blueprint_engine.py` adapts framing & deformation-safe gestures by category (chairs/furniture/apparel use **`medium shot`** + sitting/patting cues; skincare & tumblers/gadgets use **`medium close-up`** + natural hold/tilt), matches audio ambience to setting (`outdoor breeze` vs `indoor room`), deduplicates repeated VO claims (`_dedupe_vo_sentences()`), and eliminates hallucination triggers (`[...]`, `"`, Western descriptors, `walks toward`, `folding`/`unfolding`, material-part re-descriptions).
4. **Optional Pro Mode (`Visual Storyboard Grid`, `Auto-Splitter ZIP`, `Start-to-End Frame`, `Cropper`)**
   - Cleanly collapsed inside **Alat tambahan → Mode Pro** so beginners never feel overwhelmed: generates `2x2` / `3x2` / `3x3` Nano Banana Contact Sheet Grid prompts, slices uploaded grids into numbered `keyframe_1..N.jpg` files (`split_storyboard_grid()` + `build_frames_zip()`), preserves `1:1`, `3:4`, and `9:16` product photos intact (`H/W < 1.92`), and offers manual top/bottom crop sliders for tall phone screenshots.
5. **Zero-Extra-Cost Efficiency & Hybrid AI Routing (`Gemini → OpenRouter :free → Offline Demo`)**
   - `src/prompts.py` & `src/service.py` serialize compact JSON schemas (~35% token savings) and encode cleaned `896px` Vision payloads (while keeping `ProductAuthority.jpg` crisp at `1440px`), enriched via `src/knowledge_enricher.py` (`JSON-LD`, SSRF-hardened, max 3 redirects, 512 KB cap).
   - Routes first to **Google Gemini API** (`gemini-2.5-flash` → `gemini-2.5-flash-lite` → `gemini-2.5-pro`) with fail-fast HTTP `429`/`404` failover to free **OpenRouter** vision/text models (`OpenRouterClient._is_fail_fast_error()`), plus **Offline Demo Mode**.
6. **Dual Laptop (`2-Col`) / Mobile (`1-Col`) Layout, Open-Source BYOK Web Keys & Auto-Sanitize**
   - Built ready to share publicly as an open-source demo: the main-page **BYOK (*Bring Your Own Key*) panel** lets every visitor paste their own free **Gemini** or **OpenRouter** API key strictly in browser session memory (`override_gemini` / `override_or`, never written to `.env`/GitHub) or try **Free Demo Mode** in 1 click.
   - Automated **Auto-Sanitize (`src/compliance.py` + `src/service.py`)** neutralizes `BLOCKED` Indonesian policy traps (*medical cures, instant weight-loss `auto kurus`, `chat wa`/`dm ig`, deceptive pricing*) and rebuilds synchronized voice prompts automatically; optional constant-time **`APP_PIN`** gate (`hmac.compare_digest`), upload caps (`4` images / `10 MB`), and secret masking (`redact_secrets`).

---

## Architecture Workflow

```mermaid
flowchart TD
    IN["1-Step Input (Product Photo + Saved Avatar Photo + Optional Pro Settings)"]
    --> ENR["Product Knowledge Enricher (JSON-LD + SSRF Guard + Store Specs + Web Snippets)"]

    ENR --> LLM["Hybrid LLM Router (Gemini Primary -> OpenRouter :free Failover -> Offline Demo)"]

    LLM --> ENG["Blueprint Engine (Emotional Value Arc + 15s Continuous / 8s Flow Voice + Anti-Halu Lock + Compliance)"]

    ENG --> FLOW["Google Flow 9:16 (1x Copy-Paste + Product & Avatar Upload -> Videos 15s) or Optional Pro Grid Auto-Split"]
    FLOW --> CAP["Upload & Finishing (Optional CapCut MP3/SRT + Caption + Pinned Comment FAQ + AI Label)"]
```

---

## Repository Structure

| Path | Role |
| :--- | :--- |
| `app.py` | Dual Laptop-First & Cloud-Mobile `1× Copy-Paste` Streamlit studio UI, `15s`/`8s` clip selector, `APP_PIN` lock, & Pro expanders |
| `config.yaml` | Model priority lists for Gemini, OpenRouter (`free_router`, `budget_pro`), TTS voices, and paths |
| `requirements.txt` | Lean runtime dependencies for Streamlit Community Cloud |
| `pyproject.toml` | `pytest` configuration and optional `[project.optional-dependencies].dev` |
| `.python-version` | Pinned Python `3.12` runtime for Streamlit Community Cloud |
| `.env.example` | Local environment template (`GEMINI_API_KEY`, `GEMINI_MODEL`, `OPENROUTER_API_KEY`, `APP_PIN`) |
| `.streamlit/config.toml` | Native light/dark theme configuration (Shopee Coral accent, zero CSS hacks) |
| `.streamlit/secrets.toml.example` | Copy-paste TOML template for **Streamlit Cloud → Settings → Secrets** |
| `scripts/copy_secrets_for_cloud.py` | macOS helper CLI to format `.env` as valid Streamlit Cloud TOML and copy to clipboard |
| `docs/USER_GUIDE.md` | Commercial Operations Playbook (**English**) |
| `docs/USER_GUIDE.id.md` | Panduan Operasional Komersial (**Bahasa Indonesia**) |
| `docs/GOOGLE_FLOW_PROMPT_PLAYBOOK.md` | Unified Playbook for `15s` Talking Avatar + Narrative & Visual Storyboard + Anti-Halu Rules |
| `.agents/skills/affiliate-ai-video-director/SKILL.md` | Technical Veo 3.1 Anti-Halu, 3-Role Ingredients, & Storyboard-First agent skill |
| `.agents/skills/ugc-director-prompt-studio/SKILL.md` | Senior AI Video Director, UGC Creator & Scriptwriter Specialist skill (+ `references/` frameworks, templates, QC) |
| `src/schemas.py` | Pydantic v2 models (`WorkflowMode`, `TalentSavedProfile`, `ProductKnowledgeBrief`, `FlowSetup`, `FlowScene`, `BlueprintResponse`) |
| `src/prompts.py` | System prompt combining Emotional Value-Add Arc & Anti-Halu rules, `@me` splitter, & Offline Demo builder |
| `src/blueprint_engine.py` | Anti-halu normalizer (`<= 35`-word core visual), `compose_talking_voice_flow_prompt()`, `compose_full_15s_flow_prompt()`, & Storyboard grid normalizers |
| `src/knowledge_enricher.py` | SSRF-hardened URL & JSON-LD extractor (`512 KB` / 3-redirect cap), store spec combiner, & web snippets |
| `src/llm_client.py` | `GeminiClient`, `OpenRouterClient`, and `HybridLLMRouter` with JSON extraction & failover |
| `src/service.py` | End-to-end blueprint generation, Scene 1 hook regeneration, and project persistence |
| `src/compliance.py` | Platform claim risk auditor, 1-click safe sanitizer, CTA & hashtag normalizers |
| `src/image_prep.py` | Safe screenshot cropper, multi-angle `build_product_turnaround_sheet()`, + Nano Banana `split_storyboard_grid()` & `build_frames_zip()` |
| `src/srt_export.py` | Free timing-calibrated `.SRT` subtitle exporter for CapCut |
| `src/voiceover.py` | Indonesian TTS MP3 + word-boundary `.SRT` generator using `edge-tts` |
| `src/exporter.py` | Markdown, JSON, and `.SRT` artifact writer |
| `src/history_store.py` | Normalized cross-session hook history (`hook_history.json`) and saved project loader |
| `src/talent_store.py` | Preset manager (`talent_presets.json`) & persistent Avatar photo storage (`avatar_photo.jpg`) |
| `src/config.py` | Unified `.env` + `st.secrets` loader and `redact_secrets` utility |
| `tests/test_*.py` | 6 automated test suites (`pytest`: `40 passed`) covering UI `AppTest`, BYOK web key panel, 6-part Google Flow formula, category & feature-aware blocking, flexible per-beat durations, zero-token VO pacing, auto-sanitize, fail-fast OpenRouter, & compliance |

---

## Quick Start

### 1. Local Setup (macOS / Linux / Windows)

```bash
cd path/to/video_affliate_generator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Optional: Add GEMINI_API_KEY and/or OPENROUTER_API_KEY in .env (or paste directly in the web UI)
streamlit run app.py
```

### 2. Free Cloud Deployment (Public Open-Source Demo or Private Use)

1. Push this repository to **GitHub** (Public for open-source sharing on LinkedIn, or Private for personal use — `.gitignore` automatically excludes `.env`, `.streamlit/secrets.toml`, `profile/`, and `projects/`).
2. Open [share.streamlit.io](https://share.streamlit.io) → **Create app** → select your repo, branch `main`, and main file `app.py` (Python `3.12`).
3. **Public Open-Source / LinkedIn Mode:** Leave **Secrets** empty so your personal quota is never exposed — visitors enter their own free Gemini/OpenRouter API key in the main-page BYOK panel (session-only) or click **Coba mode demo gratis**.
4. *(Optional Personal Mode)* Under **Settings → Secrets**, add your own keys if hosting solely for yourself (`GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `APP_PIN`).

```toml
# Optional for private self-hosting only (leave empty for public BYOK demos):
GEMINI_API_KEY = "AIzaSy..."
GEMINI_MODEL = "gemini-2.5-flash"
OPENROUTER_API_KEY = "sk-or-v1-..."
APP_PIN = "123456"
```

---

## Automated Testing (`pytest`)

Install dev dependencies and run the full suite (`40 passed`):

```bash
pip install -e ".[dev]"
pytest -v tests/
```
