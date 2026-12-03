# Skema Data Tahunan

Setiap tahun memiliki satu berkas `data/<tahun>.json`. Contoh lengkap: `data/2026.json`.

## 1. Kunci tingkat atas

| Kunci | Tipe | Isi |
|---|---|---|
| `tahun` | angka | Tahun anggaran |
| `status` | teks | `terisi` atau `belum diisi`; validasi angka hanya berjalan untuk `terisi` |
| `posisi_data` | teks | Triwulan dan tanggal dokumen acuan |
| `dasar_perencanaan` | objek | RPJMD, Renstra, sasaran RPJMD, tujuan dinas, PK |
| `iku` | daftar | Indikator Kinerja Utama Kepala Dinas |
| `kinerja_bidang` | daftar | Indikator per bidang dan sekretariat |
| `anggaran` | objek | Pagu dan realisasi per program |
| `rencana_aksi_kegiatan` | daftar | Kegiatan utama, target, anggaran, progres |
| `tindak_lanjut_lhe`, `tindak_lanjut_lhe_2025` | objek | Rekomendasi LHE dan statusnya |
| `kendala_dan_strategi` | daftar | Kendala per isu dan langkah yang ditempuh |
| `prestasi` | daftar | Prestasi beserta tahun |
| `catatan_metodologi` | objek | Kode `M1`, `M2`, dan seterusnya |

## 2. Struktur satu IKU

```json
{
  "id": "kunjungan",
  "sasaran": "...",
  "indikator": "...",
  "satuan": "persen",
  "target_pk": 33.9,
  "target_renstra": 2.2,
  "baseline": {"tahun": 2025, "realisasi_pct": 31.7},
  "triwulan": [{"tw": 1, "...": "..."}],
  "penanggung_jawab": ["..."],
  "sumber": ["path berkas di folder Drive SAKIP"],
  "catatan": ["M1"]
}
```

## 3. Aturan nilai

1. Angka ditulis sebagai bilangan murni (titik desimal, tanpa pemisah ribuan). Format Indonesia diterapkan di HTML.
2. Rupiah ditulis dalam satuan rupiah penuh, bukan juta atau miliar.
3. Nilai yang belum tersedia ditulis `null`, bukan `0`.
4. Pemeriksaan aritmetika khusus tahun 2026 ada di `scripts/validasi.py`. Saat mengisi tahun lain, tambahkan pemeriksaan untuk tahun tersebut.
