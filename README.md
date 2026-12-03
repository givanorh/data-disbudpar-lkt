# data-disbudpar-lkt

Repositori konten dan data website **data.zivdec.io**, yang menyajikan kinerja Dinas Kebudayaan dan Pariwisata (Disbudpar) Kabupaten Langkat per tahun anggaran. Versi pertama memuat Tahun 2026 (posisi Triwulan III) dan menyiapkan halaman Tahun 2023, 2024, dan 2025.

## Pembagian peran

| Agen | Peran | Area kerja |
|---|---|---|
| Claude | Penyusun konten dan data | `data/`, isi teks HTML, `docs/` (kecuali brief desain hasil revisi Codex) |
| Codex (ChatGPT) | Perancang tampilan dan infografik bergaya macOS | `assets/css/`, `assets/js/`, atribut kelas dan pembungkus HTML |
| Hermes | Pengelola repositori, server, dan rilis | deploy ke VPS, domain, cadangan, pemantauan |

Aturan kerja bersama ada di [AGENTS.md](AGENTS.md).

## Struktur

```
index.html              Beranda dan pilihan tahun
2026/index.html         Laporan lengkap Tahun 2026
2023/ 2024/ 2025/       Halaman tahun yang disiapkan (belum diisi)
data/2026.json          Sumber angka Tahun 2026 (acuan tunggal untuk grafik)
data/2023-2025.json     Kerangka kosong dengan skema yang sama
data/bahan-awal-2023-2025.json  Angka awal dari LAKIP 2025 untuk pengisian berikutnya
assets/css, assets/js   Diisi Codex
scripts/validasi.py     Pemeriksa struktur dan aritmetika data
docs/                   Panduan konten, brief desain, operasional, skema, daftar sumber
```

## Menjalankan secara lokal

Situs berupa berkas statis tanpa proses build.

```
python3 -m http.server 8000
# buka http://localhost:8000
python3 scripts/validasi.py   # wajib lulus sebelum merge ke main
```

## Status konten 2026

Angka capaian merupakan posisi Triwulan III. Sembilan catatan perhitungan (M1 sampai M9) dijelaskan di Bagian 10 halaman 2026 dan di `data/2026.json` kunci `catatan_metodologi`. Catatan M7 (selisih pagu Rp1.000.000.000) dan M8 (realisasi Program Cagar Budaya di atas pagu) perlu dikonfirmasi ke DPA Perubahan sebelum situs dipublikasikan.
