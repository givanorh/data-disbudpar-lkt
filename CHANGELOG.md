# Catatan Perubahan

## 2026-12-04 (Claude) data 2023, 2024, 2025

- Tahun 2023, 2024, dan 2025 diisi dengan format tahunan (`"format": "tahunan"`): IKU dengan capaian tertulis dan hitung ulang, kunjungan 2020-2025, kunjungan per triwulan dan per destinasi (2025), cagar budaya dan OPK, komponen AKIP (2025), capaian kegiatan per bidang, anggaran per program dengan pagu awal (2023, 2024), kendala, prestasi, dan catatan metodologi.
- Modul baru `kinerja/tahunan.py` (angka turunan dan validasi), templat `templates/laporan_tahunan.html`, formulir admin untuk format tahunan.
- Selisih sumber yang dicatat: pertumbuhan 2025 tertulis 31,7% (hitung ulang 31,80%), capaian OPK dan cagar budaya 2025 tertulis 101% (144% terhadap PK perubahan), jumlah realisasi 2024 tertulis Rp7.768.249.267 (jumlah program Rp7.768.249.767), wisman 2024 dua angka, peringkat ADWI 2023 dua angka.
- `data/bahan-awal-2023-2025.json` dihapus karena isinya sudah dipindahkan ke data tahunan.

## 2026-12-04 (Claude) situs dinamis

- Situs statis diganti aplikasi Flask + SQLite: halaman dirender dari basis data, angka turunan dihitung otomatis (`kinerja/turunan.py`), narasi memakai token `[[nama_token]]`.
- Panel admin `/admin/`: perbarui angka triwulan, sunting narasi dan JSON, pratinjau draf, terbitkan (peran admin), riwayat versi. Akun dibuat lewat CLI.
- API baca `/api/v1/tahun` dan `/api/v1/tahun/<tahun>`; `/data/<tahun>.json` tetap tersedia dengan bentuk yang sama untuk skrip desain.
- `data/2026.json` diperluas dengan narasi, tampilan target, kerangka, agenda, istilah; angka turunan dihapus dari data karena dihitung aplikasi.
- Keamanan: CSRF, kunci percobaan masuk, sandi scrypt, CSP, kunci optimistis antarversi.
- Operasional: Dockerfile, docker-compose, konfigurasi Nginx, perintah `cadangan`, `/healthz`, log JSON, workflow GitHub Actions `uji`.
- 29 pengujian pytest; desain Codex dari cabang `desain/infografik-langkat` diuji berjalan pada aplikasi baru (8 grafik tampil tanpa galat skrip).

## 2026-12-03 (Claude)

- Konten awal Tahun 2026 posisi Triwulan III: 11 bagian, data `data/2026.json`, validasi `scripts/validasi.py`.
- Halaman Tahun 2023, 2024, dan 2025 disiapkan dengan status belum diisi.
- Bahan awal 2020-2025 dari LAKIP 2025 disimpan di `data/bahan-awal-2023-2025.json`.
- Dokumen kolaborasi: `AGENTS.md`, `docs/BRIEF-DESAIN.md`, `docs/OPERASIONAL.md`, `docs/PANDUAN-KONTEN.md`, `docs/SKEMA-DATA.md`, `docs/SUMBER-DATA.md`.
- Perlu konfirmasi pemilik proyek: catatan M7 (selisih jumlah pagu Rp1.000.000.000) dan M8 (realisasi Program Cagar Budaya 117,48%).
