# Catatan Perubahan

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
