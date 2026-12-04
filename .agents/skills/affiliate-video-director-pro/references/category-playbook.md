# Category Playbook

Mirrors `CATEGORY_TAXONOMY` in `src/taxonomy_and_formats.py`. If the two disagree, the code wins: update this file.
**S** = sensitive (extra-strict policy, no effect visuals). **HR** = recommend Hybrid Real.

For each category: **AI-safe action** (direct prompt) · **First+Last** (state change, Veo 3.1 Frames) · **Rekam HP** (4 s real clip that carries the proof) · **Never**.

| Category | Flags | AI-safe action | First+Last | Rekam HP (proof) | Never |
|---|---|---|---|---|---|
| Pakaian & fashion | HR | Lift fabric edge to show drape, collar stitching, weave | Folded on table → on hanger | Pinch fabric close-up, spread across real shoulders/chest | AI try-on fit; "pasti pas semua badan" — quote cm from listing |
| Sepatu | — | Quarter turn at eye level: sole profile, stitching, heel | Side profile → sole tread angle | Thumb presses insole, bend outsole | "Anti pegal" as medical claim — talk materials + insole length (cm) |
| Tas & dompet | — | Hold by strap, silhouette + side proportions | Zipped exterior → open main compartment | Open zip, put in a real laptop/book | AI opening multi-compartment zips in one direct prompt |
| Kecantikan & skincare | S, HR | Tilt bottle at shoulder height, light on real label | Capped bottle → one drop on back of adult hand | Drop/spread real texture on own hand by a window, no filter | Face before/after, AI brightening/smoothing, doctor/nakes persona (BPOM 18/2024) |
| Perawatan diri | S, HR | Quarter turn at chest height: size + nozzle | Closed bottle → texture swatch on adult wrist | One pump into real palm | Body/hair/skin before/after by AI; cure claims |
| Kesehatan & suplemen | S, HR | Hold sealed pack, front label readable | Sealed pack beside water → tidy daily setup | Real pack, printed registration number, how to serve | Cure/prevent claims, slimming, doctor/pharmacist persona, BPOM claim not printed on pack |
| Makanan & minuman | HR | Sealed pack on wooden table, warm daylight | Sealed pouch → served portion beside pack | Open real pack, pour/plate, show true texture | Health/diet benefits — talk taste, texture, net weight, ease |
| Dapur | — | Hold over clean counter: grip + inner finish | Lid on → lid resting beside pot | Pour water / lift by handle to show balance | Big flames; stains vanishing instantly |
| Elektronik kecil | — | Hold at chest: buttons, vents, cord | Off on desk → in use position | Press power, record the real sound, no music | Screens with generated numbers — keep screens blank |
| Aksesoris HP | — | In palm: port alignment, size, finish | Case closed → opened beside device | Plug into a real phone, show grip size | Generated phone UI — keep screens blank; compatibility not in listing |
| Furnitur | — | Person beside it: full legs, height scale | Empty corner → furnished corner | Shake frame gently by hand for sturdiness | Cropped legs/base; assembling or folding in one AI clip |
| Outdoor (kursi lipat, tenda) | — | Sit down slowly, pat side support | Upright backrest → reclined (or folded → open) | Fold/unfold the real frame by hand | "folding/unfolding" verbs in a direct prompt |
| Mainan | HR | Adult hands only show rounded edges/pieces, zero children | Boxed set → pieces arranged (adult hands) | Adult hand holds piece to show thickness | Any AI child (Shopee: no AI likeness under 18) |
| Bayi | S, HR | Adult presenter shows soft material + buckle, zero babies | Adult hands show compact storage shape | Adult hands feel fabric and lock the buckle | AI babies/children; medical claims |
| Otomotif | — | Hold accessory in outdoor shade: thickness, clip | Handheld → mounted in parked car | Mount on real helmet/dashboard while parked | Driving while filming; scratches vanishing instantly |
| Umum (other) | — | Hold at chest in daylight: true scale + finish | Front packshot → side detail | Hold real product by a window to show size | Shape, color or unit count different from the cart |

## How to use
1. Classify by product type, not by shop category name. A "masker wajah" is Kecantikan even if the shop lists it under Kesehatan; when two fit, use the stricter one.
2. Copy the AI-safe action into the prompt as the clip's single action (adapt wording, keep it one action).
3. If the script needs the First+Last or Rekam HP proof, add it to the shot list with its Flow step.
4. Put the Never items into your Step 3 policy screen for this video.
5. For S categories: no effect visuals at all, CTA educational unless real promo data, claims only from pack/listing.
