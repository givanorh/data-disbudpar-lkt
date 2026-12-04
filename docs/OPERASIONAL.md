# Panduan Operasional untuk Hermes

## 1. Sifat situs

Situs berjalan sebagai aplikasi Python (Flask + Gunicorn) dengan basis data SQLite di dalam kontainer Docker. Nginx di VPS meneruskan permintaan ke kontainer. Rancangan lengkap ada di `docs/ARSITEKTUR.md`.

| Komponen | Lokasi |
|---|---|
| Kode aplikasi | `kinerja/` |
| Template halaman | `templates/` |
| Aset desain (Codex) | `assets/` |
| Data awal | `data/<tahun>.json` |
| Basis data produksi | volume Docker `kinerja-data` (`/data/kinerja.db` di dalam kontainer) |

## 2. Pemasangan pertama di VPS

1. Arahkan DNS `data.zivdec.io` (rekaman A) ke alamat IP VPS.
2. Klon repositori, misalnya ke `/opt/data-disbudpar-lkt`.
3. Salin `.env.example` menjadi `.env`, lalu isi `SECRET_KEY` dengan nilai acak:
   `python3 -c "import secrets; print(secrets.token_hex(32))"`. Ubah `KINERJA_PORT` bila port 8080 sudah dipakai layanan lain.
4. Jalankan kontainer: `docker compose up -d --build`.
5. Muat data awal dan terbitkan:
   `docker compose exec web flask impor data/2023.json data/2024.json data/2025.json data/2026.json --terbitkan --oleh hermes`
6. Buat akun admin (sandi minimal 12 karakter, diminta secara interaktif):
   `docker compose exec web flask buat-pengguna vano --peran admin`
   Akun editor dibuat dengan `--peran editor`.
7. Pasang konfigurasi Nginx dari `deploy/nginx-data.zivdec.io.conf` (sesuaikan port bila `KINERJA_PORT` diubah), lalu `sudo nginx -t && sudo systemctl reload nginx`.
8. Terbitkan sertifikat TLS: `sudo certbot --nginx -d data.zivdec.io`.
9. Periksa: `curl -s https://data.zivdec.io/healthz` harus menampilkan `{"status": "ok", ...}`.

## 3. Pembaruan rutin

| Peristiwa | Langkah |
|---|---|
| Pull request kode atau desain digabung ke `main` | `git pull && docker compose up -d --build` |
| Pull request data dari Claude (`data/<tahun>.json` berubah) | Setelah langkah di atas, jalankan `docker compose exec web flask impor data/<tahun>.json`. Data masuk sebagai draf; admin memeriksa pratinjau lalu menerbitkan dari panel, atau tambahkan `--terbitkan` bila pemilik proyek sudah menyetujui. Impor bersifat idempoten. |
| Admin memperbarui angka triwulan di panel | Tidak perlu tindakan server. Sinkronkan ke repositori dengan `docker compose exec web flask ekspor /data/ekspor`, salin berkas ke `data/`, lalu buka pull request `data/sinkron-<tanggal>`. |

Panel admin tersedia di `https://data.zivdec.io/admin/`.

## 4. Pemeriksaan sebelum terbit

1. Workflow GitHub Actions `uji` lulus (validasi data dan pytest).
2. Halaman pemeriksaan draf di panel admin tidak memuat galat atau peringatan.
3. Catatan M7 dan M8 pada data 2026 sudah dikonfirmasi pemilik proyek, atau pemilik proyek menyetujui terbit dengan catatan tersebut.
4. Tidak ada data pribadi di data maupun narasi (nomor telepon, NIP, alamat rumah).

## 5. Cadangan dan pemulihan

1. Cadangan harian melalui cron di VPS:
   `docker compose -f /opt/data-disbudpar-lkt/docker-compose.yml exec -T web flask cadangan /data/cadangan/kinerja-$(date +\%F).db`
   Perintah ini memakai SQLite backup API sehingga aman saat aplikasi berjalan. Salin folder cadangan ke luar VPS secara berkala.
2. Pemulihan: hentikan kontainer, salin berkas cadangan menjadi `/data/kinerja.db` di volume `kinerja-data`, lalu jalankan kembali.
3. Riwayat setiap versi dokumen juga tersimpan di tabel `riwayat` dan dapat diunduh dari panel admin.

## 6. Pemantauan

1. `GET /healthz` mengembalikan 200 bila basis data dapat diakses dan 503 bila tidak. Docker juga memeriksa endpoint ini setiap 30 detik.
2. Log aplikasi berupa JSON di stdout: `docker compose logs -f web`. Setiap baris permintaan memuat metode, path, status, durasi, ID permintaan, dan pengguna admin.
3. Peringatan yang perlu ditindaklanjuti: `masuk dikunci sementara` berulang (kemungkinan percobaan tebak sandi), `basis data sibuk`, dan `galat tak terduga`.
4. Pantau masa berlaku sertifikat TLS dan catat setiap rilis di `CHANGELOG.md`.
