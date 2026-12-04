# Audit Video Director V3 — Riset Mendalam 3 Putaran & Task Improvement

> **Status:** dokumen ini **menggantikan** `VIDEO_DIRECTOR_AUDIT_V2.md`. Beberapa asumsi V2 sudah usang (lihat Putaran 3).
> Tanggal: 4 Des 2026 · Basis kode: commit `f572bc9` · Platform produksi: **Google Flow** (Gemini Omni Flash 1.2, Veo 3.1, Nano Banana)

## Ringkasan eksekutif

1. **Aplikasi masih "berbicara" ke Flow versi lama.** Prompt ditulis untuk Veo 3.1 dan memakai tombol *Jump to*. Padahal Flow sekarang punya **Gemini Omni Flash 1.2**: klip 3–15 detik, *Characters* (visual + suara), dan edit percakapan. Satu prompt untuk semua model membuat hasil video tidak konsisten.
2. **Formula naskah & visual bawaan melanggar aturan AIGC TikTok Shop Indonesia.** Contohnya "before-and-after relief" pada avatar AI untuk skincare dan beat "Kelemahan Produk Lain". Gerbang compliance tetap menyatakan **SAFE** (dibuktikan dengan eksperimen di Putaran 2).
3. **"Variasi" yang dihasilkan hampir kembar.** 3 varian demo mirip **93%** dan memakai 43 kata VO yang sama. Ini berisiko dianggap konten berulang oleh Shopee maupun TikTok.
4. **Model LLM perencana sudah menua.** `gemini-2.5-*` sempat mengembalikan 404 dan sudah dijadwalkan pensiun. Saat model utama gagal, aplikasi diam-diam jatuh ke model gratis yang kecil, sehingga analisis produk melemah.
5. **Ada bug anti-duplikat lintas sesi.** Di sesi berikutnya atau setelah reset proyek, riwayat hook dicari berdasarkan *catatan user*, bukan nama produk. Bila catatan kosong, hook lama produk itu tidak ikut dikirim ke AI.

---

## Metode

| Putaran | Fokus | Sumber |
|---|---|---|
| 1 | Riset eksternal: kebijakan TikTok Shop ID & Shopee Video ID, BPOM, Komdigi, kemampuan Google Flow terkini, praktik hook/konversi | Halaman resmi Tokopedia/TikTok Seller Center ID, Shopee Help ID, BPOM, Google Flow Help, blog Google |
| 2 | Bedah kode yang belum diaudit (`service.py`, `llm_client.py`, `knowledge_enricher.py`, `image_prep.py`, `history_store.py`, `app.py`) + **eksperimen** menjalankan engine dengan mode demo | Repo lokal, `pytest` (40 passed) |
| 3 | Uji silang: verifikasi ulang klaim V2, cari celah yang belum tercakup, lihat dari sudut pandang reviewer platform, pembeli, operator, dan biaya kredit Flow | Gabungan Putaran 1–2 |

---

## Putaran 1 — Temuan eksternal

### A. Kebijakan platform (Indonesia)
| Fakta | Implikasi ke aplikasi |
|---|---|
| TikTok Shop by Tokopedia (diperbarui 21/10/2026, berlaku Indonesia) menetapkan 3 aturan AIGC: (1) visual AI harus sesuai produk asli — warna, ukuran, bahan, fitur, bentuk, berat; (2) **dilarang memalsukan hasil pemakaian**, termasuk lewat avatar AI; (3) **dilarang mengarang cerita sedih/krisis** agar orang membeli | Hapus visual "before-after relief" dan efek di wajah/kulit. Narasi emosional tidak boleh berupa cerita fiktif. Wajib ada pengecekan kesesuaian produk |
| TikTok Shop ID mewajibkan label AIGC; konten yang menyesatkan atau meniru orang lain dilarang | Langkah label harus menjadi checklist wajib |
| Kebijakan Konten TikTok Shop (19 Mar 2026) melarang klaim berlebihan, klaim menyesatkan kesehatan/kecantikan, **pembandingan produk**, dan klaim harga menyesatkan; pelanggaran affiliate bisa menghukum toko yang tertaut (AHR) | Beat "Kelemahan Produk Lain" harus dihapus. Seller bisa memutus kerja sama dengan affiliate yang sering melanggar |
| TikTok Shop: posting ≥5 video **non-interaktif** dalam 7 hari memicu Content Posting Limit — hanya 7 video bertautan produk per 7 hari | Perlu perencana posting dan campuran konten yang "interaktif" (wajah/suara nyata) |
| Shopee Video ID: label wajib lewat toggle **"Konten Dihasilkan AI"** (caption/hashtag tidak menggantikan). Dilarang: deepfake tanpa izin, kemiripan AI siapa pun **di bawah 18 tahun**, info produk palsu. Sanksi: visibilitas dibatasi hingga akun ditangguhkan | Perlu gerbang izin wajah avatar, larangan anak AI, dan checklist toggle |
| Shopee Video: dilarang memposting banyak konten di hari yang sama atau konten berulang yang sama durasi & konteksnya | Variasi tidak cukup dengan ganti latar; durasi, konteks, dan format juga harus berbeda |
| Shopee SG/MY menyebut komisi dimatikan untuk konten berlabel AI; halaman Indonesia **tidak menyebut** hal ini | Risiko bisnis yang perlu dipantau. Hybrid Real (footage asli + AI) menjadi lindung nilai |
| BPOM (Peraturan No. 18/2024): iklan & testimoni kosmetik dilarang diperankan tenaga kesehatan/medis; klaim harus benar, jujur, dan dapat dibuktikan | Larang persona AI "dokter/apoteker/ahli kulit" dan klaim di luar fungsi kosmetik |
| Komdigi sedang menyiapkan Permen label konten AI; video Omni membawa watermark SynthID yang bisa dideteksi | Video AI yang tidak dilabel makin mudah terdeteksi. Label adalah keharusan |

### B. Kemampuan Google Flow terkini
| Fakta | Implikasi |
|---|---|
| Sejak 5 Nov 2026, model Omni default di Flow adalah **Omni Flash 1.2**: durasi 3–15 detik (langkah 1 detik), referensi karakter/produk/gaya, klip gerak ≤3 detik, audio cue, edit percakapan | Mode "15 detik utuh" **bisa berjalan** di Omni 1.2. Di Veo 3.1 tetap tidak bisa. Prompt harus menyesuaikan model |
| Veo 3.1 di Flow: Ingredients hanya 8 detik; Frames First/First+Last 4/6/8 detik; Extend hanya untuk klip 8 detik dan berjalan di Veo 3.1 Lite | Veo tetap berguna untuk transisi Start-End Frame |
| Voice reference (`@Voice`) hanya untuk generate ber-Ingredients, maksimal 1 per generate; Voice Ingredients tidak terbawa saat Extend. Flow juga punya *Characters* yang menggabungkan visual + suara | Konsistensi suara antar-klip harus diatur eksplisit |
| Help Flow saat ini membahas Extend, **Save frame as image** (dipakai sebagai ingredient/start/end frame), dan Scenebuilder. "Jump to" tidak lagi disebut | Instruksi "Jump to" di app perlu diganti |
| Biaya Omni 1.2 di Flow (720p, menurut sumber pihak ketiga): 3 kredit/detik untuk 10 detik pertama, 6 kredit/detik sesudahnya → 15 detik ≈ 60 kredit. Akun gratis dibatasi 10 detik | Perlu estimasi kredit, draft 360p, dan pilihan 10 detik vs 15 detik |
| Panduan prompt resmi Google: pisahkan audio di kalimat sendiri, dialog memakai format `says:`, dan **hindari kata "no/don't"** — sebutkan saja elemen yang tidak diinginkan | Akhiran app "No text overlays, no additional logos…" bertentangan dengan panduan |

### C. Konversi
- Jendela hook 3 detik masih menjadi standar industri, dan panduan TikTok Shop sendiri menyusun video sebagai hook → pesan utama → CTA.
- Tipe hook "tunjukkan hasil/produk di 2 detik pertama" disebut paling kuat dalam analisis pihak ketiga. **Catatan:** untuk kategori kecantikan/kesehatan, "hasil" tidak boleh dibuat dengan AI — tampilkan produk, tekstur, atau footage asli.

---

## Putaran 2 — Temuan kode & eksperimen

### Eksperimen (mode demo, `enforce_commercial_mechanisms` + `compose_full_15s_flow_prompt`)
| Uji | Hasil |
|---|---|
| 3 varian hook untuk produk yang sama | Prompt 176 kata, **kemiripan 93%**, VO 43 kata di semua varian |
| Kecepatan VO 15 detik | 43 kata ≈ **2,9 kata/detik** — terlalu cepat untuk lip-sync natural (target ≤2,3 → maks ±34 kata) |
| Visual skincare | Prompt memuat *"satisfied before-and-after relief"* pada avatar AI → bertentangan dengan aturan AIGC #2 TikTok ID |
| `audit_blueprint` pada demo 5 adegan (ada beat "Kelemahan Produk Lain" & Before-After skincare) | **SAFE** → compliance buta terhadap pola naskah dan prompt visual |
| Ganti kategori ke "Kaos Oversize Pria" | Blocking: *"tactile hand inspection of its sturdy construction"* — salah untuk pakaian |
| Ganti kategori ke "Mainan Edukasi Anak" | Tidak ada pengaman agar tidak memunculkan anak AI (dilarang Shopee) |
| Beat per adegan (5 beat) | Hook 4 detik untuk 14 kata (3,5 kata/detik); durasi 7 detik tidak valid di Veo |

### Temuan kode
| # | Temuan | Lokasi |
|---|---|---|
| K1 | Di dalam satu sesi, hook terbawa lewat `session_state`. Tapi **lintas sesi / setelah reset proyek**, riwayat dimuat dengan `load_product_hooks(extra_note)` → dikunci oleh **catatan user**, bukan produk. Catatan kosong = hook lama tidak dikirim ke AI | `src/service.py` (`generate_blueprint_service`), `app.py` (reset proyek) |
| K2 | Satu panggilan LLM, `temperature 0.3`, untuk analisis + kreatif sekaligus → variasi rendah | `src/llm_client.py` |
| K3 | Memakai endpoint OpenAI-compatible + `json_object` (bukan structured output dengan schema) + "JSON healing" | `src/llm_client.py` |
| K4 | Model `gemini-2.5-flash/-lite/-pro` di `config.yaml`; fallback senyap ke `gemma-3-27b:free` dsb. Hanya dicatat sebagai `fallback_reason` | `config.yaml`, `service.py` |
| K5 | Riset web: scraping DuckDuckGo memakai *catatan user* sebagai kueri. Snippet (bisa dari toko lain dengan spek berbeda) disuntikkan dengan instruksi "gunakan secara maksimal" | `src/knowledge_enricher.py`, `src/prompts.py` |
| K6 | 2–4 foto digabung menjadi 1 *turnaround sheet*. Tidak ada hapus latar/watermark/teks promo seller → AI bisa meniru watermark atau memunculkan beberapa produk | `src/image_prep.py` |
| K7 | Tombol & instruksi memakai *Jump to*, "15 detik utuh" tanpa pilihan model, dan link Flow lama | `app.py`, `docs/*` |
| K8 | Kombinasi peringatan compliance lalu tombol "perbaiki otomatis"; prompt tetap bisa disalin walaupun BLOCKED | `app.py` |
| K9 | 40 test lulus, tapi tidak ada test kualitas (variasi, kecepatan bicara, pola terlarang di prompt visual) | `tests/` |

---

## Putaran 3 — Uji silang & koreksi atas V2

| Asumsi V2 | Status | Koreksi |
|---|---|---|
| "15 detik dalam 1 klip mustahil" (V01) | ❌ Usang | Benar untuk Veo 3.1, **salah untuk Omni Flash 1.2**. Ganti menjadi *profil model* (T01) |
| Rantai klip memakai *Jump to* | ❌ Usang | Pakai **Save frame → start frame/ingredient** + Scenebuilder |
| Strategi audio 3 pilihan (V02) | ⚠️ Kurang | Tambah **Flow Characters / @Voice**. Batasan: hanya untuk ingredients, 1 per generate, tidak terbawa Extend |
| Compliance berbasis aturan umum US/UK (V05) | ⚠️ Kurang | Sekarang ada sumber **Indonesia** (TikTok ID AIGC 3 aturan, Shopee ID, BPOM). Compliance juga harus memeriksa **prompt visual**, bukan hanya VO |
| Variasi via shot library (V03) | ⚠️ Kurang | Shopee menghitung kemiripan dari durasi & konteks juga. Variasi harus menyentuh format, hook, durasi, dan konteks |
| Tidak dibahas di V2 | 🆕 | Bug riwayat hook (K1), model LLM menua (K4), kebersihan snippet web (K5), pipeline ingredient (K6), izin wajah & larangan anak, persona tenaga kesehatan, Content Posting Limit, risiko komisi, biaya kredit, frasa negatif |

---

## Backlog Task V3

Prioritas: **P0** = langsung menurunkan kualitas atau berisiko banned · **P1** = konversi & UGC · **P2** = sistem.
Estimasi: S ≤0,5 hari · M 1–2 hari · L 3–5 hari. Kolom "Ganti" menunjukkan task V2 yang digantikan.

### Ringkasan

| ID | Judul | P | Est | Ganti |
|---|---|---|---|---|
| T01 | Profil model Google Flow (Omni 1.2 / Veo 3.1) | P0 | L | V01 |
| T02 | Perbarui LLM perencana + structured output + fallback yang jujur | P0 | M | V20 |
| T03 | Compliance-by-design Indonesia (naskah **dan** visual) | P0 | L | V05 |
| T04 | Gerbang identitas: izin wajah, tanpa anak AI, tanpa persona nakes | P0 | S | — |
| T05 | Perbaiki bug kunci riwayat hook | P0 | S | — |
| T06 | Mesin variasi nyata (format × hook × durasi × konteks) | P0 | L | V03, V18 |
| T07 | Validator tempo bicara per model | P0 | S | bagian V01 |
| T08 | Pipeline ingredient bersih (multi-referensi, hapus watermark) | P0 | M | — |
| T09 | Strategi suara: Flow Characters / @Voice / suara asli / TTS | P1 | M | V02 |
| T10 | Generasi 2 tahap + juri QC | P1 | M | V09, V17 |
| T11 | Claim Ledger + karantina snippet web | P1 | M | V06 |
| T12 | Taksonomi kategori & blocking yang benar | P1 | M | V07 |
| T13 | Library format + pemilih tujuan video | P1 | L | V08 |
| T14 | Mode Bedah Detail & Kenapa Harus Pakai | P1 | M | V10, V11 |
| T15 | CTA berbasis data promo nyata | P1 | S | V12 |
| T16 | Hybrid Real sebagai default kategori sensitif | P1 | M | V14 |
| T17 | Perencana posting & checklist upload anti-ban | P1 | M | V15 |
| T18 | Estimator kredit Flow & alur draft→upscale | P2 | S | — |
| T19 | Frasa negatif sesuai panduan Google | P2 | S | — |
| T20 | Feedback loop performa + pantau komisi AI vs non-AI | P2 | L | V16 |
| T21 | Golden set & regression test kualitas | P2 | M | V19 |
| T22 | Kalender review kebijakan & konsolidasi docs/skill | P2 | S | V21 |

### Detail task

#### T01 · Profil model Google Flow — P0 · L
**Masalah:** prompt & durasi ditulis untuk Veo 3.1, sedangkan Flow kini juga menjalankan Omni Flash 1.2. "Jump to" sudah tidak ada di Help Flow.
**Solusi:**
- `config.yaml` → blok `flow_models` berisi kapabilitas tiap model: durasi valid, dukungan ingredients, voice reference, first/last frame, extend.
- Pilihan **Model Flow** di UI. Default **Omni Flash 1.2** untuk avatar bicara 10–15 detik; **Veo 3.1 Fast/Quality** untuk Frames First+Last (perubahan kondisi produk).
- Resep rantai klip: Save frame → start frame/ingredient → Scenebuilder. Hapus "Jump to".
- `FlowScene.duration_sec` divalidasi terhadap model terpilih.
**File:** `config.yaml`, `src/schemas.py`, `src/blueprint_engine.py`, `app.py`, `docs/*`.
**Selesai bila:** tidak ada prompt yang meminta durasi di luar kemampuan model terpilih; tidak ada kata "Jump to" di UI/docs.

#### T02 · LLM perencana terbaru + structured output — P0 · M
**Masalah:** `gemini-2.5-*` sudah menua (ada laporan 404 dan tanggal pensiun). Fallback senyap ke model gratis kecil menurunkan kualitas analisis.
**Solusi:** pindah ke model Gemini generasi terkini yang stabil (cek halaman deprecations saat implementasi); pakai structured output dengan schema; tampilkan **badge kualitas** dan blokir mode "kualitas tinggi" bila jatuh ke model kecil; cek kesehatan model saat app dimulai.
**Selesai bila:** pengguna selalu melihat model yang benar-benar dipakai; test memalsukan 404 → UI menampilkan peringatan.

#### T03 · Compliance-by-design Indonesia — P0 · L
**Masalah:** formula bawaan mengandung pola terlarang; audit menyatakan SAFE.
**Solusi:**
- Hapus beat "Kelemahan Produk Lain" → ganti dengan "Kriteria memilih / yang perlu dicek".
- Before-After: **dilarang** untuk kecantikan, perawatan diri, kesehatan, suplemen, dan tubuh. Kategori lain hanya boleh menampilkan situasi rutinitas, bukan efek instan.
- Hapus frasa visual "before-and-after relief" dan semua visual efek pada avatar.
- Larang narasi fiktif sedih/krisis (aturan AIGC #3).
- `compliance.py` memeriksa **VO, teks layar, caption, pinned comment, dan prompt visual**. Tambah aturan: pembandingan produk, persona nakes, efek AI di tubuh, urgensi/sosial palsu, BPOM/halal/SNI tanpa bukti.
- Status BLOCKED mengunci tombol copy sampai diperbaiki.
**Selesai bila:** eksperimen Putaran 2 menghasilkan BLOCKED pada versi lama dan SAFE setelah perbaikan; 20 kalimat uji merah terdeteksi.

#### T04 · Gerbang identitas — P0 · S
- Checkbox wajib saat upload avatar: "Ini wajah saya / saya punya izin tertulis".
- Larang avatar/aktor anak (<18) dan scene anak untuk kategori mainan atau produk bayi.
- Larang persona dokter/apoteker/ahli kulit untuk kosmetik & kesehatan.

#### T05 · Bug kunci riwayat hook — P0 · S
- Kunci riwayat berdasarkan **nama produk ternormalisasi + hash gambar/URL**, bukan `extra_note`.
- Muat riwayat sebelum generate (pakai hash gambar), lalu tambahkan nama produk hasil LLM.
**Selesai bila:** test: generate produk → reset proyek → generate produk yang sama dengan catatan kosong → prompt kedua memuat hook pertama.

#### T06 · Mesin variasi nyata — P0 · L
**Masalah:** "variasi" 93% identik.
**Solusi:** shot library + rotasi ber-seed atas **format, tipe hook, durasi, konteks/lokasi, kamera, outfit, ending**. Sidik jari setiap video disimpan; kemiripan >0,7 dengan 20 video terakhir produk yang sama → wajib regenerate. Untuk varian cepat, manfaatkan edit percakapan Omni (ganti latar/cahaya), tapi tetap ubah hook & durasi.
**Selesai bila:** 5 generate produk yang sama punya kemiripan rata-rata <0,6.

#### T07 · Validator tempo bicara — P0 · S
- Batas kata = durasi × 2,3 (15 detik ≈ 34 kata; 8 detik ≈ 18 kata); kalimat terakhir selesai ≥0,7 detik sebelum akhir.
- Hook harus selesai ≤3 detik; produk terlihat ≤1,5 detik (instruksi visual eksplisit).
- Indikator di UI memakai angka ini (bukan 2,85).

#### T08 · Pipeline ingredient bersih — P0 · M
- Jangan gabung multi-sudut menjadi 1 lembar bila model mendukung beberapa referensi; ekspor tiap sudut sebagai file sendiri.
- Hapus latar (atau instruksi Nano Banana di Flow untuk membuat packshot bersih), deteksi teks/watermark/badge promo seller, dan beri peringatan.
- Checklist: produk utuh, tidak ada logo platform, warna sesuai listing.

#### T09 · Strategi suara — P1 · M
Pilihan per video: **Flow Character + suara** (konsisten antar-klip), `@Voice` (hanya dengan ingredients, 1 per generate, tidak terbawa Extend), **suara asli** (direkomendasikan), atau **TTS** (label AI). Prompt Flow & checklist CapCut mengikuti pilihan itu; tidak boleh ada dua suara.

#### T10 · Generasi 2 tahap + juri — P1 · M
Tahap A (temperature rendah): analisis produk + Claim Ledger. Tahap B (temperature lebih tinggi): 3 konsep berbeda format/hook. Tahap C: juri memberi skor QC (hook, kejelasan manfaat, compliance, orisinalitas, tempo, CTA) dan memilih/menampilkan peringkat.

#### T11 · Claim Ledger + karantina snippet web — P1 · M
Snippet DuckDuckGo/toko lain berstatus **belum terverifikasi** dan tidak boleh masuk VO. Hanya label kemasan, listing resmi, dan catatan user yang menjadi `verified`. Kueri riset memakai nama produk hasil analisis, bukan catatan user.

#### T12 · Taksonomi kategori & blocking — P1 · M
Minimal 15 kategori (pakaian, sepatu, tas, kecantikan, perawatan diri, kesehatan/suplemen, makanan-minuman, dapur, elektronik kecil, aksesoris HP, furnitur, outdoor, mainan, bayi, otomotif). Tiap kategori punya aksi aman, aksi berisiko (→ Start-End Frame atau footage asli), dan larangan (mis. pakaian: jangan klaim ukuran pas lewat AI; makanan: jangan klaim efek kesehatan).

#### T13 · Library format + tujuan video — P1 · L
12 format (Problem→Solution, 3 Alasan, Bedah Detail, Reason-to-Believe, Tutorial, Mitos vs Fakta, Balas Komentar, POV, First Impression, ASMR, Day-in-life, Ide Kado) disusun hook (3–6 detik) → pesan utama → CTA. Pilihan "Tujuan video" mengarahkan ke 2–3 format.

#### T14 · Mode Bedah Detail & Kenapa Harus Pakai — P1 · M
Bedah Detail: 1 fitur = 1 klip, spek di layar, pinned comment tabel spek dari Claim Ledger. Kenapa Harus Pakai: kebutuhan → kriteria → bukti → value math (bila data ada) → kebijakan retur toko → CTA.

#### T15 · CTA berbasis data promo — P1 · S
Field opsional: harga, voucher, masa promo, rating, terjual, stok, retur. FOMO dan *social proof* hanya aktif bila datanya ada.

#### T16 · Hybrid Real — P1 · M
Untuk kecantikan, perawatan diri, kesehatan, makanan, dan pakaian: app membuat **shot list rekam HP** (tangan + tekstur + suara asli, 2–3 klip) dan AI hanya untuk lifestyle/latar. Ini juga menurunkan risiko dianggap "non-interaktif" dan risiko komisi.

#### T17 · Perencana posting & checklist upload — P1 · M
- Log per akun & platform: jumlah video bertautan per 7 hari, rasio video interaktif (wajah/suara nyata) vs non-interaktif, peringatan sebelum menyentuh 5 non-interaktif/7 hari.
- Shopee: jeda posting, jangan unggah banyak video serupa di hari yang sama.
- Checklist: toggle **"Konten Dihasilkan AI"** (Shopee) / label AI-generated (TikTok), produk di keranjang = produk di video, tanpa watermark, caption unik.

#### T18 · Estimator kredit Flow — P2 · S
Tampilkan perkiraan kredit per rencana video (model × resolusi × durasi), sarankan draft 360p lalu upscale, serta pilihan 10 detik bila akun gratis atau kredit tipis. Angka tarif disimpan di `config.yaml` agar mudah diperbarui.

#### T19 · Frasa negatif — P2 · S
Ganti akhiran "No text overlays, no additional logos, no readable screens." dengan deskripsi positif (mis. "clean unbranded background, plain surfaces, blank screens") dan uji A/B 10 produk untuk artefak teks/logo.

#### T20 · Feedback loop + pantau komisi — P2 · L
Input/impor metrik (views, retensi 3 detik, klik produk, order, **komisi**) per video, ditandai AI penuh/Hybrid/asli. Scoreboard format × hook × kategori; bobot generasi berikutnya mengikuti pemenang.

#### T21 · Golden set & regression — P2 · M
10 produk lintas kategori + eksperimen Putaran 2 dijadikan test: kemiripan varian, kata per detik, pola terlarang di VO **dan** visual, durasi valid per model, bebas anak/nakes.

#### T22 · Kalender review kebijakan — P2 · S
Kebijakan berubah berkali-kali sepanjang 2026. Buat `docs/POLICY_SOURCES.md` (link resmi + tanggal cek) dan review bulanan; skill `affiliate-video-director-pro` menjadi rujukan tunggal, skill lama ditandai *deprecated*.

---

## Roadmap

| Sprint | Task | Hasil yang terasa |
|---|---|---|
| 1 | T03, T04, T05, T07, T02 | Aman dari pola banned, anti-duplikat berfungsi, tempo bicara natural, analisis produk stabil |
| 2 | T01, T08, T06 | Prompt cocok dengan model Flow, produk tidak berubah bentuk/watermark, video benar-benar bervariasi |
| 3 | T09, T10, T11, T12, T16 | Suara konsisten, 3 konsep terbaik terpilih otomatis, klaim jujur, kategori tepat |
| 4 | T13, T14, T15, T17 | Format UGC lengkap, mode detail & alasan beli, CTA berbasis data, posting aman |
| 5 | T18–T22 | Hemat kredit, belajar dari data, regression test kualitas |

## Perlu dicek ulang saat implementasi
- Jumlah maksimum ingredient Omni 1.2 di Flow (sumber pihak ketiga menyebut hingga 7) dan tarif kredit terbaru.
- Apakah Shopee Indonesia menerapkan kebijakan komisi seperti SG/MY untuk konten berlabel AI.
- Definisi resmi "non-interaktif" di TikTok Shop Indonesia.
- Status Permen Komdigi tentang label konten AI.

## Sumber
- TikTok Shop by Tokopedia — Konten Buatan AI (AIGC): https://seller-id.tokopedia.com/university/essay?knowledge_id=7470993900914449
- TikTok Shop by Tokopedia — Content Policy: https://seller-id.tokopedia.com/university/essay?knowledge_id=7753818834044674&lang=en
- Shopee Help ID — Panduan Konten AI Shopee Video: https://help.shopee.co.id/4/article/197077
- Shopee Seller Edu ID — Jenis Pelanggaran Shopee Video: https://seller.shopee.co.id/edu/article/16897
- BPOM — Aturan penandaan, promosi & iklan kosmetik: https://www.pom.go.id/siaran-pers/bpom-tegaskan-aturan-penandaan-promosi-dan-iklan-kosmetik-wajib-dilaksanakan-pelaku-usaha
- Google Flow Help — models & supported features: https://support.google.com/flow/answer/16352836
- Google Flow Help — create videos (voice reference): https://support.google.com/flow/answer/16353334
- Google Flow Help — edit videos & build scenes: https://support.google.com/flow/answer/16935718
- Google — Gemini Omni 1.2 Flash: https://blog.google/innovation-and-ai/technology/developers-tools/introducing-gemini-omni-1-2-flash/
- Google Cloud — Veo prompt guide: https://docs.cloud.google.com/vertex-ai/generative-ai/docs/video/video-gen-prompt-guide
- Gemini API deprecations: https://ai.google.dev/gemini-api/docs/deprecations
- TikTok Shop Content Posting Limit (ringkasan): https://www.bigseller.com/blog/articleDetails/4203/tiktok-shop-content-posting-limit.htm
- Kredit Omni di Flow (pihak ketiga): https://www.nereo.io/blog/google-flow-omni
