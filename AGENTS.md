# Aturan Kolaborasi Agen

Berkas ini berlaku untuk Claude, Codex (ChatGPT), dan Hermes. Pemilik repositori: Vano (givanorh).

## 1. Pembagian wewenang

1. **Claude (konten dan aplikasi).** Menyusun angka dan narasi di `data/*.json`, kode aplikasi di `kinerja/`, struktur dan teks tetap di `templates/`, pengujian di `tests/`, dan dokumen di `docs/`. Claude tidak menulis CSS, tidak menambah kelas gaya, dan tidak mengubah `assets/`.
2. **Codex (desain).** Mengisi `assets/css/`, `assets/js/`, dan `assets/img/`, serta boleh menambah atribut `class` dan pembungkus `div` di `templates/`. Codex tidak mengubah angka, kalimat, judul bagian, urutan bagian, logika Jinja, atau kode Python. Bila kalimat terlalu panjang untuk tata letak, Codex membuka issue berlabel `konten` untuk Claude.
3. **Hermes (pengelola).** Menggabungkan pull request setelah workflow `uji` lulus, menerbitkan aplikasi ke VPS, mengelola domain `data.zivdec.io`, sertifikat TLS, cadangan, dan pemantauan (lihat `docs/OPERASIONAL.md`). Hermes tidak mengubah konten atau desain kecuali untuk perbaikan darurat yang dicatat di `CHANGELOG.md`.

## 2. Alur kerja Git

1. Cabang utama `main` selalu siap terbit.
2. Setiap agen bekerja pada cabang sendiri: `konten/<topik>`, `desain/<topik>`, `ops/<topik>`, `data/<topik>`.
3. Pull request wajib lulus workflow `uji` (`python3 scripts/validasi.py` dan `python3 -m pytest`).
4. Pesan commit berbahasa Indonesia dengan awalan `konten:`, `desain:`, `data:`, `ops:`, atau `docs:`.

## 3. Kontrak antara konten dan desain

Halaman dirender server dari `templates/laporan.html` (format triwulan, misalnya 2026) dan `templates/laporan_tahunan.html` (format tahunan, 2023 sampai 2025). Desain membaca data dan struktur melalui atribut berikut. Nama atribut, `id` bagian, dan bentuk JSON tidak diubah tanpa kesepakatan.

| Atribut | Arti |
|---|---|
| `data-sumber-data` (pada `body`) | URL dokumen JSON halaman, misalnya `/data/2026.json`; pada pratinjau admin `/admin/2026/draf.json` |
| `data-pratinjau="ya"` (pada `body`) | Halaman adalah pratinjau draf |
| `data-komponen` | Jenis komponen: `kartu-angka`, `kartu-tahun`, `daftar-periksa` |
| `data-metrik`, `data-nilai` | Nama metrik dan nilai mentah (tanpa format) untuk kartu angka |
| `data-grafik` | Jenis grafik yang disarankan: `batang`, `batang-horizontal`, `batang-bertumpuk`, `garis-kumulatif`, `progres`, `donat` |
| `data-jalur` | Lokasi data di dalam JSON |
| `data-sumbu-x`, `data-sumbu-y`, `data-sumbu-y2`, `data-pembanding`, `data-target` | Kunci data untuk sumbu dan pembanding grafik |

Setiap grafik dibungkus `<figure>` yang berisi `<table>` sebagai versi teks. Tabel tetap dipertahankan untuk aksesibilitas; desain boleh menyembunyikannya secara visual dan menampilkan grafik. Pengujian `tests/test_publik.py` memeriksa kontrak ini.

## 4. Aturan data

1. Basis data produksi adalah acuan angka yang terbit. `data/<tahun>.json` di repositori adalah salinan yang disinkronkan melalui impor dan ekspor.
2. Angka turunan (jumlah, persentase, kebutuhan triwulan berikutnya) tidak disimpan; angka tersebut dihitung oleh `kinerja/turunan.py` dan dipakai di narasi dengan token `[[nama_token]]`.
3. Perbedaan angka antardokumen sumber dicatat di `catatan_metodologi` dan Bagian 10 halaman tahun, tidak diubah diam-diam.
4. Data pribadi (nomor telepon, NIP, alamat rumah, nama pelaku usaha perorangan) tidak dimuat di situs.

## 5. Menambah atau menutup tahun

1. Tahun berjalan memakai format triwulan (contoh `data/2026.json`). Tahun yang sudah ditutup dengan LAKIP memakai format tahunan (`"format": "tahunan"`, contoh `data/2025.json`); lihat `docs/SKEMA-DATA.md` bagian 6.
2. Isi `status` dengan `terisi`, lalu jalankan `python3 scripts/validasi.py <tahun>` dan pytest.
3. Buka pull request `data/<tahun>`. Setelah digabung, Hermes mengimpor berkas tersebut; admin memeriksa pratinjau lalu menerbitkan.
4. Tidak perlu menyalin atau menyunting HTML: halaman tahun dirender dari template yang sama.
