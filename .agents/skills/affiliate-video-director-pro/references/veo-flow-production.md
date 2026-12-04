# Google Flow Production (Gemini Omni Flash 1.2 + Veo 3.1)

Verify current model limits and credit costs in Flow Help before large batches; capabilities changed several times in 2026.

## Model choice
| Need | Model in Flow | Why |
|---|---|---|
| Avatar talking 10–15 s with product | Gemini Omni Flash 1.2 | 3–15 s per generation, character/product/style references, Characters with voice, edit by follow-up prompt |
| Exact state change (open cap, unzip, recline) | Veo 3.1 Fast/Quality, Frames First+Last | Locks both end states |
| Quick continuation of an 8 s Veo clip | Veo Extend (runs on Lite) | Fast, lower quality |
| Clean packshot, Master Frame, keyframes | Nano Banana (Flow image) | Cheap, fixes refs before video |

## Credits (planning numbers from `config.yaml`; verify in Flow before big batches)
| Model | 360p draft | 720p final |
|---|---|---|
| Omni Flash 1.2 | ≈1 credit/s | 3 credits/s for the first 10 s, 6 credits/s after → 10 s ≈ 30, 15 s ≈ 60 |
| Veo 3.1 Fast | ≈10 / clip | ≈20 / clip |
| Veo 3.1 Quality | ≈40 / clip | ≈100 / clip |

Free accounts: Omni capped at 10 s. Budget rule: draft every clip at 360p (expect 2–3 tries), upscale only the winner. A 15 s Omni video ≈ 3 × 15 + 60 ≈ 105 credits; a Veo Fast A+B video ≈ 3 × 2 × 10 + 2 × 20 ≈ 100. State the estimate in the Ringkasan. 10 s instead of 15 s on Omni halves the final cost.

## Veo 3.1 feature matrix in Flow (check Flow Help "models & supported features" — it changes)
| Flow feature | Lengths | Model notes | Use it for |
|---|---|---|---|
| Ingredients to Video (product + avatar refs) | **8 s only** | Fast / Quality | Talking avatar with product; Clip A of every video |
| Frames to Video — First frame | 4 / 6 / 8 s | Lite, Fast, Quality | Continue from a saved last frame **without dropping quality** |
| Frames to Video — First + Last | 4 / 6 / 8 s | Fast, Quality | State changes: open cap, unzip, recline, before→after layout |
| Text to Video | 4 / 6 / 8 s | all | Pure lifestyle/B-roll without product close-ups |
| Extend | 8 s source only, ~7 s added | **runs on Veo 3.1 Lite** | Quick continuation; expect lower quality than a Quality/Fast clip |
| Voice reference `@Voice` | Ingredients generations only | 1 per generation; **not** carried by Extend; cannot be added to Frames to Video | Same avatar voice across Veo talking clips — so every talking clip must be an Ingredients clip |
| Image (Nano Banana Pro, Flow default) | — | — | Master Frame, keyframes, storyboard grid |

## Duration math
- Veo 3.1: one generation = 4, 6 or 8 s; anything with Ingredients is 8 s. Omni Flash 1.2: 3–15 s.
- Talking clip of 8 s: VO ≤ 16–18 words, last word ends ≥0.7 s before the cut.
- 15–16 s video on Veo, best quality, B is B-roll/demo: Clip A (Ingredients, 8 s, talking) → pause on last frame → **Save frame** → Clip B (Frames to Video, first frame = saved frame, 8 s, ambience only or VO laid in CapCut) → join in Scenebuilder/CapCut.
- 16 s on Veo where **both clips talk**: Clip A (Ingredients + `@Voice`) → Save frame → Clip B also as **Ingredients** (saved frame + `@ProductAuthority` + `@Voice`), not Frames to Video — Frames to Video cannot take a voice reference. Or use Omni Characters, or real voice/TTS over both clips.
- 15 s video on Veo, fastest: Clip A (8 s) → **Extend** (Lite, ~7 s). Use only when the extension is B-roll without speech (voice is not carried by Extend).
- 15 s in one take is fine on Omni Flash 1.2; never ask Veo 3.1 for more than 8 s.
- "Jump to" no longer exists in Flow Help: use Save frame as image → start frame or ingredient, then arrange in Scenebuilder.

## References
- `@ProductAuthority`: clean packshot, plain background, whole product incl. base/legs, readable label, no seller watermark or promo badges. Upload extra angles as separate references when the model allows (a merged grid can make the video show several products).
- `@me`: one clear, front-lit face photo of the avatar; same outfit note every clip.
- Storyboard-first (Nano Banana keyframes → Frames to Video) for complex shapes, multi-clip videos, or any start/end state change.

## Prompt structure (English, 40–70 words for talking clips, 25–40 for B-roll)
`Subject + reference tags` → `one specific action` → `setting` → `camera + framing` → `light + style` → `Audio:` line → negatives.

Example talking clip (8 s, Veo lip-sync strategy):
> @me Indonesian female presenter holds @ProductAuthority at chest height and taps its lid twice while speaking to camera, in a bright small Indonesian kitchen. 9:16 vertical medium close-up, handheld smartphone feel with slight natural sway. Soft window daylight, photorealistic UGC. Audio: she says in natural casual Indonesian: Sebelum beli tumbler, cek tutupnya dulu, yang ini rapat dan nggak rembes. Quiet kitchen ambience only. Clean unbranded background, plain surfaces, blank screens.

Example B-roll (real-voice or TTS strategy):
> Slow macro push-in on @ProductAuthority standing on a light wooden table as a hand turns it a quarter turn, revealing its side. 9:16, shallow depth of field, morning window light, photorealistic. Audio: soft room tone only. Clean unbranded background, plain surfaces, blank screens.

## Omni Flash 1.2 prompts (single take up to 15 s)
Omni handles longer clips, so the prompt must carry the order of beats. Write the beats in sequence with rough timings, one action per beat, and keep the whole spoken line within the word budget (10 s ≤ 23 words, 15 s ≤ 34).
Structure: `references + Character` → `setting, camera, light, style` → `Beat 1 (0–3 s) … Beat 2 … Beat 3 …` → `Audio:` with the full line in `says:` → positive clean-frame ending.

Example (12 s, Omni Character voice):
> @me as an Indonesian woman in a plain sage t-shirt, with @ProductAuthority, in a bright small Indonesian kitchen. 9:16 vertical, handheld smartphone feel with slight natural sway, soft window daylight, photorealistic UGC. Beat 1, first 3 seconds: she lifts @ProductAuthority into frame and taps the lid twice. Beat 2: she tilts it toward camera to show the lid seal. Beat 3, last 3 seconds: she sets it on the counter and smiles at camera. Audio: she says in natural casual Indonesian: Sebelum beli tumbler, cek tutupnya dulu. Yang ini ada karet tebal di tutupnya, jadi rapat. Detail ukurannya aku taruh di komentar ya. Quiet kitchen ambience. Clean unbranded background, plain surfaces, blank screens.
(22 words ≈ 9.6 s of speech — fits 12 s with buffer. "Karet tebal" must be visible on the packshot or in the listing.)

- Create the avatar once as a **Character** (face + voice) and reuse it for every clip and every video of that persona.
- For a variant video, prefer a conversational edit only for setting/light/outfit; the hook, VO and duration must still change (see Batch matrix in `review-fix-iterate.md`).
- If beats come out of order or merged, split into two shorter Omni clips (e.g. 7 s + 8 s) chained by Save frame.

## Rules
- Tag, do not re-describe color, label text, logo or parts already in `@ProductAuthority`.
- One action per clip. Prefer small hand actions over full-body travel.
- Google's prompt guide advises against "no/don't" phrasing: describe what you want ("clean unbranded background, blank screens") instead of listing negatives.
- Dialogue: name the speaker and use `says:` then the line; audio in its own sentence.
- No square brackets, no brand names of other products.
- Specify "Indonesian" for people and settings; avoid Western descriptors.
- Never show the promoted product broken, leaking, dirty or deformed.

## Action risk levels
| Risk | Examples | How to shoot |
|---|---|---|
| Low (AI OK) | hold, tilt, tap, point, sit down slowly, place on table, pour, drop serum on back of hand, slow turn on table | Direct Veo prompt |
| Medium | open a cap, unzip, press pump, adjust a strap | Veo First+Last frame with both states as Nano Banana keyframes, or real footage |
| High | fold/unfold, assemble, wear/try-on fit, mechanisms, before/after of effect | Real phone footage, or skip |

## Variation between videos (originality)
Rotate at least 3 of: setting, time of day light, camera move (handheld sway / push-in / static tripod / top-down), framing, outfit, hook type, ending gesture, music. Log what was used per product.

## Audio strategies (pick one per video)
| Strategy | Veo `Audio:` line | Finishing |
|---|---|---|
| Omni Character voice | dialogue via `says:` + ambience, no music | Same Character every clip; BGM 8–10% |
| Veo lip-sync + `@Voice` | dialogue + ambience, no music; every talking clip is Ingredients | Add BGM 8–10% in CapCut |
| Real voice (recommended) | ambience only, no speech | Record VO on phone, auto-caption |
| TTS | ambience only, no speech | Import MP3 + SRT, label as AI |

## CapCut finishing
- Hook text in the upper-middle safe zone; keep bottom 20% and right edge clear of UI.
- Cut dead air at clip joins; J-cut audio across the A/B seam if lip-sync drifts.
- Subtitles always on; numbers in digits on screen, spelled naturally in VO.
- End frame: product hero ≥1 s.
