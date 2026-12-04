# Affiliate AI Video Director — Google Flow Playbook (Prompt per Scene)

Rujukan produksi resmi berdasarkan skill tunggal [affiliate-video-director-pro](../.agents/skills/affiliate-video-director-pro/SKILL.md) dan daftar sumber kebijakan [POLICY_SOURCES.md](POLICY_SOURCES.md).

---

## 1. Struktur Scene & Batas 15 Detik

Google Flow membatasi **satu kali generate maksimal 15 detik**, jadi video affiliate dibuat **per scene**: setiap scene punya prompt sendiri, di-generate terpisah dengan ingredient yang sama (`@ProductAuthority`, dan `@me` bila Avatar), lalu disusun berurutan di CapCut. Aplikasi tidak memilih model AI apa pun — prompt berlaku untuk model video apa saja yang tersedia di Flow saat itu.

**6 unsur wajib di setiap video:**

| Unsur | Isi | Visual aman |
| :--- | :--- | :--- |
| **Hook** | Kalimat pembuka <=8 kata, tanpa "Halo guys" | Produk terlihat di detik 0–1 |
| **Pain Point** | Keluhan harian yang relatable, ringan | Situasi berantakan/terburu-buru, tanpa cerita sedih karangan & tanpa merek lain |
| **Detail Produk** | 1–2 fitur terverifikasi dari Claim Ledger | Makro/close-up detail asli produk |
| **Solusi** | Fitur -> manfaat harian -> bukti | Satu aksi pemakaian berisiko rendah |
| **Before-After** | Kontras **situasi/rutinitas** (ribet -> praktis, berantakan -> rapi) | Tanpa hasil di wajah/kulit/tubuh; kategori sensitif = tangan + meja saja |
| **CTA** | Ajakan ke keranjang; urgensi hanya dari data promo nyata | Hero shot produk + gestur penutup |

**Pilihan struktur (semuanya memuat 6 unsur):**

| Struktur | Susunan scene | Kapan dipakai |
| :--- | :--- | :--- |
| **6 scene (default)** | Hook · Pain · Detail · Solusi · Before-After · CTA | Paling mudah dikontrol, 1 unsur per prompt |
| **4 scene** | Hook+Pain · Detail · Solusi+Before-After · CTA | Lebih ringkas, tetap ada scene detail khusus |
| **3 scene** | Hook+Pain · Detail+Solusi · Before-After+CTA | Paling sedikit generate; tiap scene memakai pembagian detik (`0-5s`, `5-12s`) di dalam prompt |

**Cara membuat tiap scene di Google Flow:**
- `New Scene` (default): generate terpisah dengan ingredient yang sama.
- `Save frame -> Start frame`: mulai dari frame terakhir scene sebelumnya (sambungan paling mulus).
- `First + Last Frame`: kunci kondisi awal & akhir (buka-tutup, posisi produk, before-after).
- `Real Phone Clip`: rekam HP asli untuk bukti otentik (mode Hybrid Real).

Durasi tiap scene 3–15 detik, dihitung otomatis dari panjang VO (maks **2,3 kata/detik**). Bila durasi persis tidak tersedia di Flow, pakai durasi terdekat lalu rapikan di CapCut.

---

## 2. Empat Gerbang Direktur (`affiliate-video-director-pro`)

1. **SAFE (Anti-Banned Indonesia):**
   - Tanpa pembandingan merendahkan produk/merek lain (diganti menjadi **Kriteria memilih sebelum membeli**).
   - Unsur Before-After hanya kontras situasi/rutinitas; tanpa efek perubahan wajah/kulit/tubuh dengan AI (kategori sensitif: tangan + meja saja).
   - Tanpa cerita krisis/kesedihan fiktif, tanpa persona tenaga kesehatan/dokter (BPOM 18/2024), dan tanpa anak `<18` tahun di visual AI (Shopee Video ID).
   - Bila terdeteksi status `BLOCKED`, penyalinan prompt dikunci sampai diperbaiki.
2. **TRUE (Claim Ledger & Karantina Web):**
   - Hanya fakta berstatus `VERIFIED` (`label_foto`, `listing`, `catatan_user`) yang boleh masuk ke naskah VO. Snippet riset web dikarantina sebagai `perlu dicek user`.
3. **WATCHABLE (UGC Asli & Mesin Variasi):**
   - Tempo bicara maksimal **2,3 kata/detik** (8 detik <= 18 kata, 15 detik <= 34 kata, selesai >= 0,7 detik sebelum cut).
   - Selalu menghasilkan **3 varian Hook berbeda tipe** (produk terlihat di detik pertama, tanpa sapaan *"Halo guys"*).
   - Rotasi otomatis atas **12 format UGC, tipe hook, durasi, lokasi, kamera, outfit, dan gestur akhir** dengan penjaga keunikan lintas sesi.
4. **SELLS (Feature → Benefit → Proof & Data-Backed CTA):**
   - Maksimal 3 fitur di VO, sisanya dirangkum rapi di **Pinned Comment**.
   - Urgensi/stok dan *social proof* hanya aktif bila data promo nyata diisi; selebihnya memakai CTA edukatif netral menuju `Keranjang Oranye` / `Keranjang Kuning`.

---

## 3. Struktur Prompt Resmi Google Flow & Akhiran Positif

```text
Featuring [Subjek + @ProductAuthority (& @me Indonesian presenter)] + [1 Aksi Aman Kategori], set in [Lokasi Indonesia]. Continuous [Durasi]-second 9:16 vertical [Framing], [Kamera]. [Pencahayaan], photorealistic UGC smartphone style. Audio: [1 Strategi Suara Konsisten: format says: ATAU ambience ruangan saja]. Clean unbranded background, plain surfaces, blank screens.
```

- **Satu Sumber Suara Saja:** Pilih salah satu per video (`Dialog Flow says:`, `Flow Character Voice`, `@Voice Reference`, `Suara Asli HP`, atau `TTS CapCut`) — pantang menggabungkan dua suara.
- **Referensi Bersih Terpisah:** Saat mengunggah 2+ sudut foto produk, aplikasi mengekspor setiap sudut sebagai file referensi bersih tersendiri (`ProductAuthority.jpg`, `ProductAuthority_angle_2.jpg`, ...) agar AI tidak menampilkan beberapa produk kembar dalam satu frame.
- **Deskripsi Positif:** Mengikuti panduan resmi Google, akhiran prompt menggunakan kalimat positif `Clean unbranded background, plain surfaces, blank screens.` tanpa daftar kata negatif.
