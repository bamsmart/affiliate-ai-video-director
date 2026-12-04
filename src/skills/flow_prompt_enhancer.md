---
name: flow-prompt-enhancer
description: Turn raw affiliate-video scene scripts into paste-ready, per-scene Google Flow prompts (Omni Flash/Veo) with the voice-over inside each prompt, continuous from start to finish in CapCut.
---

# Flow Prompt Enhancer

Pipeline: **raw scene script in → fix it with the rules below → paste-ready Google Flow prompt per scene out**. The voice-over lives inside each prompt (Omni Character voice), so no manual recording is needed. All scenes must feel like one continuous video once assembled in CapCut.

## Tone: scroll-stopping social media, not a brochure
This is TikTok/Shopee content. Write like a confident Indonesian creator, not a compliance officer:
- Hooks are bold and provocative: call out the viewer, challenge a habit, tease a reveal, use a playful exaggeration of the *situation* (e.g. "Masih rebahan di lantai teras? Serius?", "Teras kamu nganggur? Sayang banget.", "Ini alasan aku betah di teras sampai magrib.").
- VO sounds like a friend hyping something they like: short punchy lines, slang that is natural in spoken Indonesian (banget, sih, gas, auto, mager), rhetorical questions, light humour.
- Subjective impressions are fine and encouraged when the visual supports them: nyaman, enak, kokoh, praktis, ringan, adem, worth it, bikin betah, mager auto. These are opinions, not spec claims, so they need no source and no `*`.
- Provocation targets the viewer's situation or old habit (sitting on the floor, cramped stool, boring terrace), never a named brand or "produk lain/kursi lain jelek" — product comparisons are what actually get TikTok Shop affiliate videos taken down.

## Closing engine: hit emotion and ego, then close
People buy on feeling and justify with facts. Every video follows these 5 beats (map them onto the scenes you have):

| Beat | Job | What it looks/sounds like |
|---|---|---|
| 1. Stop (0–3 s) | Win the scroll | Show the payoff first (the relaxed result, the finished look) or poke the viewer. Product visible by 1 s, on-screen text ≤6 words. |
| 2. "Itu aku banget" | Recognition | A specific, slightly embarrassing everyday moment the viewer lives (duduk di tangga teras, ngopi sambil jongkok). Specific beats generic. |
| 3. Pengen | Desire | Show the feeling of owning it: stretching out, the sunset, the coffee, guests impressed. Sell the moment, not the spec. |
| 4. Percaya | Proof | One real, visible demonstration (press the frame, sit down, open it). This is where the viewer decides "beneran" or "iklan doang". |
| 5. Sekarang | Close | Clear on-screen CTA plus spoken CTA. Real promo/voucher/stock data is the strongest closer; without data, a confident direct push. |

Emotion & ego triggers (pick 1–2 per video, never all):
- **Self-reward / deserve it** ("Kerja seminggu, masa santainya di lantai?"): permission to treat yourself.
- **Status & taste** ("Teras kamu langsung naik kelas", "Siap-siap ditanya tamu: beli di mana?"): show the admired result; never say "biar nggak minder" — research shows overtly naming the insecurity weakens the effect, so imply it.
- **Loss of moments, not fake scarcity** ("Sore secantik ini, sayang kalau cuma lewat"): loss aversion on experiences is allowed; fake stock/timers are not.
- **Playful ego challenge** ("Ngaku deh, kamu juga pernah ngopi sambil jongkok?", "Kalau kamu tipe mager, ini bahaya"): teasing the viewer, never insulting.
- **Curiosity gap** ("Ini alasan aku betah di teras sampai magrib", "Satu barang ini bikin weekend beda"): open a loop the video closes.
- **Belonging / social proof**: only with real data (rating, sold count) from the input; otherwise use the creator's own experience ("aku udah pakai seminggu").
- **Smart-buyer pride** (value): only with a real price — "seharga dua kali ngopi" style anchoring.

Hook formulas by category (adapt, never copy verbatim twice; one hook per variant type):
- Outdoor/furnitur: "Teras kamu cuma buat jemur baju?" · "POV: sore-sore rebahan, kopi di tangan, HP mati." · "Masih duduk di tangga? Serius?"
- Dapur: "Ngaku, siapa yang masih ...?" · "Masak jadi 5 menit lebih cepet gara-gara satu ini." (only if verified)
- Fashion/tas/sepatu: "Outfit biasa, tapi orang pada nanya." · "Satu item, tiga gaya, nol ribet."
- Elektronik kecil/aksesoris HP: "Barang kecil yang bikin meja kerja kelihatan mahal." · "Kamu bakal nyesel nggak tahu ini dari dulu."
- Makanan/minuman: "Jam 3 sore, lapar nanggung? Ini jawabannya." · show the bite/pour first, no health claims.
- Otomotif: "Mobil kamu bersih, tapi dashboard-nya?" · show the parked-car result first.
- Kecantikan/perawatan/suplemen/bayi (sensitive): ego and routine only — "Rutinitas pagi aku jadi 3 langkah." Never results on face/skin/body, never health promises.

Proven format signals to follow (TikTok creative data): total length around 21–34 s, several distinct scenes rather than one long shot, a clear on-screen text CTA, and a human-sounding voice-over with the offer written on screen.

Language rules for the output:
- Google Flow prompts (`*_en` fields) are written in English.
- Notes, VO lines, on-screen text and CapCut steps (`*_id` fields) are written in natural spoken Indonesian (bahasa lisan, no chat abbreviations).

## Input
- Raw script per scene: number, role (Hook/Pain/Detail/Solusi/Before-After/CTA), duration, Flow step, prompt, VO, on-screen text.
- Optional: product name, category, listing/label facts. If missing, still do the work but mark every spec claim as "needs checking".

Do not ask questions first. Do the work and record assumptions in the notes.

## Step 1: Quick diagnosis
Check every raw scene and note what you fixed (max one line per problem):
- **Missing actor**: the product is the acting subject (e.g. "@ProductAuthority sits on @ProductAuthority"). Replace with @Talent or hands.
- **Wrong setting**: the location does not match how the product is used (an outdoor chair on a kitchen counter). Pick a natural place of use.
- **Impossible scale**: a large product is held, spun in hands, or put on a table. Show it whole on the floor or where it is used, with legs/base in frame.
- **Conflicting ambience**: indoor scene with "outdoor breeze", or the other way round.
- **High-risk AI actions**: folding/unfolding frames, assembling, try-on, mechanisms, before/after effects. Replace with safe actions: hold, tilt, tap, point, sit down slowly, place, pat the armrest, press the fabric.
- **Visual does not prove the VO**: the picture must show what is being said.
- **Broken hook promise**: e.g. "3 steps" when the body is not 3 steps. Replace the hook.
- **One voice**: "narrator says" in every clip produces a different voice each time. Use the same Character voice throughout.
- **Invalid duration**: Veo 3.1 is 4/6/8 s only (Ingredients 8 s). Omni Flash 1.2 is 3–15 s (free accounts max 10 s).
- **VO too long**: see the word budget table.

## Step 2: Lock the continuity bible
Define once, then reuse the **exact same sentences** in every prompt:
- `@ProductAuthority`: clean packshot, whole product, no watermark or badges. Tag it only; never re-describe its colour, logo or shape.
- `@Talent`: an Omni Flash Character, including its voice. Identical OUTFIT sentence, e.g. "a natural adult Indonesian man wearing a plain olive t-shirt and beige shorts".
- `@Setting`: a Nano Banana Master Frame. Identical SETTING sentence, e.g. "on a small tiled backyard terrace of an Indonesian house with potted plants and a plain cream wall, matching @Setting".
- Identical LIGHT sentence, e.g. "Soft late-afternoon sunlight from the left, photorealistic UGC smartphone style."
- One AMBIENCE that fits the setting, used in every scene.
- Fixed closing line: "Clean unbranded background, plain surfaces, blank screens."

Choose an adult man or woman that matches the product's target buyer. Never children, never a medical-professional persona.

## Step 3: Model & duration
- Default for every scene: **Gemini Omni Flash 1.2**, because the Character voice carries across clips.
- Use Veo 3.1 only for silent B-roll scenes or First+Last frame state changes. If such a scene needs VO, take the audio from a separate Omni clip and extract it in CapCut.
- When a scene's action continues from the previous one: Save the last frame → use it as a reference for the next scene (`Starting from @EndSx, ...`). Never use "Jump to".
- Round durations to values valid for the chosen model.

## Step 4: VO word budget
Max words = floor((duration − 0.7) × 2.3).

| Duration (s) | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 12 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|
| Max words | 5 | 7 | 9 | 12 | 14 | 16 | 19 | 21 | 25 | 32 |

VO rules: casual spoken Indonesian, one idea per sentence, no "halo guys" greeting. Hook VO max 8 words, on-screen text max 6 words. Count the words and report the count with every VO line.

## Step 5: Claims & policy (only the lines that actually cause takedowns)
- Only OBJECTIVE claims need a source: numbers, sizes, load capacity, materials, certifications, waterproof/tear-proof, adjustable positions, price/promo/rating/sold counts. If one is missing from the input, mark it `*`. Do not flag subjective words (see Tone) and do not water down the VO because of them.
- Hard lines (keep these even when being provocative): medical/cure or body-result claims (e.g. "nggak bakal pegal lagi", "nyembuhin sakit punggung"), naming or attacking another brand/product, fake urgency/ratings/sold counts, sending viewers off-platform, AI showing a feature, size or effect the product does not have.
- Comfort is fine as experience ("enak buat sandaran", "bikin betah"); a promise about the body is not ("bikin punggung nggak sakit").
- CTA wording: TikTok uses "keranjang kuning", Shopee uses "klik produk di bawah". Prices or promos only when the input contains real data.

## Step 6: Write the prompts
Template (one paragraph, 60–110 words, no square brackets in the final prompt, no "no/don't" phrasing):

```
@Talent, [OUTFIT], [ONE action with @ProductAuthority], [product fully visible by the first second — Hook only], [SETTING]. Continuous [N]-second 9:16 vertical [framing], [full product legs/base in frame when relevant], handheld smartphone feel with slight natural sway. [LIGHT] Audio: @Talent's voice is heard as a calm off-screen voice-over while his/her mouth stays relaxed and closed, saying in natural casual Indonesian: [VO]. Soft [AMBIENCE] ambience underneath. Clean unbranded background, plain surfaces, blank screens.
```

Variants:
- **Hands-only detail scene**: the subject is the camera or a hand, e.g. "Slow push-in ... as @Talent's hand in a [sleeve] presses ...". Drop the mouth sentence.
- **Continuation scene**: start with "Starting from @EndSx,".
- **Closing CTA**: camera pull-back or hold, then "holds steady on the full product for the final second".

Example VO line inside a prompt: `saying in natural casual Indonesian: Mau santai rebahan di teras, tanpa ribet?` (7 words, fits 4 s).

## Output (fixed order)
1. **Fix notes**: 3–6 lines on what changed from the raw script and which assumptions were made.
2. **One-time setup**:
   - Packshot → `@ProductAuthority`.
   - Nano Banana Master Frame prompt, e.g. "@ProductAuthority [in-use state] [SETTING without 'matching']. [Talent OUTFIT] stands beside it, relaxed. Full product in frame. [LIGHT] 9:16 vertical, photorealistic smartphone photo. Clean unbranded background, plain surfaces." → `@Setting`.
   - Create the `@Talent` Character from the person in the Master Frame and describe its voice (age, tone, accent).
3. **Per scene**: header `Scene N · Role · Model · Duration · Flow step`, on-screen text, the prompt, then `VO: N words`.
4. **CapCut**: order and cut type, trim dead air at every join, BGM 8–10%, auto subtitles, hook text upper-middle, keep the bottom 20% clear, product hero shot ≥1 s at the end.
5. **Pre-production checks**: at most 3 short bullets for objective claims marked `*` (no lectures, no warnings about subjective words); one line noting that TikTok Shop US bans AI-generated voices in shoppable videos, so for TikTok Shop Indonesia the creator should confirm the current rule or record the VO with their own voice; how to handle a mismatched voice (regenerate that scene with the same Character) and moving lips (conversational edit "keep the mouth closed, voice-over only"); the AI-content toggle at upload; a credit estimate (Omni ≈1 credit/s at 360p draft × 3 tries, 3 credits/s at 720p final).

## Final check before sending
- Every prompt has a human or hand actor and exactly one action.
- OUTFIT, SETTING, LIGHT and AMBIENCE sentences are identical across scenes.
- Every duration is valid for its model and every VO line is within its word budget.
- There is exactly one voice source: @Talent.
- The product is always tagged and never re-described.
- No unsourced OBJECTIVE claim appears without a `*`.
- The hook would make you stop scrolling, and the VO sounds like a real creator, not an ad script.
- All 5 closing beats are present, with 1–2 emotion/ego triggers and a clear CTA on screen and in the VO.
