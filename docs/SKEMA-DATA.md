# Skema Data Tahunan

Setiap tahun disimpan sebagai satu dokumen JSON, di basis data dan sebagai salinan `data/<tahun>.json`. Contoh lengkap: `data/2026.json`. Aturan pemeriksaan ada di `kinerja/validasi.py`.

## 1. Kunci tingkat atas

| Kunci | Tipe | Isi |
|---|---|---|
| `tahun` | bilangan bulat | Tahun anggaran |
| `status` | teks | `terisi` atau `belum diisi`; aturan angka hanya diperiksa untuk `terisi` |
| `format` | teks | Tidak diisi untuk format triwulan (2026); `tahunan` untuk tahun yang ditutup dengan LAKIP (bagian 6) |
| `posisi_data` | teks | Keterangan posisi data, misalnya "Triwulan III (bahan paparan ... 16 November 2026)" |
| `posisi_tw` | 1-4 | Triwulan terakhir yang datanya tersedia |
| `dasar_perencanaan` | objek | RPJMD, Renstra, sasaran RPJMD, tujuan dinas, PK |
| `kerangka.penanggung_jawab` | daftar | Sasaran, unit pengampu, program (Tabel 2.2) |
| `iku` | daftar | Indikator Kinerja Utama Kepala Dinas (lihat bagian 2) |
| `kinerja_bidang` | daftar | Indikator per bidang dan sekretariat (lihat bagian 3) |
| `anggaran` | objek | `program` (kode, program, kelompok, pagu, realisasi, catatan), `catatan_total`, angka tertulis di paparan |
| `rencana_aksi_kegiatan` | daftar | unit, kegiatan, target, anggaran, realisasi, progres |
| `tindak_lanjut_lhe` | objek | `tahun_rekomendasi`, `jumlah_rekomendasi`, `rekomendasi` [{teks, status}] |
| `tindak_lanjut_lhe_2025` | objek | Ringkasan tindak lanjut LHE tahun sebelumnya |
| `kendala_dan_strategi` | daftar | id, judul, kendala, strategi, narasi |
| `prestasi` | daftar | {tahun, prestasi} |
| `cagar_budaya_ditetapkan` | daftar | Nama cagar budaya yang telah ditetapkan |
| `agenda`, `judul_agenda` | daftar teks, teks | Agenda triwulan atau tahun berikutnya (boleh memuat token) |
| `catatan_metodologi` | objek | `M1`: {judul, isi}, dan seterusnya |
| `sumber_utama` | daftar teks | Dokumen sumber utama |
| `istilah` | daftar | {istilah, definisi} |
| `narasi` | objek | Paragraf Markdown per bagian (lihat bagian 4) |

## 2. Struktur satu IKU

```json
{
  "id": "kunjungan",
  "sasaran": "Meningkatkan Kunjungan Pariwisata Langkat",
  "indikator": "Persentase Pertumbuhan Kunjungan Wisatawan",
  "target_pk": 33.9,
  "target_renstra": 2.2,
  "baseline": {"tahun": 2025, "realisasi_pct": 31.7, "jumlah_kunjungan": 274671, "wisnus": 253203, "wisman": 21468},
  "triwulan": [{"tw": 1, "kunjungan": 54010, "pertumbuhan_pct": 1.05}],
  "tampil": {"realisasi_sebelumnya": "31,7%", "target_pk": "33,9%", "target_renstra": "2,2%"},
  "catatan": ["M1", "M2"]
}
```

Nilai `id` yang dikenali templat: `kunjungan`, `cagar_budaya`, `opk`, `akip`. Indikator cagar budaya dan OPK memakai `basis_jumlah` (pembagi persentase) dan `objek_kumulatif` per triwulan.

## 3. Struktur satu bidang

| Kunci | Isi |
|---|---|
| `id` | `bidang-destinasi`, `bidang-pemasaran`, `bidang-kebudayaan`, `bidang-sekretariat` (dipakai sebagai id bagian) |
| `bidang` | Nama bidang |
| `indikator` | [{sasaran, indikator, target, tw1, tw2, tw3, tw4, keterangan}]; nilai triwulan berupa teks tampilan |
| `grafik` | Opsional: {id, jenis, jalur, target} untuk membungkus tabel bidang dalam figure grafik |
| `informasi_per_tw`, `sanggar_dibina_kumulatif` | Opsional: 4 angka per triwulan (null bila belum ada) |
| `pelatihan`, `pelaku_ekraf_tervalidasi`, `museum` | Opsional: rincian bidang |
| `target_tenaga_terlatih`, `target_informasi`, `target_pelaku`, `target_sanggar_pct`, `basis_sanggar` | Angka target untuk perhitungan turunan |

## 4. Narasi dan token

Kunci narasi yang dirender templat: `pengantar`, `ringkasan`, `kerangka-tujuan`, `kerangka-iku`, `kerangka-iku-penutup`, `kerangka-cascading`, `iku-kunjungan`, `iku-kunjungan-analisis`, `iku-kunjungan-penutup`, `iku-cagar-budaya`, `iku-opk`, `iku-opk-penutup`, `iku-akip`, `iku-akip-penutup`, `<id bidang>`, `<id bidang>-penutup`, `anggaran-program`, `anggaran-program-penutup`, `lhe`, `prestasi`, `agenda`, `metodologi-status`.

Narasi ditulis dalam Markdown tanpa HTML. Angka turunan ditulis sebagai token, misalnya `[[kunjungan_kumulatif]]` atau `[[anggaran_persen]]`. Daftar token beserta nilainya tersedia di halaman pemeriksaan draf pada panel admin. Token yang tidak tersedia menahan penerbitan.

## 5. Aturan nilai

1. Angka ditulis sebagai bilangan murni (titik desimal, tanpa pemisah ribuan). Format Indonesia diterapkan saat dirender.
2. Rupiah ditulis dalam satuan rupiah penuh.
3. Nilai yang belum tersedia ditulis `null`, bukan `0`.
4. Angka turunan tidak disimpan di dokumen.

## 6. Format tahunan

Dokumen dengan `"format": "tahunan"` (2023, 2024, 2025) dirender oleh `templates/laporan_tahunan.html`, dihitung oleh `kinerja/tahunan.py`, dan wajib memakai `posisi_tw` = 4.

| Kunci | Isi |
|---|---|
| `dasar_perencanaan` | `rpjmd`, `renstra`, `perjanjian_kinerja`, `sasaran` (daftar) |
| `iku[]` | `id` (`kunjungan`, `budaya`, `akip`), `sasaran`, `indikator`, `satuan` (`persen`, `objek`, `predikat`), `formula`, `target_pk_murni` (teks, opsional), `target` (teks), `target_nilai` (angka), `realisasi` (teks), `realisasi_nilai` (angka atau null), `capaian_tertulis` (teks LAKIP atau null), `catatan` |
| `iku[id=kunjungan].triwulan[]` | `tw`, `kunjungan`, `target` (opsional; 2025) |
| `iku[id=budaya]` | `rincian` {`cagar_budaya`, `opk`}, `label` untuk kartu angka |
| `iku[id=akip]` | `predikat`, `realisasi_sebelumnya` {`tahun`, `skor`, `predikat`}, `komponen[]` {`komponen`, `bobot`, `nilai`}, `pembanding` |
| `kunjungan_tahunan[]` | `tahun`, `wisnus`, `wisman`, `jumlah`; wajib memuat tahun N dan N-1 |
| `kunjungan_destinasi[]` | `destinasi`, `wisnus`, `wisman`, `jumlah` (opsional) |
| `cagar_budaya[]`, `opk_dilestarikan[]` | {`nama`, `kategori`} dan {`nama`, `jumlah_objek`} |
| `kinerja_bidang[]` | `id`, `bidang`, `indikator[]` {`indikator`, `target`, `realisasi`, `keterangan`} dalam teks |
| `anggaran` | `posisi`, `program[]` {`kode`, `program`, `kelompok` (`pariwisata`, `kebudayaan`, `penunjang`), `pagu_awal` (opsional), `pagu`, `realisasi`, `catatan`}, `jumlah_realisasi_tertulis`, `catatan_total`, `pendapatan` {`uraian`, `target`, `realisasi`} |
| `kendala_dan_strategi[]` | `id`, `judul`, `kendala`, `strategi[]`, `narasi` |
| `prestasi[]` | `tahun`, `prestasi`, `catatan` (opsional) |

Kunci narasi: `pengantar`, `ringkasan`, `kerangka`, `iku-kunjungan`, `iku-kunjungan-triwulan`, `iku-kunjungan-destinasi`, `iku-budaya`, `iku-akip`, `kinerja-bidang`, `anggaran`, `prestasi`, `metodologi-status`.

Aplikasi menghitung ulang pertumbuhan kunjungan, capaian kunjungan dengan metode LAKIP (kunjungan N dibagi kunjungan N-1 yang dinaikkan sebesar target), capaian objek, rasio komponen AKIP, serta jumlah dan persentase anggaran. Selisih antara angka tertulis dan hasil hitung ulang sebesar 0,05 poin atau lebih wajib dirujuk catatan metodologi. Token yang tersedia antara lain `kunjungan_jumlah`, `pertumbuhan_hitung`, `target_kunjungan_jumlah`, `capaian_kunjungan_hitung`, `budaya_capaian_hitung`, `akip_skor`, `akip_kenaikan`, `anggaran_pagu`, `anggaran_persen`, `anggaran_tambahan`, `program_terendah`, dan `pad_persen`; daftar lengkap tampil di halaman pemeriksaan draf.

