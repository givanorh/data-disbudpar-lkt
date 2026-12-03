# Panduan Operasional untuk Hermes

## 1. Sifat situs

Situs statis (HTML, CSS, JavaScript, JSON) tanpa proses build dan tanpa basis data. Semua berkas di akar repositori dapat disajikan langsung oleh web server.

## 2. Penerbitan ke VPS

1. Arahkan DNS `data.zivdec.io` (rekaman A) ke alamat IP VPS Hostinger.
2. Klon repositori ke direktori web, misalnya `/var/www/data.zivdec.io`.
3. Konfigurasi web server (contoh Nginx):

```
server {
    server_name data.zivdec.io;
    root /var/www/data.zivdec.io;
    index index.html;
    location / { try_files $uri $uri/ =404; }
    location ~ /\.(git|github) { deny all; }
    location ~ ^/(docs|scripts)/ { deny all; }
    location ~ \.md$ { deny all; }
}
```

4. Terbitkan sertifikat TLS dengan Certbot.
5. Pembaruan: `git pull origin main` setelah pull request digabungkan dan `python3 scripts/validasi.py` lulus.

## 3. Pemeriksaan sebelum terbit

1. `python3 scripts/validasi.py` lulus tanpa GAGAL.
2. Catatan M7 dan M8 pada `data/2026.json` sudah dikonfirmasi pemilik proyek, atau pemilik proyek menyetujui terbit dengan catatan tersebut.
3. Tidak ada data pribadi di HTML maupun JSON (nomor telepon, NIP, alamat rumah).

## 4. Pemeliharaan

1. Cadangan harian direktori web dan konfigurasi Nginx.
2. Pemantauan ketersediaan `https://data.zivdec.io` dan masa berlaku sertifikat.
3. Catat setiap rilis di `CHANGELOG.md`.
