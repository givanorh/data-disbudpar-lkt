"""Aturan validasi dokumen data satu tahun.

Tiga tingkat hasil:
- "galat": struktur salah; dokumen ditolak dan tidak disimpan.
- "peringatan": aturan aritmetika atau konsistensi gagal; dokumen boleh disimpan
  sebagai draf, tetapi tidak boleh diterbitkan.
- "ok": pemeriksaan lulus (untuk laporan CLI).
"""
import math

from . import narasi, tahunan
from .turunan import FORMAT_TAHUNAN, cari_iku, hitung

FORMAT_SAH = {None, FORMAT_TAHUNAN}

STATUS_SAH = {"terisi", "belum diisi"}
# Narasi yang hanya dirender bila syaratnya terpenuhi (lihat templates/laporan.html).
NARASI_BERSYARAT = {
    "iku-kunjungan-analisis": lambda h: bool(h.get("kunjungan", {}).get("kebutuhan")),
    "iku-kunjungan-penutup": lambda h: bool(h.get("kunjungan", {}).get("kebutuhan")),
}


class Hasil:
    def __init__(self):
        self.butir = []

    def cek(self, kondisi, pesan, tingkat="peringatan"):
        self.butir.append(("ok" if kondisi else tingkat, pesan))
        return kondisi

    def galat(self, pesan):
        self.butir.append(("galat", pesan))

    @property
    def galat_list(self):
        return [p for t, p in self.butir if t == "galat"]

    @property
    def peringatan_list(self):
        return [p for t, p in self.butir if t == "peringatan"]

    @property
    def lulus_list(self):
        return [p for t, p in self.butir if t == "ok"]

    @property
    def boleh_simpan(self):
        return not self.galat_list

    @property
    def boleh_terbit(self):
        return not self.galat_list and not self.peringatan_list


def _angka(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def periksa(d, tahun=None):
    h = Hasil()
    if not isinstance(d, dict):
        h.galat("dokumen harus berupa objek JSON")
        return h
    if not isinstance(d.get("tahun"), int):
        h.galat("kunci 'tahun' wajib berupa bilangan bulat")
        return h
    if tahun is not None and d["tahun"] != tahun:
        h.galat(f"kunci 'tahun' ({d['tahun']}) tidak sama dengan tahun tujuan ({tahun})")
    if d.get("status") not in STATUS_SAH:
        h.galat("kunci 'status' wajib 'terisi' atau 'belum diisi'")
        return h
    if d["status"] != "terisi":
        h.cek(True, f"{d['tahun']}: status '{d['status']}', pemeriksaan angka dilewati")
        return h

    if d.get("format") not in FORMAT_SAH:
        h.galat(f"kunci 'format' wajib '{FORMAT_TAHUNAN}' atau tidak diisi")
        return h
    if d.get("format") == FORMAT_TAHUNAN:
        tahunan.periksa_struktur(d, h)
        if h.galat_list:
            return h
        tahunan.periksa_aturan(d, h)
        _token_narasi(d, h)
        return h
    _struktur(d, h)
    if h.galat_list:
        return h
    _aturan(d, h)
    _token_narasi(d, h)
    return h


def _struktur(d, h):
    for kunci, tipe in (("iku", list), ("kinerja_bidang", list), ("anggaran", dict),
                        ("narasi", dict), ("catatan_metodologi", dict)):
        if not isinstance(d.get(kunci), tipe):
            h.galat(f"kunci '{kunci}' wajib ada dengan tipe {tipe.__name__}")
    if h.galat_list:
        return
    if d.get("posisi_tw") not in (1, 2, 3, 4):
        h.galat("'posisi_tw' wajib bernilai 1 sampai 4")
    for i, x in enumerate(d["iku"]):
        if not isinstance(x, dict) or not x.get("id") or not isinstance(x.get("triwulan", []), list):
            h.galat(f"iku[{i}] wajib memiliki 'id' dan daftar 'triwulan'")
            continue
        for tw in x.get("triwulan", []):
            for k, v in tw.items():
                if k != "tw" and v is not None and not _angka(v):
                    h.galat(f"iku '{x['id']}' TW {tw.get('tw')}: '{k}' wajib angka atau null")
    for i, b in enumerate(d["kinerja_bidang"]):
        if not b.get("id") or not isinstance(b.get("indikator"), list):
            h.galat(f"kinerja_bidang[{i}] wajib memiliki 'id' dan daftar 'indikator'")
        for kunci in ("informasi_per_tw", "sanggar_dibina_kumulatif"):
            if kunci in b and (len(b[kunci]) != 4 or any(v is not None and not _angka(v) for v in b[kunci])):
                h.galat(f"{b.get('id')}: '{kunci}' wajib 4 nilai angka atau null")
    for p in d["anggaran"].get("program", []):
        for k in ("pagu", "realisasi"):
            if not _angka(p.get(k)):
                h.galat(f"anggaran program {p.get('kode')}: '{k}' wajib angka")
    for k, v in d["narasi"].items():
        if not isinstance(v, str):
            h.galat(f"narasi '{k}' wajib berupa teks")
    for k, v in d["catatan_metodologi"].items():
        if not (isinstance(v, dict) and v.get("judul") and v.get("isi")):
            h.galat(f"catatan metodologi {k} wajib memiliki 'judul' dan 'isi'")


def _aturan(d, h):
    # Kunjungan wisatawan
    k = cari_iku(d, "kunjungan")
    if k:
        b = k.get("baseline", {})
        if {"wisnus", "wisman", "jumlah_kunjungan"} <= b.keys():
            h.cek(b["wisnus"] + b["wisman"] == b["jumlah_kunjungan"],
                  f"kunjungan {b.get('tahun')}: wisnus + wisman = {b['wisnus'] + b['wisman']:,} (tertulis {b['jumlah_kunjungan']:,})")
        if {"target_pk", "target_renstra"} <= k.keys() and "realisasi_pct" in b:
            h.cek(math.isclose(b["realisasi_pct"] + k["target_renstra"], k["target_pk"], abs_tol=0.001),
                  "target PK = realisasi tahun sebelumnya + target Renstra")
        for x in k.get("triwulan", []):
            if x.get("kunjungan") is not None:
                h.cek(x["kunjungan"] >= 0, f"kunjungan TW {x['tw']} tidak negatif")

    # Cagar budaya dan OPK: persentase sesuai objek / basis
    for ident in ("cagar_budaya", "opk"):
        x = cari_iku(d, ident)
        if not x or not x.get("basis_jumlah"):
            continue
        basis = x["basis_jumlah"]
        sebelumnya = None
        for tw in x.get("triwulan", []):
            if tw.get("objek_kumulatif") is None:
                continue
            hitung_pct = tw["objek_kumulatif"] / basis * 100
            h.cek(tw.get("pct") is not None and abs(hitung_pct - tw["pct"]) < 0.02,
                  f"{ident} TW {tw['tw']}: {tw['objek_kumulatif']}/{basis} = {hitung_pct:.2f}% (tertulis {tw.get('pct')}%)")
            if sebelumnya is not None:
                h.cek(tw["objek_kumulatif"] >= sebelumnya, f"{ident} TW {tw['tw']}: angka kumulatif tidak menurun")
            sebelumnya = tw["objek_kumulatif"]
    opk = cari_iku(d, "opk")
    if opk and opk.get("objek_terealisasi") is not None:
        akhir = [t for t in opk["triwulan"] if t.get("objek_kumulatif") is not None]
        if akhir:
            h.cek(len(opk["objek_terealisasi"]) == akhir[-1]["objek_kumulatif"],
                  f"daftar OPK terealisasi berisi {len(opk['objek_terealisasi'])} objek (kumulatif {akhir[-1]['objek_kumulatif']})")
    cb = cari_iku(d, "cagar_budaya")
    if cb and d.get("cagar_budaya_ditetapkan") is not None:
        akhir = [t for t in cb["triwulan"] if t.get("objek_kumulatif") is not None]
        jumlah = akhir[-1]["objek_kumulatif"] if akhir else cb.get("baseline", {}).get("objek")
        h.cek(len(d["cagar_budaya_ditetapkan"]) == jumlah,
              f"daftar cagar budaya berisi {len(d['cagar_budaya_ditetapkan'])} objek (tercatat {jumlah})")

    # AKIP
    akip = cari_iku(d, "akip")
    if akip and akip.get("komponen") and akip.get("realisasi"):
        h.cek(sum(x["bobot"] for x in akip["komponen"]) == 100, "bobot komponen AKIP = 100")
        for kolom in ("nilai_2025", "nilai_2026", "nilai"):
            if all(kolom in x for x in akip["komponen"]):
                total = round(sum(x[kolom] for x in akip["komponen"]), 2)
                h.cek(math.isclose(total, akip["realisasi"]["skor"], abs_tol=0.001),
                      f"AKIP {kolom}: jumlah komponen {total} = skor {akip['realisasi']['skor']}")

    # Bidang
    for b in d["kinerja_bidang"]:
        ek = b.get("pelaku_ekraf_tervalidasi")
        if ek:
            h.cek(sum(ek["per_subsektor"].values()) == ek["jumlah"],
                  f"{b['id']}: jumlah pelaku per subsektor = {ek['jumlah']}")
        seri = [v for v in b.get("sanggar_dibina_kumulatif", []) if v is not None]
        h.cek(seri == sorted(seri), f"{b['id']}: sanggar kumulatif tidak menurun")

    # Anggaran
    ang = d["anggaran"]
    catatan = d["catatan_metodologi"]
    for p in ang.get("program", []):
        h.cek(p["pagu"] >= 0 and p["realisasi"] >= 0, f"anggaran {p['kode']}: pagu dan realisasi tidak negatif")
        if p["pagu"] and p["realisasi"] > p["pagu"]:
            h.cek(bool(p.get("catatan")), f"anggaran {p['kode']}: realisasi melebihi pagu wajib disertai catatan metodologi")
    if ang.get("jumlah_pagu_tertulis_di_paparan") is not None:
        pagu = sum(p["pagu"] for p in ang.get("program", []))
        if pagu != ang["jumlah_pagu_tertulis_di_paparan"]:
            h.cek(bool(ang.get("catatan_total")),
                  "selisih jumlah pagu tertulis dan hasil penjumlahan wajib disertai catatan metodologi")

    # LHE
    lhe = d.get("tindak_lanjut_lhe") or {}
    if lhe.get("rekomendasi") is not None and lhe.get("jumlah_rekomendasi") is not None:
        h.cek(len(lhe["rekomendasi"]) == lhe["jumlah_rekomendasi"], "jumlah rekomendasi LHE sesuai daftar")

    # Rujukan catatan metodologi
    rujukan = set()
    for x in d["iku"] + d["kinerja_bidang"]:
        rujukan |= set(x.get("catatan", []))
    rujukan |= set(ang.get("catatan", [])) | set(ang.get("catatan_total", []))
    for p in ang.get("program", []):
        rujukan |= set(p.get("catatan", []))
    rujukan |= set((d.get("tindak_lanjut_lhe_2025") or {}).get("catatan", []))
    for kode in sorted(rujukan):
        h.cek(kode in catatan, f"catatan metodologi {kode} tersedia")
    for kode in sorted(set(catatan) - rujukan):
        h.cek(False, f"catatan metodologi {kode} tidak dirujuk oleh data")



def _token_narasi(d, h):
    h_turunan = hitung(d)
    token = h_turunan["token"]
    teks = [(k, v) for k, v in d["narasi"].items()
            if k not in NARASI_BERSYARAT or NARASI_BERSYARAT[k](h_turunan)]
    teks += [(f"agenda[{i}]", x) for i, x in enumerate(d.get("agenda", []))]
    teks += [(f"kendala {x.get('id')}", x.get("narasi", "")) for x in d.get("kendala_dan_strategi", [])]
    tak_dikenal = {nama: narasi.token_tak_dikenal(isi, token) for nama, isi in teks}
    tak_dikenal = {k: v for k, v in tak_dikenal.items() if v}
    h.cek(not tak_dikenal, "semua token narasi tersedia" if not tak_dikenal
          else f"token narasi tidak tersedia: {tak_dikenal}")
