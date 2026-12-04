# Daftar Sumber Kebijakan Resmi & Kalender Review Bulanan

> **Rujukan Skill Tunggal:** [`.agents/skills/affiliate-video-director-pro/SKILL.md`](../.agents/skills/affiliate-video-director-pro/SKILL.md)
> **Terakhir diverifikasi:** 4 Desember 2026
> **Jadwal review berikutnya:** Pekan pertama setiap bulan (tanggal 1–5 setiap bulan)

---

## 1. Sumber Kebijakan Platform & Regulasi Indonesia

| Domain | Sumber Resmi | Tanggal Cek | Aturan Kunci di Aplikasi (`src/compliance.py` & `app.py`) |
|---|---|---|---|
| **TikTok Shop ID — AIGC** | https://seller-id.tokopedia.com/university/essay?knowledge_id=7470993900914449 | 2026-12-04 | (1) Visual AI wajib sesuai produk asli (warna, ukuran, bahan, bentuk); (2) Dilarang memalsukan hasil pemakaian di wajah/tubuh lewat avatar AI; (3) Dilarang cerita sedih/krisis fiktif; wajib label AIGC. |
| **TikTok Shop ID — Content Policy** | https://seller-id.tokopedia.com/university/essay?knowledge_id=7753818834044674&lang=en | 2026-12-04 | Larangan klaim medis/kecantikan berlebihan, pembandingan produk lain (`disparaging_comparison`), klaim harga menyesatkan, dan redirect luar platform. |
| **TikTok Shop — Content Posting Limit** | https://www.bigseller.com/blog/articleDetails/4203/tiktok-shop-content-posting-limit.htm | 2026-12-04 | Posting >=5 video non-interaktif dalam 7 hari membatasi kuota menjadi 7 video keranjang di 7 hari berikutnya (`src/posting_planner.py`). |
| **Shopee Video ID — Panduan Konten AI** | https://help.shopee.co.id/4/article/197077 | 2026-12-04 | Wajib menyalakan toggle **"Konten Dihasilkan AI"** (hashtag tidak menggantikan), wajib izin wajah (`checkbox_avatar_consent`), larangan mutlak anak `<18` tahun di AI (`minor_child_likeness`). |
| **Shopee Seller Edu — Pelanggaran Video** | https://seller.shopee.co.id/edu/article/16897 | 2026-12-04 | Larangan spam banyak video serupa di hari yang sama atau mengulang durasi & konteks identik (`src/taxonomy_and_formats.py` & `src/posting_planner.py`). |
| **BPOM — Peraturan No. 18/2024** | https://www.pom.go.id/siaran-pers/bpom-tegaskan-aturan-penandaan-promosi-dan-iklan-kosmetik-wajib-dilaksanakan-pelaku-usaha | 2026-12-04 | Larangan persona tenaga medis/dokter/apoteker pada iklan & testimoni kosmetik/kesehatan (`health_worker_persona`) serta wajib klaim jujur terverifikasi. |
| **Komdigi — Label Konten AI & SynthID** | Pantauan regulasi nasional | 2026-12-04 | Video Google Flow memiliki watermark SynthID; selalu nyalakan toggle/label konten AI resmi di setiap platform. |

---

## 2. Sumber Kapabilitas Teknis Google Flow & Gemini API

| Komponen | Sumber Resmi | Tanggal Cek | Implikasi Konfigurasi (`config.yaml`) |
|---|---|---|---|
| **Google Flow Models & Features** | https://support.google.com/flow/answer/16352836 | 2026-12-04 | `Gemini Omni Flash 1.2` mendukung 3–15 detik (langkah 1 detik) & multi-ingredient; `Veo 3.1` Ingredients = 8 detik, Frames First/First+Last = 4/6/8 detik, Extend berjalan di `Veo 3.1 Lite`. |
| **Google Flow Voice & Characters** | https://support.google.com/flow/answer/16353334 | 2026-12-04 | `Characters` menjaga konsistensi wajah + suara; `@Voice` hanya pada Ingredients (1/generate) dan tidak terbawa saat Extend. |
| **Google Flow Scenebuilder** | https://support.google.com/flow/answer/16935718 | 2026-12-04 | Rantai klip memakai `Save frame as image -> Start frame / Ingredient` + `Scenebuilder` (fitur lama tidak lagi digunakan). |
| **Google Veo/Flow Prompt Guide** | https://docs.cloud.google.com/vertex-ai/generative-ai/docs/video/video-gen-prompt-guide | 2026-12-04 | Pisahkan kalimat `Audio:`, dialog memakai `says:`, dan gunakan deskripsi positif (`Clean unbranded background, plain surfaces, blank screens.`) alih-alih kata negatif. |
| **Gemini API Deprecations** | https://ai.google.dev/gemini-api/docs/deprecations | 2026-12-04 | `gemini-2.5-flash` & `gemini-2.5-pro` didepresiasi Des 2026; aplikasi memakai `gemini-3.8-flash` dengan fallback terpantau di `config.yaml`. |

---

## 3. Checklist Audit Bulanan (SOP Maintainer)

1. Buka seluruh tautan di Tabel 1 & Tabel 2 setiap awal bulan.
2. Periksa apakah **Shopee Indonesia** mengubah kebijakan komisi untuk video berlabel AI (bandingkan lewat tab **Performa & Komisi** di aplikasi).
3. Periksa batas maksimum ingredient dan tarif kredit terbaru **Gemini Omni Flash 1.2** di `config.yaml -> flow_models`.
4. Periksa halaman **Gemini API Deprecations** dan perbarui `gemini.vision_model` / `text_model` bila ada rilis stabil baru.
5. Jalankan `.venv/bin/pytest -q` untuk memastikan seluruh tes regresi kepatuhan & kualitas tetap hijau.
