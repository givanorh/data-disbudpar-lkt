# data-disbudpar-lkt

Aplikasi web **data.zivdec.io** yang menyajikan kinerja Dinas Kebudayaan dan Pariwisata (Disbudpar) Kabupaten Langkat per tahun anggaran. Halaman dirender server dari basis data, angka turunan dihitung otomatis, dan data diperbarui melalui panel admin tanpa menyunting HTML. Versi saat ini memuat Tahun 2026 (posisi Triwulan III) dan menyiapkan Tahun 2023, 2024, dan 2025.

## Pembagian peran

| Agen | Peran | Area kerja |
|---|---|---|
| Claude | Konten, data, dan logika aplikasi | `data/`, `kinerja/`, `templates/` (struktur dan teks), `docs/`, `tests/` |
| Codex (ChatGPT) | Tampilan dan infografik bergaya macOS | `assets/`, kelas dan pembungkus di `templates/` |
| Hermes | Server, rilis, cadangan, pemantauan | `Dockerfile`, `docker-compose.yml`, `deploy/`, VPS |

Aturan kerja bersama ada di [AGENTS.md](AGENTS.md); rancangan aplikasi di [docs/ARSITEKTUR.md](docs/ARSITEKTUR.md).

## Struktur

```
kinerja/                Aplikasi Flask: rute publik, API, panel admin, CLI, validasi, angka turunan
templates/              Template Jinja2 (laporan, beranda, panel admin)
assets/                 CSS, JavaScript, gambar (Codex)
data/<tahun>.json       Data awal per tahun; diimpor ke basis data
data/bahan-awal-2023-2025.json  Angka awal dari LAKIP 2025 untuk pengisian berikutnya
tests/                  Pytest
scripts/validasi.py     Validasi berkas data tanpa menjalankan aplikasi
deploy/                 Contoh konfigurasi Nginx
Dockerfile, docker-compose.yml
```

## Rute utama

| Rute | Isi |
|---|---|
| `/` | Beranda dan kartu tahun |
| `/<tahun>/` | Laporan tahun (dokumen terbit) |
| `/data/<tahun>.json` | Dokumen data terbit, dibaca skrip grafik |
| `/api/v1/tahun`, `/api/v1/tahun/<tahun>` | API baca: daftar tahun, data, dan angka turunan |
| `/admin/` | Panel admin: perbarui triwulan, narasi, JSON, pratinjau, terbit, riwayat |
| `/healthz` | Pemeriksaan kesehatan |

## Menjalankan secara lokal

```
pip install -r requirements.txt pytest
export KINERJA_COOKIE_AMAN=0
flask --app kinerja impor data/2023.json data/2024.json data/2025.json data/2026.json --terbitkan
flask --app kinerja buat-pengguna vano --peran admin
flask --app kinerja run --debug
# buka http://127.0.0.1:5000 dan http://127.0.0.1:5000/admin/
python3 -m pytest
python3 scripts/validasi.py
```

Penerbitan ke VPS dijelaskan di [docs/OPERASIONAL.md](docs/OPERASIONAL.md).

## Status konten 2026

Angka capaian merupakan posisi Triwulan III. Sembilan catatan perhitungan (M1 sampai M9) dijelaskan di Bagian 10 halaman 2026. Catatan M7 (selisih jumlah pagu Rp1.000.000.000) dan M8 (realisasi Program Cagar Budaya 117,48%) perlu dikonfirmasi ke DPA Perubahan sebelum situs dipublikasikan.
