# QC Scorecard (deliver only ≥70 and no BLOCKED)

| Area | Points | Full marks when |
|---|---|---|
| Compliance | 20 (gate) | Zero hard-stop patterns; AI label noted. Any BLOCKED = score 0, do not deliver |
| Claim truth | 15 | Every number/spec in VO, text, caption is in the ledger as verified |
| Hook | 20 | 3 variants of different types; motion + product visible by 1 s; no greeting |
| Benefit clarity | 15 | ≤3 features, each Feature→Benefit→Proof; viewer can say why to buy in one sentence |
| Duration & lip-sync fit | 10 | Duration valid for the chosen Flow model; ≤2.3 words/s (8 s ≈ 18, 15 s ≈ 34 words); one audio source |
| Originality & UGC feel | 10 | Differs from last videos of the same product in ≥3 variables; handheld/real context; no studio stiffness |
| CTA | 10 | Correct platform words; uses only real promo data; specific next step |

Report as a table with score, reason, and the fix for any area below full marks.

## Fast red-flag scan
- [ ] "Halo guys" / title reading in first 3 s
- [ ] Any claim without a source
- [ ] Other brand or "produk lain" criticized
- [ ] Before/after effect in a sensitive category, or AI showing a result
- [ ] Duration not supported by the chosen Flow model (Veo >8 s; Omni >15 s)
- [ ] Visual prompt shows an effect on face/skin/body, a child, or a doctor persona
- [ ] "Jump to" or "no/don't" negatives in the prompt
- [ ] Two voices (Veo dialogue + VO)
- [ ] Same ending gesture/setting as the previous video of this product
- [ ] Product in any frame differs from the packshot (shape, color, unit count, variant) or appears twice
- [ ] Reference image has a seller watermark, promo badge or merged multi-angle grid
- [ ] Talking clip on Veo built with Frames to Video or Extend (voice will change)
- [ ] VO line without a word count, or over 2.3 words/s
- [ ] `riset_web` claim used in VO, text, caption or pinned comment
- [ ] Category "Never" item from `category-playbook.md` present
- [ ] Same caption on TikTok and Shopee
