🌐 **English** | [Bahasa Indonesia](USER_GUIDE.id.md) · 🏠 [Back to README](../README.md)

# Commercial User Guide — Laptop Studio & Mobile Playbook (`1× Copy-Paste`)

Welcome to **Affiliate AI Video Director**—a streamlined **3-step, `1× Copy-Paste`** affiliate video studio engineered for **Shopee Video & TikTok Shop Indonesia** (`App → Google Flow → CapCut`).

Run it in **Laptop Studio (`2-Column` default)** locally or toggle **Mobile / HP (`1-Column`)** from the sidebar when deployed on Streamlit Community Cloud.

---

## Prerequisites

1. **Product Photos & One-Time Personal Avatar Photo** (saved automatically in the app once uploaded).
2. **Google Flow Account** (`https://labs.google/fx/tools/flow`) — also works seamlessly on smartphone browsers.
3. **Free AI API Keys** (at least one, ideally both for automatic failover):
   - **Google Gemini API Key (Primary — Free):** https://aistudio.google.com/apikey
   - **OpenRouter API Key (Automatic Fallback — Free):** https://openrouter.ai/keys *(uses `:free` models by default)*.

---

## 1. Initial Setup (Once Only)

### 1.1 Deploy Free to Streamlit Community Cloud (Public Open-Source / LinkedIn or Private)
1. **Push Code to GitHub:**
   - Choose a **Public Repo** to share openly on LinkedIn/GitHub (the built-in **BYOK Web Panel** lets visitors paste their own free Gemini/OpenRouter keys in browser session memory), or a **Private Repo** for solo use.
   > **Security Guarantee:** [`.gitignore`](../.gitignore) automatically excludes `.env`, `.streamlit/secrets.toml`, `.venv/`, `projects/`, and `profile/` (`avatar_photo.jpg`, presets) so your private keys and personal photos never leave your local workspace.
2. **Deploy at [share.streamlit.io](https://share.streamlit.io):**
   - Select your repo, branch `main`, main file `app.py`, and Python `3.12`.
   - **For Public Open-Source Sharing:** Leave **Secrets** completely empty! Visitors immediately see the **Hubungkan Gemini / OpenRouter API key gratis Anda (BYOK)** panel on the main page (keys stay in browser session only) plus a 1-click **`Coba mode demo gratis`** button.
   - *(Optional Private Hosting Only)* Under **Settings → Secrets**, paste TOML *(on macOS, run `.venv/bin/python scripts/copy_secrets_for_cloud.py` to copy `.env` as TOML)*:
     ```toml
     GEMINI_API_KEY = "AIzaSy..."
     GEMINI_MODEL = "gemini-2.5-flash"
     OPENROUTER_API_KEY = "sk-or-v1-..."
     APP_PIN = "123456"
     ```
3. **Install as a Mobile Shortcut (Optional):** Add your deployed app URL to Android/iOS Home Screen and switch **Tata letak layar** in sidebar settings to **Mobile / HP (1-Kolom)**.

### 1.2 Run Locally on Laptop (Default)
```bash
.venv/bin/streamlit run app.py
```
Stop anytime with **`Control + C`** (or `pkill -9 -f streamlit` if a background session remains).

---

## 2. Daily Production SOP (3 Foolproof Steps)

### Stage 1: Upload Product + Avatar Photo (10 Seconds)
1. **Upload Product Photo(s)** (`Foto produk` — upload 1 uncropped photo **or 2–4 angles** [front, 3/4, side, back] to auto-stitch into a single **Product Turnaround Sheet** for Slot 1, up to 10 MB each). Ensure **bottom legs/base are completely visible**.
2. **Upload Your Avatar Photo (`Foto wajah / Avatar`)** once: it stays saved automatically for Slot 2 across all future products. *(Note: loading a previous product from **Riwayat produk** in the sidebar also restores its saved `ProductAuthority.jpg` automatically so **Buat Ulang** works immediately.)*
3. *(Optional)* Open **Opsi lanjutan (opsional)** to customize persona, `3`/`5`/`7` scene depth, target platform (`Shopee Video`, `TikTok Shop`, `Shopee + TikTok`), or paste store specs / product URL for deeper facts.
4. Click **`Buat Prompt Siap Pakai`**. Any `BLOCKED` Indonesian policy claim is **auto-sanitized** immediately across both the VO script and voice prompts.

### Stage 2: Execute in Google Flow (`1× Copy-Paste`, Default `15s` Talking Avatar)
1. In **`Siap pakai — <Product>`**, check the 4 commercial pillar indicators and the **Pacing VO 15s** line (`word count · ~est sec`), then verify the selected duration:
   - **`15 detik utuh` (Default):** Outputs the **6-part official Google Flow prompt** (`[Subject & Action] + [Setting] + [Camera & Framing] + [Lighting & Style] + [Separate Audio:]`) with category-smart framing (`medium shot` for chairs/apparel, `medium close-up` for skincare/tumblers/gadgets), synced ambience, and `"no looping"`.
   - **`8 detik`:** Use when generating shorter **5–8s** single-scene Veo clips.
2. *(Optional 0-Token Edit)* Open **`Edit cepat naskah suara (0 kuota AI)`** right under the prompt box to tweak 1–2 spoken words—the copy-ready prompt and pacing estimate update instantaneously without spending API quota.
3. Click **`1. Download ProductAuthority.jpg`** (or `(Multi-Sudut)`) and **`Download avatar_photo.jpg`** if not already saved locally.
4. Click **`2. Buka Google Flow`** → create a new project → select **Videos (`9:16`)** → set duration to **`15s`** (or `5-8s`) → tap **`+`** and upload **`ProductAuthority.jpg`** + **`avatar_photo.jpg`**.
5. Click the **Copy** icon on the main prompt box → **Paste** → **Generate**. *(If `@ProductAuthority` does not turn into an inline blue asset tag automatically, delete `@ProductAuthority`, type **`@`**, and select your uploaded `ProductAuthority.jpg`.)*

> **Continuing to Scene 2 without Product Drift:** Open **`Alat tambahan: Audio MP3, Caption, Adegan 2–N & Mode Pro (opsional)`** → tab **Adegan 2–N** for **`Extend` / `Save frame` → `Start frame`** prompts, or tab **Mode Pro** for **Storyboard Contact Sheet Grid (`Nano Banana`)**, **Auto-Splitter (`keyframes.zip`)**, manual **Crop Sliders**, and **Deep Product Knowledge**.

### Stage 3: Voice Backup & Free CapCut Finishing (Optional)
- **Built-in Default:** Google Flow already includes Indonesian voiceover directly from your single prompt.
- **Free CapCut Audio Backup:** Inside **`Alat tambahan...` → `Suara & Caption`**, copy **Naskah suara (VO)** or click **`Buat audio MP3 gratis + SRT`** (`edge-tts` defaults to **`Otomatis sesuai Avatar`**—`ArdiNeural` for Male, `GadisNeural` for Female/Hijab—and shows the **actual MP3 duration**). For a unified look in free CapCut: import `.srt`, lower BGM volume to **`-22dB`**, and add subtle **Grain `5%`**.

### Stage 4: Publish & Maximize Conversion
1. Copy platform **Caption & Hashtags** and **Pinned Comment FAQ** from **`Alat tambahan...` → `Suara & Caption`**.
2. Attach **Keranjang Oranye** (Shopee) or **Keranjang Kuning** (TikTok).
3. **Mandatory Compliance:** Enable the **"Konten Buatan AI / AI-generated content"** toggle when publishing, then **Pin** the generated FAQ as your first comment.

---

## 3. Competitive Narrative Arc & Format Matrix

Every generated script follows the **Emotional Value-Add Storyboard** (`ugc-director-prompt-studio`) so your review beats generic affiliate titles:
**Touch Emotion & Real Pain (`Painful Nyata`) → What It Solves (`Apa yang Di-Solve`) → Safe `Before vs After` → `Objection Killer` → Platform CTA**.

| Content Goal | App Setting | Structure Highlights |
| :--- | :--- | :--- |
| **Fast 15s single-clip conversion** | `15 detik utuh` + `3 scene` *(Default)* | Hook Emosi & Painful → Apa yang Di-Solve → Before vs After + CTA in one 15s pass |
| **Multi-clip lifestyle review** | `8 detik` + `5 scene` | Emotional Hook → Before Context → Material Solution → After & Objection Killer → CTA |
| **Deep high-ticket breakdown** | `8 detik` + `7 scene deep` + Pro Grid | Full multi-angle Storyboard Grid → Auto-Split → 7-scene macro & ergonomic proof |

---

## 4. Quick Troubleshooting

| Symptom | Root Cause | Resolution |
| :--- | :--- | :--- |
| **Video repeats/loops at 15 seconds in Flow** | Using a short single-scene prompt with Flow set to `15s` | Keep **`15 detik utuh` (Default)** selected in the app so the full 3-scene script fills all 15 seconds continuously |
| **`API key belum terdeteksi` on Cloud** | `.env` is gitignored; Cloud Secrets not set yet | Open **share.streamlit.io → Settings → Secrets**, paste keys in `"..."` quotes, and click **Save** |
| **Product legs/base mutated in Flow** | Lower edge missing from uploaded photo, or using `Direct` on complex shapes | Re-upload uncropped product photo (or set bottom crop slider to `0%`), or run **Mode Pro → Storyboard Grid + Auto-Split** |
| **Avatar looks wrong or not synced** | Avatar photo not attached in Google Flow `+` Ingredients | Attach both **Foto Produk** and **Foto Avatar (`avatar_photo.jpg`)** inside Google Flow before generating |
