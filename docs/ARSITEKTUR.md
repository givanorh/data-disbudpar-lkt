# Arsitektur Situs Dinamis

Situs data.zivdec.io berjalan sebagai aplikasi web Python (Flask) dengan basis data SQLite. Halaman dirender di server dari data yang tersimpan, angka turunan dihitung otomatis, dan pembaruan data dilakukan melalui panel admin tanpa menyunting HTML.

## 1. Konteks dan beban

1. Jenis komponen: aplikasi HTTP sinkron yang merender halaman, menyajikan JSON, dan menyediakan panel admin.
2. Perkiraan beban: di bawah 5 permintaan per detik pada puncak (pembaca situs pemerintah daerah) dan 1 sampai 3 pengguna admin. Satu proses Gunicorn dengan 4 thread memadai untuk VPS kecil.
3. Basis data: SQLite dalam mode WAL. Pilihan ini cukup untuk satu server dengan penulis tunggal dan tidak memerlukan layanan basis data terpisah.

## 2. Model data

| Tabel | Isi | Invarian yang dijaga di skema |
|---|---|---|
| `laporan_tahun` | Satu baris per tahun: dokumen draf, dokumen terbit, nomor versi | `tahun` 2000-2100; dokumen wajib JSON valid; `versi_terbit` tidak melebihi `versi` |
| `riwayat` | Salinan dokumen setiap kali diimpor, diubah, atau diterbitkan | `aksi` hanya `impor`, `ubah`, `terbit`; hash SHA-256 64 karakter |
| `pengguna` | Akun admin dan editor | nama pengguna unik; `peran` hanya `editor` atau `admin` |

Data satu tahun disimpan sebagai satu dokumen JSON (skema di `docs/SKEMA-DATA.md`). Bentuk dokumen ini sama dengan `/data/<tahun>.json` yang dibaca skrip grafik Codex, sehingga desain tetap berfungsi. Struktur indikator antartahun tidak seragam, sehingga dokumen per tahun lebih sederhana dirawat daripada puluhan tabel relasional.

Alur status: dokumen diimpor atau diubah sebagai **draf**, diperiksa oleh aturan validasi, lalu **diterbitkan** oleh pengguna berperan admin. Halaman publik hanya membaca dokumen terbit.

Angka turunan (jumlah kumulatif, persentase realisasi, kebutuhan Triwulan IV, total anggaran per kelompok) tidak disimpan. Angka tersebut dihitung oleh `kinerja/turunan.py` setiap kali data berubah dan dapat dipanggil di narasi dengan token `[[nama_token]]`.

## 3. Penanganan kegagalan

| Kondisi | Respons |
|---|---|
| Tahun tidak terdaftar | 404 |
| Tahun terdaftar tetapi belum terbit atau belum diisi | Halaman "disiapkan" (200) |
| JSON impor tidak valid atau struktur salah | 400 dengan daftar galat; data tidak berubah |
| Aturan aritmetika gagal | Draf tetap tersimpan dengan daftar peringatan; penerbitan ditolak |
| Dua admin menyimpan bersamaan | 409; perubahan kedua ditolak dan diminta memuat ulang (kunci optimistis berbasis nomor versi) |
| Basis data terkunci lebih dari 5 detik | 503 dan dicatat di log |
| Unggahan di atas 1 MB | 413 |
| Token CSRF tidak ada atau salah | 400 |
| Gagal masuk berulang | Dikunci 15 menit setelah 5 kali gagal per alamat IP dan nama pengguna |

## 4. Otorisasi

1. Publik: membaca halaman, `/data/<tahun>.json`, dan `/api/v1/` untuk dokumen terbit saja.
2. Editor: mengubah draf (formulir triwulan, narasi, JSON penuh), pratinjau, dan melihat riwayat.
3. Admin: semua hak editor ditambah menerbitkan draf.
4. Akun dibuat hanya melalui perintah CLI di server (`flask --app kinerja buat-pengguna`). Tidak ada pendaftaran melalui web.

## 5. Idempotensi dan konkurensi

1. Impor dokumen yang isinya sama dengan draf tidak membuat versi baru (dibandingkan dengan hash SHA-256).
2. Penerbitan draf yang sama dengan dokumen terbit tidak membuat versi baru.
3. Setiap simpan memakai `UPDATE ... WHERE versi = ?`; bila versi berubah, penyimpanan ditolak (409).

## 6. Observabilitas

1. Log JSON per permintaan ke stdout: metode, path, status, durasi (ms), ID permintaan, pengguna admin bila ada.
2. Header `X-Request-ID` dikirim balik untuk penelusuran.
3. Aksi admin (impor, ubah, terbit, masuk, gagal masuk) dicatat dengan tingkat INFO atau WARNING.
4. `/healthz` menguji koneksi basis data dan mengembalikan 200 atau 503.

## 7. Keamanan

1. Jinja2 autoescape aktif; Markdown narasi dirender tanpa HTML mentah.
2. Token narasi diganti dari daftar nilai yang dihitung, bukan dievaluasi sebagai template.
3. Sandi di-hash (scrypt dari Werkzeug); cookie sesi HttpOnly, SameSite=Lax, Secure di produksi.
4. `SECRET_KEY` wajib di produksi; aplikasi menolak berjalan tanpa nilai ini.
5. Header keamanan: Content-Security-Policy, X-Content-Type-Options, Referrer-Policy, frame-ancestors none.

## 8. Pembagian berkas

| Lokasi | Pemilik |
|---|---|
| `kinerja/` (kode aplikasi), `data/`, `docs/`, `tests/` | Claude |
| `templates/` (struktur dan teks tetap) | Claude; Codex boleh menambah kelas dan pembungkus |
| `assets/` | Codex |
| `Dockerfile`, `docker-compose.yml`, `deploy/` | Hermes (versi awal disiapkan Claude) |
