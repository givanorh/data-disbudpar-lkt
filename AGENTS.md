# Aturan Kolaborasi Agen

Berkas ini berlaku untuk Claude, Codex (ChatGPT), dan Hermes. Pemilik repositori: Vano (givanorh).

## 1. Pembagian wewenang

1. **Claude (konten).** Menyusun dan memperbarui angka di `data/*.json`, teks di dalam elemen HTML, dan dokumen di `docs/`. Claude tidak menulis CSS, tidak menambah kelas gaya, dan tidak mengubah `assets/`.
2. **Codex (desain).** Mengisi `assets/css/` dan `assets/js/`, menambah atribut `class`, pembungkus `div`, serta komponen grafik. Codex tidak mengubah angka, kalimat, judul bagian, atau urutan bagian. Bila kalimat terlalu panjang untuk tata letak, Codex membuka issue berlabel `konten` untuk Claude.
3. **Hermes (pengelola).** Menggabungkan pull request setelah validasi lulus, menerbitkan situs ke VPS, mengelola domain `data.zivdec.io`, sertifikat TLS, cadangan, dan pemantauan. Hermes tidak mengubah konten atau desain kecuali untuk perbaikan darurat yang dicatat di `CHANGELOG.md`.

## 2. Alur kerja Git

1. Cabang utama `main` selalu siap terbit.
2. Setiap agen bekerja pada cabang sendiri: `konten/<topik>`, `desain/<topik>`, `ops/<topik>`.
3. Pull request wajib lulus `python3 scripts/validasi.py`.
4. Pesan commit berbahasa Indonesia dengan awalan `konten:`, `desain:`, `data:`, `ops:`, atau `docs:`.

## 3. Kontrak antara konten dan desain

Desain membaca data dan struktur melalui atribut berikut. Nama atribut tidak diubah tanpa kesepakatan.

| Atribut | Arti |
|---|---|
| `data-sumber-data` | Berkas JSON halaman, misalnya `/data/2026.json` |
| `data-komponen` | Jenis komponen: `kartu-angka`, `kartu-tahun`, `daftar-periksa` |
| `data-metrik`, `data-nilai` | Nama metrik dan nilai mentah (tanpa format) untuk kartu angka |
| `data-grafik` | Jenis grafik yang disarankan: `batang`, `batang-horizontal`, `batang-bertumpuk`, `garis-kumulatif`, `progres`, `donat` |
| `data-jalur` | Lokasi data di dalam JSON |
| `data-sumbu-x`, `data-sumbu-y`, `data-sumbu-y2`, `data-pembanding`, `data-target` | Kunci data untuk sumbu dan pembanding grafik |

Setiap grafik dibungkus `<figure>` yang berisi `<table>` sebagai versi teks. Tabel tetap dipertahankan untuk aksesibilitas; desain boleh menyembunyikannya secara visual dan menampilkan grafik.

## 4. Aturan data

1. `data/<tahun>.json` adalah acuan tunggal angka. Angka di HTML harus sama dengan JSON.
2. Setiap angka turunan (jumlah, persentase) dihitung ulang di `scripts/validasi.py`.
3. Perbedaan angka antardokumen sumber dicatat di `catatan_metodologi` dan Bagian 10 halaman tahun, tidak diubah diam-diam.
4. Data pribadi (nomor telepon, NIP, alamat rumah, nama pelaku usaha perorangan) tidak dimuat di situs.

## 5. Menambah tahun 2023 sampai 2025

1. Isi `data/<tahun>.json` mengikuti `docs/SKEMA-DATA.md`; gunakan `data/bahan-awal-2023-2025.json` sebagai titik awal dan verifikasi dengan LAKIP tahun bersangkutan.
2. Ubah `status` menjadi `terisi` dan jalankan validasi.
3. Salin susunan `2026/index.html` ke `<tahun>/index.html`, lalu sesuaikan teks.
4. Perbarui kartu tahun di `index.html`.
