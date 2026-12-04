🌐 **English** | [Bahasa Indonesia](USER_GUIDE.id.md) · 🏠 [Back to README](../README.md)

# Commercial User Guide — Affiliate AI Video Director Studio

Welcome to **Affiliate AI Video Director**—a policy-safe, conversion-engineered studio for **Shopee Video & TikTok Shop Indonesia** powered by **[affiliate-video-director-pro](../.agents/skills/affiliate-video-director-pro/SKILL.md)** (`App → Google Flow → CapCut`).

---

## Prerequisites

1. **Clean Product Packshot(s)** (whole product visible including bottom base, free of seller watermarks/promo banners) & optional **Adult Avatar Photo (`>=18` years, with written consent)**.
2. **Google Flow Account** (`https://labs.google/fx/tools/flow`) — one generation is capped at 15s, so videos are made scene by scene and assembled in CapCut. The app never picks an AI model; use whichever video model Flow currently offers.
3. **AI API Keys** (BYOK in browser session or `.env`):
   - **Google Gemini API Key (Primary — `gemini-3.8-flash`):** https://aistudio.google.com/apikey
   - **OpenRouter API Key (Fallback):** https://openrouter.ai/keys

---

## 1. Setup & Local Run

```bash
.venv/bin/streamlit run app.py
```

For Streamlit Community Cloud private hosting (`Settings → Secrets`):
```toml
GEMINI_API_KEY = "AIzaSy..."
GEMINI_MODEL = "gemini-3.8-flash"
OPENROUTER_API_KEY = "sk-or-v1-..."
APP_PIN = "123456"
```

---

## 2. Production Workflow (Safe → True → Watchable → Sells)

### Step 1: Product Inputs, Identity Gate & Director Options
1. Upload 1 clean product packshot (or multiple angles, exported as separate clean reference files so Google Flow never duplicates products in-frame).
2. Enter the **Product Name** and paste official **Store Specs** (populates the `VERIFIED` **Claim Ledger**).
3. If using an Avatar face, check the mandatory **Identity Consent Gate** (`>=18` years, own face/written permission, non-medical persona). For sensitive categories (skincare, health, supplements, baby, food, apparel), use the recommended **Hybrid Real** mode (2–3 real phone clips + AI lifestyle cutaways).
4. *(Optional)* Open **Opsi Direktur** to choose:
   - **Scene Structure:** `6 scenes` (default, one element per scene: Hook · Pain Point · Product Detail · Solution · Before-After · CTA), `4 scenes`, or `3 scenes` (elements blended). Every structure keeps all six elements and each scene stays within 15s.
   - **Video Goal & 12 UGC Formats:** *Problem→Solution, 3 Alasan, Bedah Detail, Reason-to-Believe, Tutorial, Mitos vs Fakta, Balas Komentar, POV, First Impression, ASMR Detail, Day-in-My-Life, Ide Kado*.
   - **Single Audio Strategy:** Flow native `says:` dialogue, `Flow Character Voice`, `@Voice`, **Real Phone Voice** (recommended), or `TTS CapCut`.
   - **Verified Promo Data:** Real price, voucher, rating, sold count, or store return policy.

### Step 2: Verify Claim Ledger, QC Score & Render in Google Flow
1. Review the **QC Scorecard (`0–100`)**, the six story-element checkmarks, **Claim Ledger**, and **3 Hook Variants (A/B/C)**. *(If any `BLOCKED` compliance violation is detected, prompt copying stays locked until auto-sanitized or fixed.)*
2. Download `ProductAuthority.jpg` (and optional extra angle ZIP).
3. In **Google Flow**, generate **one scene per prompt** following each scene card (9:16, listed duration, same ingredients in every scene). Draft first, keep the take with the most accurate product shape, then assemble Scene 1 to the last scene in CapCut. **Download all scene prompts (.txt)** saves every prompt at once.

### Step 3: CapCut Finishing, Anti-Ban Posting & Performance Loop
1. Keep strictly **one voice source** per video, place hook text in the upper-middle safe zone, and lower BGM to `-22dB`.
2. In **Posting Anti-Ban**, verify the mandatory **AI Content Toggle** (`Konten Dihasilkan AI` on Shopee / `AI-generated content` on TikTok) and check your 7-day rolling account log so TikTok non-interactive posts stay safely below `5/7 days`.
3. Log views, 3s retention, clicks, orders, and **commission** in **Performa & Komisi** (or import CSV) so future generations weight proven `Format × Hook × Category` winners (70% exploit / 30% explore).
