# Affiliate AI Video Director — Google Flow Playbook (Omni Flash 1.2 & Veo 3.1)

Rujukan produksi resmi berdasarkan skill tunggal [affiliate-video-director-pro](../.agents/skills/affiliate-video-director-pro/SKILL.md) dan daftar sumber kebijakan [POLICY_SOURCES.md](POLICY_SOURCES.md).

---

## 1. Pilihan Model Google Flow & Matematika Durasi

| Kebutuhan Produksi | Model di Google Flow | Durasi Valid & Catatan |
| :--- | :--- | :--- |
| **Avatar bicara 10–15 detik bersama produk (Default)** | **Gemini Omni Flash 1.2** (`omni_1_2`) | **3–15 detik** (langkah 1 detik), mendukung multi-referensi bersih, *Characters* dengan suara konsisten, serta edit percakapan. *(Tips hemat kredit: 10 detik ≈ 30 kredit, 15 detik ≈ 60 kredit di 720p; mulai dari draft 360p lalu upscale pemenang.)* |
| **Transisi perubahan kondisi presisi (buka tutup, resleting, posisi sandaran)** | **Veo 3.1 Fast / Quality** (`veo_3_1_fast` / `veo_3_1_quality`) | **Frames First + Last**: **4 / 6 / 8 detik**. Mengunci kondisi awal dan akhir tanpa deformasi. |
| **Rantai multi-klip kualitas penuh di Veo 3.1** | **Veo 3.1** | Klip A (*Ingredients*, **8 detik**) → pause di frame terakhir → klik **`Save frame`** → Klip B (*Frames to Video*, *Start frame* = frame tersimpan, **4 / 6 / 8 detik**) → susun di **Scenebuilder**. |
| **Kelanjutan cepat 1 klik** | **Veo Extend** (`veo_3_1_lite`) | Hanya dari klip sumber 8 detik (+~7 detik), berjalan di *Veo 3.1 Lite* (cocok untuk B-roll cepat). |
| **Membersihkan packshot / Keyframe Storyboard** | **Nano Banana** (Flow Image) | Murah & cepat untuk membersihkan latar produk atau membuat *Contact Sheet Grid* sebelum animasi. |

---

## 2. Empat Gerbang Direktur (`affiliate-video-director-pro`)

1. **SAFE (Anti-Banned Indonesia):**
   - Tanpa pembandingan merendahkan produk/merek lain (diganti menjadi **Kriteria memilih sebelum membeli**).
   - Tanpa `Before vs After` atau efek perubahan wajah/kulit/tubuh dengan AI pada kategori sensitif.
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
