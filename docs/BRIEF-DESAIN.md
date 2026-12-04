# Brief Desain untuk Codex

Dokumen ini berisi kebutuhan tampilan dari pemilik proyek. Keputusan visual (warna, tipografi, tata letak, animasi) sepenuhnya menjadi wewenang Codex.

## 1. Arahan pemilik proyek

1. Keluaran akhir berupa infografik yang indah dengan gaya desain macOS.
2. Setiap infografik disertai penjelasan tertulis yang sudah tersedia di HTML.
3. Situs menampilkan Tahun 2026 (posisi triwulan) dan Tahun 2023, 2024, 2025 (laporan tahunan).

## 2. Halaman yang perlu didesain

Situs kini dirender server (lihat `docs/ARSITEKTUR.md`). Struktur HTML, `id`, dan atribut data sama dengan versi statis, sehingga `assets/` dari cabang `desain/*` tetap berfungsi. Sejak versi dinamis, template berada di `templates/`.

| Halaman | Template | URL | Isi utama |
|---|---|---|---|
| Beranda | `templates/beranda.html` | `/` | Kartu tahun (`data-komponen="kartu-tahun"`), sorotan tahun terbaru (`kartu-angka`) |
| Laporan tahun berjalan | `templates/laporan.html` | `/2026/` | 11 bagian bernomor, 8 kartu angka, 7 figure grafik, 15 tabel (7 di dalam figure) |
| Laporan tahunan | `templates/laporan_tahunan.html` | `/2023/`, `/2024/`, `/2025/` | 8 bagian bernomor (2023) atau 9 bagian (2024, 2025), 4 kartu angka, 2 sampai 6 figure grafik (lihat bagian 3a) |
| Tahun belum diisi | `templates/tahun_disiapkan.html` | tahun baru dari panel admin | Status "halaman disiapkan" |
| Galat | `templates/galat.html` | 404, 500 | Pesan galat |
| Panel admin | `templates/admin/*.html` | `/admin/` | Formulir polos; boleh diberi gaya tetapi tidak wajib |

Pada pratinjau admin, `body` memiliki `data-pratinjau="ya"` dan `data-sumber-data` menunjuk ke `/admin/<tahun>/draf.json`.

## 3. Daftar grafik pada laporan 2026

| ID figure | Jenis yang disarankan konten | Data |
|---|---|---|
| `grafik-kunjungan` | batang per triwulan dengan garis pertumbuhan | `iku[id=kunjungan].triwulan` |
| `grafik-cagar-budaya` | progres 25 menuju 30 objek | `iku[id=cagar_budaya]` |
| `grafik-opk` | garis kumulatif 3, 6, 8 objek | `iku[id=opk].triwulan` |
| `grafik-akip` | nilai komponen terhadap bobot | `iku[id=akip].komponen` |
| `grafik-informasi` | batang per triwulan terhadap target 45 | `kinerja_bidang[1].informasi_per_tw` |
| `grafik-sanggar` | garis kumulatif terhadap target 22 sanggar | `kinerja_bidang[2].sanggar_dibina_kumulatif` |
| `grafik-anggaran` | batang horizontal pagu dan realisasi per program | `anggaran.program` |
| `tabel-ekraf-subsektor` | donat 6 subsektor | `kinerja_bidang[1].pelaku_ekraf_tervalidasi.per_subsektor` |

## 3a. Halaman format tahunan (2023, 2024, 2025)

`body` memiliki `data-format="tahunan"`. Bagian IKU berada di `section#capaian-iku` (h2) dengan subbagian `#iku-kunjungan`, `#iku-budaya`, dan `#iku-akip` (masing-masing h3), sehingga skrip ilustrasi yang menempel setelah `h3` pada `#iku-kunjungan` tetap berjalan.

| ID figure | Tahun | Jenis yang disarankan konten | Data | Status pada `assets/js/site.js` |
|---|---|---|---|---|
| `grafik-kunjungan-tahunan` | 2023-2025 | batang kunjungan per tahun (wisnus dan wisman) dengan garis pertumbuhan | `kunjungan_tahunan` | Belum ada; tabel tampil |
| `grafik-kunjungan` | 2025 | batang kunjungan per triwulan terhadap target | `iku[id=kunjungan].triwulan` (kunci `kunjungan`, `target`) | Berjalan |
| `grafik-kunjungan-destinasi` | 2025 | batang horizontal 18 destinasi | `kunjungan_destinasi` | Belum ada; tabel tampil |
| `grafik-budaya-rincian` | 2024, 2025 | donat cagar budaya dan OPK | `iku[id=budaya].rincian` | Belum ada; tabel tampil |
| `grafik-akip` | 2025 | nilai komponen terhadap bobot (`data-sumbu-y="nilai"`) | `iku[id=akip].komponen` | Berjalan |
| `grafik-anggaran` | 2023-2025 | batang horizontal pagu dan realisasi per program; kolom pagu awal tersedia pada 2023 dan 2024 | `anggaran.program` | Berjalan |

Uji tanpa tampilan pada 4 Desember 2026 dengan aset `main` (commit 6c0365d): tidak ada galat skrip; grafik tampil 1 (2023), 1 (2024), dan 3 (2025). Elemen `#iku-cagar-budaya` tidak ada pada halaman tahunan; ilustrasi Masjid Azizi dapat dipasang pada `#iku-budaya`.

Jenis grafik pada atribut `data-grafik` adalah saran dari sisi konten; Codex boleh memilih bentuk lain selama data yang ditampilkan sama.

## 4. Batasan

1. Angka, kalimat, judul, dan urutan bagian tidak diubah (lihat `AGENTS.md`).
2. Tabel di dalam `<figure>` dipertahankan untuk pembaca layar.
3. Format angka Indonesia: titik pemisah ribuan, koma desimal, `Rp` tanpa spasi.
4. Nilai negatif (pertumbuhan TW III -12,7%) dan nilai di atas 100% (realisasi Program Cagar Budaya 117,48%) perlu tampil jelas karena keduanya dirujuk catatan metodologi.
5. Catatan metodologi M1 sampai M9 dirujuk dengan `id` (`#M1` dan seterusnya); tautan ini perlu tetap berfungsi.
6. Halaman harus terbaca di ponsel karena sebagian besar pembaca pejabat daerah membuka melalui ponsel.
7. Pustaka grafik dimuat dari `cdn.jsdelivr.net` atau disertakan di `assets/js/`. Content-Security-Policy server hanya mengizinkan skrip dari situs sendiri dan `cdn.jsdelivr.net`, gambar dari situs sendiri dan `data:`, serta font dari situs sendiri; bila memerlukan sumber lain (misalnya Google Fonts), minta Hermes mengatur `KINERJA_CSP`.
8. Kolom TW IV kini tampil pada tabel bidang dan berisi `-` sampai data tersedia.
