# Review, Fix & Iterate

## 1. Fixing a bad generation (Fix mode)
Change one thing per regeneration so you learn what fixed it. Draft fixes at 360p.

| Symptom | Likely cause | Fix |
|---|---|---|
| Product changes shape/color/label mid-clip | Product re-described in words, or merged multi-angle grid as reference | Remove all product description; tag `@ProductAuthority` only; upload angles as separate references; shorter clip |
| Two or more copies of the product | Grid/turnaround sheet as one reference | Single clean packshot; extra angles as separate refs |
| Seller watermark, promo badge or gibberish text appears | Reference image carries text/badges; screens or packaging invented | Clean packshot in Nano Banana first; end prompt with "Clean unbranded background, plain surfaces, blank screens." |
| Hands deform / extra fingers | Complex hand action | Simpler action from `category-playbook.md` (hold, tilt, tap); move hand further from camera; or Rekam HP |
| Product breaks/bends during action | Physical mechanism asked in a direct prompt | Veo First+Last frame with both states as Nano Banana keyframes, or Rekam HP |
| Voice changes between clips | New generation without voice continuity | Omni: same Character every clip. Veo: every talking clip as Ingredients with the same `@Voice` (use the saved frame as an ingredient, not as a start frame); never talk in Extend. Or switch to real voice/TTS |
| Lip-sync drifts / words cut off | VO over budget | Cut to ≤2.3 words/s and end ≥0.7 s before the cut; J-cut in CapCut |
| Speech in a B-roll clip | `Audio:` line missing | Add "Audio: soft room tone only." |
| Avatar looks different each clip | Different face refs or outfit wording | Same `@me` image and identical outfit sentence in every clip, or Omni Characters |
| Looks like a studio ad | Tripod + perfect light wording | "handheld smartphone feel with slight natural sway", real Indonesian home setting, window light |
| Seam jump between clip A and B | Clip B not started from A's last frame | Save frame on A's final frame → B start frame; cut on motion; cover with B-roll |
| Omni almost right | Small issue only | Use a conversational edit ("make the kitchen brighter", "she holds it lower") instead of regenerating |

## 2. Reviewing a user's script, prompt or video (Review mode)
1. Run the fast red-flag scan in `qc-scorecard.md` first; report any BLOCKED item at the top.
2. Score the full table.
3. Give the top 3 fixes ranked by impact on sales, each as a ready-to-paste rewrite (VO line, text, or prompt).
4. For a finished video: check the first 3 s frame by frame (product visible by 1 s? motion? text ≤6 words?), the CTA words for the platform, and that the cart product is the same variant.

## 3. Batch variations (Batch mode)
Platforms treat near-identical videos as repeated content. For N videos of one product, build a matrix and change ≥3 variables per video, always including **hook type** and at least one of **format** or **duration**.

| Variable | Video 1 | Video 2 | Video 3 |
|---|---|---|---|
| Format | Problem→Solution | 3 Alasan | ASMR Detail |
| Hook type | Pain mirror | Specific number | Pattern interrupt |
| Duration | 15 s | 24 s | 12 s |
| Setting / light | Kitchen, morning | Teras, sore | Desk, lamp |
| Camera | Handheld sway | Static tripod | Top-down |
| Talent | Avatar | Faceless hands | Real voice + hands |
| Ending gesture | Taps product | Places on table | Slow turn |

Rewrite the VO for each video; do not reuse more than one sentence. Post them on different days (`upload-captions.md`).

## 4. Reading performance (Diagnose mode)
Ask for: views, 3-s hold/retention, average watch time or completion, product clicks (CTR), orders (CVR), and whether the video was AI-only, Hybrid or real. Fix the earliest weak stage first.

| Weak stage | Signal | What to change next |
|---|---|---|
| Distribution | Very low views from the start, or a violation notice | Policy check, AI label/toggle, duplicate content, posting limit — before any creative change |
| Hook | Low 3-s hold | New hook type; product visible at frame 0; stronger motion; shorter text hook |
| Body | Holds 3 s, then drops | Cut words, faster pacing, one feature fewer, add a visual proof per feature |
| Click | Watched but few clicks | Clearer CTA with platform words; show the price/variant; pinned comment with specs |
| Order | Clicks but few orders | Mismatch between video and listing (variant, price, photos); objection unanswered — make a Balas Komentar video |

Benchmarks vary by category and account; compare against the account's own last 10 videos rather than fixed numbers. Test one variable at a time across 2–3 videos before concluding. Log AI-only vs Hybrid commission results separately — the Hybrid share is the hedge if AI-labelled videos earn less.
