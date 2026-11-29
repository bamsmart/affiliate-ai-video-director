# Affiliate AI Video Director — Google Flow Playbook (Anti-Halu & Added-Value)

Standar resmi gabungan dua skill workspace ([affiliate-ai-video-director](../.agents/skills/affiliate-ai-video-director/SKILL.md) dan [ugc-director-prompt-studio](../.agents/skills/ugc-director-prompt-studio/SKILL.md)) yang tertanam langsung di aplikasi untuk **Laptop Studio (2-Kolom)** maupun **Mobile HP (1-Kolom)**.

---

## 1. Mode Default (Tercepat — 1× Copy-Paste `15 Detik Utuh` dengan Suara & Avatar)

1. **Siapkan 2 Foto Utama:**
   - **Foto Produk (`@ProductAuthority`):** Bisa upload 1 foto utuh **atau 2–4 foto multi-sudut** (depan, serong 45°, samping, belakang) yang otomatis digabung aplikasi menjadi **1 lembar *Product Turnaround Sheet*** di Slot 1 sehingga AI memahami bentuk 3D produk tanpa menghabiskan slot Avatar!
   - **Foto Avatar Anda (`avatar_photo.jpg` / `@me`):** Upload **1 kali saja** di aplikasi (tersimpan otomatis) agar wajah presenter Indonesia konsisten di Slot 2.
2. **Pilih Mode Output Prompt di Aplikasi:**
   - **`15 detik utuh` (Default):** Menggabungkan naskah Hook → Solusi Produk → Before vs After + CTA menjadi satu kalimat kontinu dengan instruksi `"no looping"`, sehingga saat Google Flow diset ke **15s** Avatar/VO bicara penuh 15 detik tanpa mengulang.
   - **`Ultimate Per-Beat (Fleksibel 3s/5s/8s/5s/3s)`:** Memecah prompt per adegan mengikuti panjang naskah secara alami (mis. **Hook Killer-Feature `~3s`**, **Painful & Kelemahan Produk Lain `~5s`**, **Solution & Bedah Fitur `~8s`**, **Before vs After `~5s`**, dan **CTA Variatif Anti-Klise `~3s`**) tanpa memaksa semuanya seragam 5 detik.
   - **`8 detik`:** Mengeluarkan prompt khusus Adegan 1 untuk klip pendek 5–8 detik per adegan Veo.
3. **Menyambung ke Adegan Berikutnya Langsung di Google Flow (Agar Produk Tetap Konsisten):**
   - Gunakan tombol **`Extend`** di akhir klip Scene 1, **ATAU** jeda (*Pause*) klip Scene 1 di frame terakhir → arahkan kursor lalu klik **`Save frame`** bawaan Google Flow → pasang sebagai **`Start frame`** Scene 2.
4. **Eksekusi di Google Flow (`Videos 9:16`):**
   - Unggah Foto Produk + Foto Avatar di menu **`+`**, **1× Copy-Paste** kotak prompt utama (bisa direvisi instan lewat **`Edit cepat naskah suara (0 kuota AI)`** bila perlu ubah 1–2 kata), atur durasi **15s**, lalu klik **Generate** → video langsung keluar dengan wajah Avatar, gerak bibir sinkron, dan suara Bahasa Indonesia.

---

## 2. Dua Lapisan Storyboard (Kompetitif + Anti-Halu)

| Lapisan Storyboard | Status | Tugas Utama |
| :--- | :--- | :--- |
| **Storyboard Narasi** | **Selalu Aktif** (`15s` 1× Copy-Paste, `Ultimate 5-Beat`, maupun `7-Scene Bedah Fitur`) | Menggerakkan naskah dengan pola **Hook Killer Feature (`~3s`) → Painful & Kelemahan Produk Lain (`~5s`) → Solution Bedah Fitur (*Feature → Benefit → Proof*, atau `1 Fitur = 1 Beat` di mode 7 scene) → Before vs After Aman (`~5s`) → CTA Variatif Anti-Klise (`~3s`)**, serta menyinkronkan fitur di VO ke arah gestur/sudut kamera aman di prompt Google Flow tanpa membuang spek angka mentah ke prose visual. |
| **Storyboard Visual Grid** (`Nano Banana` → `Auto-Split ZIP` → `Frames to Video`) | **Opsional di Mode Pro** | Untuk produk berbentuk rumit (kursi lipat, tas multi-saku, gadget) atau video panjang banyak sudut agar siluet, kaki, dan logo terkunci ~95%+ sebelum dianimasikan. |

---

## 3. Rumus 6 Bagian Google Flow + Aturan Emas Anti-Halu

```text
[Subjek & Detail Fisik (@me + @ProductAuthority)] + [Aksi Spesifik] + [Lingkungan/Latar] + [Gerakan Kamera & Sudut] + [Pencahayaan & Gaya Visual] + [Instruksi Audio di kalimat terpisah]
```

*(Prompt gerak dasar `flow_prompt_en` dijaga `<= 35` kata, lalu prompt siap pakai otomatis menyusun 6 bagian di atas lengkap dengan dialog/ambience di kalimat `Audio:` terpisah.)*

**Contoh Output 6 Bagian Siap Tempel (Kursi Outdoor `15s`):**
> `Featuring @me Indonesian male presenter sits comfortably on @ProductAuthority facing the camera with face and lip movements clearly visible, shifting naturally from leaning slightly forward with relatable empathy (0-4s), to confidently patting its sturdy side support to show stability (4-10s), to leaning back comfortably with satisfied before-and-after relief and gesturing subtly toward the bottom-left screen (10-15s), set in a sunlit Indonesian outdoor patio terrace with soft natural bokeh. Single continuous 15-second 9:16 vertical medium shot with smooth pacing and no looping, smooth continuous dolly-in shot. Warm afternoon outdoor light, photorealistic UGC smartphone style. Audio: Speaks continuously in a natural native Indonesian voice and accent at a relaxed conversational pace: '...'. Clean isolated dialogue audio, no background music, subtle natural outdoor breeze ambience only. No text overlays, no additional logos, no readable screens.`

- **Tag Langsung, Jangan Deskripsikan Ulang:** Panggil `@ProductAuthority` dan `@me` berdiri sendiri (dipisah spasi, bukan `(@me)`). Dilarang menulis ulang warna botol, tutup, kaki kursi, atau teks logo.
- **Hindari Kata Kerja Pemicu Halusinasi:** Dilarang `walks toward`, `picks up`, `opens the door`, `folding`, `unfolding`, `collapsing`, `morphing`.
- **Dilarang Menampakkan Produk Rusak:** Jangan pernah memvisualisasikan produk yang dipromosikan dalam keadaan patah, bocor, robek, atau goyang — bangun kontras *Before vs After* secara aman dan jujur.
- **Tanpa Kurung Siku & Kutip Ganda:** Bebas `[...]` dan `"` agar model tidak merender teks liar ke dalam frame.
- **Audio & Lip-Sync Kualitas Komersial:** Prompt default `15 detik utuh` & `8 detik` menyesuaikan jarak bidik & gestur per kategori (*Medium Shot* + aksi duduk/tepuk sisi penyangga untuk kursi/furnitur/tas; *Medium Close-Up* untuk skincare/tumbler/gadget), menyinkronkan *ambience* audio ke lokasi (`outdoor breeze` vs `indoor room`), memangkas pengulangan VO, menormalisasi singkatan & satuan (`yg` -> `yang`, `150kg` -> `150 kg`, `5%` -> `5 persen`), dan memastikan `@me` serta `@ProductAuthority` hanya disebut sekali (nol duplikasi).
- **Kepatuhan Otomatis (Auto-Sanitize) & Platform:** Klaim level `BLOCKED` otomatis diperhalus ke bahasa aman beserta prompt suaranya, akhiran memakai `No text overlays, no additional logos, no readable screens.`, CTA patuh platform (`Keranjang Oranye` / `Keranjang Kuning` / `cek keranjang di bawah`), dan wajib aktifkan label **"Konten Buatan AI"** saat unggah.
