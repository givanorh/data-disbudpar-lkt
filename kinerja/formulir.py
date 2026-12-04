"""Isian formulir pembaruan triwulan dan narasi.

Daftar isian dibangkitkan dari dokumen draf. Server hanya menerima jalur yang
ada di daftar ini, sehingga formulir tidak dapat mengubah kunci lain.
"""
import copy
import re

from .format import ROMAWI, rupiah, triwulan

LABEL = {
    "kunjungan": "Jumlah kunjungan (orang)",
    "pertumbuhan_pct": "Pertumbuhan (%)",
    "objek_kumulatif": "Objek kumulatif",
    "pct": "Persentase (%)",
    "penetapan_baru": "Penetapan baru (objek)",
    "target": "Target kunjungan (orang)",
}
BULAT = {"kunjungan", "objek_kumulatif", "penetapan_baru"}
SERI_BIDANG = (("informasi_per_tw", "Informasi pemasaran dipublikasikan"),
               ("sanggar_dibina_kumulatif", "Sanggar dibina (kumulatif)"))


def _isian(jalur, label, jenis, nilai):
    return {"jalur": jalur, "label": label, "jenis": jenis, "nilai": nilai, "tampil": tampil(nilai, jenis)}


def tampil(nilai, jenis):
    if nilai is None:
        return ""
    if jenis == "desimal":
        return str(nilai).replace(".", ",")
    return str(nilai)


def grup_tahunan(d):
    """Isian untuk dokumen format tahunan: target dan realisasi tahunan, bukan seri triwulan."""
    grup = [{"judul": "Posisi data", "isian": [
        _isian("posisi_data", "Keterangan posisi data", "teks", d.get("posisi_data"))]}]
    for i, x in enumerate(d.get("iku", [])):
        isian = [
            _isian(f"iku.{i}.target", "Target (teks tampilan)", "teks", x.get("target")),
            _isian(f"iku.{i}.realisasi", "Realisasi (teks tampilan)", "teks", x.get("realisasi")),
            _isian(f"iku.{i}.capaian_tertulis", "Capaian tertulis pada LAKIP", "teks", x.get("capaian_tertulis")),
        ]
        if "target_nilai" in x:
            isian.append(_isian(f"iku.{i}.target_nilai", "Target (angka)", "desimal", x.get("target_nilai")))
        if "realisasi_nilai" in x:
            isian.append(_isian(f"iku.{i}.realisasi_nilai", "Realisasi (angka)", "desimal", x.get("realisasi_nilai")))
        for j, tw in enumerate(x.get("triwulan", [])):
            for k in ("kunjungan", "target"):
                if k in tw:
                    isian.append(_isian(f"iku.{i}.triwulan.{j}.{k}", f"{triwulan(tw['tw'])}: {LABEL.get(k, k)}",
                                        "bulat", tw.get(k)))
        grup.append({"judul": f"IKU: {x.get('indikator', x.get('id'))}", "isian": isian})
    for i, b in enumerate(d.get("kinerja_bidang", [])):
        isian = []
        for j, ind in enumerate(b.get("indikator", [])):
            for k in ("target", "realisasi", "keterangan"):
                isian.append(_isian(f"kinerja_bidang.{i}.indikator.{j}.{k}", f"{ind['indikator']}: {k}", "teks",
                                    ind.get(k)))
        grup.append({"judul": b.get("bidang", b.get("id")), "isian": isian})
    ang = d.get("anggaran") or {}
    if ang.get("program"):
        isian = [_isian("anggaran.posisi", "Posisi data anggaran", "teks", ang.get("posisi"))]
        for i, p in enumerate(ang["program"]):
            isian.append(_isian(f"anggaran.program.{i}.pagu", f"Pagu akhir {p['program']}", "bulat", p.get("pagu")))
            isian.append(_isian(f"anggaran.program.{i}.realisasi", f"Realisasi {p['program']}", "bulat",
                                p.get("realisasi")))
        grup.append({"judul": "Realisasi anggaran", "isian": isian})
    return grup


def grup_triwulan(d):
    if d.get("format") == "tahunan":
        return grup_tahunan(d)
    grup = [{"judul": "Posisi data", "isian": [
        _isian("posisi_tw", "Posisi triwulan data (1 sampai 4)", "bulat", d.get("posisi_tw")),
        _isian("posisi_data", "Keterangan posisi data", "teks", d.get("posisi_data")),
    ]}]
    for i, x in enumerate(d.get("iku", [])):
        isian = []
        for j, tw in enumerate(x.get("triwulan", [])):
            for k, v in tw.items():
                if k == "tw":
                    continue
                isian.append(_isian(f"iku.{i}.triwulan.{j}.{k}", f"{triwulan(tw['tw'])}: {LABEL.get(k, k)}",
                                    "bulat" if k in BULAT else "desimal", v))
        if isian:
            grup.append({"judul": f"IKU: {x.get('indikator', x.get('id'))}", "isian": isian})
    for i, b in enumerate(d.get("kinerja_bidang", [])):
        isian = []
        for j, ind in enumerate(b.get("indikator", [])):
            for n in (1, 2, 3, 4):
                isian.append(_isian(f"kinerja_bidang.{i}.indikator.{j}.tw{n}",
                                    f"{ind['indikator']}: TW {ROMAWI[n]}", "teks", ind.get(f"tw{n}")))
            isian.append(_isian(f"kinerja_bidang.{i}.indikator.{j}.keterangan",
                                f"{ind['indikator']}: keterangan", "teks", ind.get("keterangan")))
        for kunci, label in SERI_BIDANG:
            if kunci in b:
                for n in range(4):
                    isian.append(_isian(f"kinerja_bidang.{i}.{kunci}.{n}", f"{label}: TW {ROMAWI[n + 1]}",
                                        "bulat", b[kunci][n]))
        grup.append({"judul": b.get("bidang", b.get("id")), "isian": isian})
    ang = d.get("anggaran") or {}
    if ang.get("program"):
        isian = [_isian("anggaran.posisi", "Posisi data anggaran", "teks", ang.get("posisi"))]
        for i, p in enumerate(ang["program"]):
            isian.append(_isian(f"anggaran.program.{i}.realisasi",
                                f"Realisasi {p['program']} (pagu {rupiah(p['pagu'])})", "bulat", p.get("realisasi")))
        grup.append({"judul": "Realisasi anggaran", "isian": isian})
    return grup


def grup_narasi(d):
    isian = [_isian(f"narasi.{k}", k, "panjang", v) for k, v in (d.get("narasi") or {}).items()]
    for i, k in enumerate(d.get("kendala_dan_strategi") or []):
        isian.append(_isian(f"kendala_dan_strategi.{i}.narasi", f"Kendala: {k.get('judul')}", "panjang", k.get("narasi")))
    agenda = d.get("agenda")
    if agenda is not None:
        isian.append(_isian("agenda", "Agenda (satu butir per baris)", "daftar", "\n".join(agenda)))
    return [{"judul": "Narasi", "isian": isian}]


def baca_nilai(teks, jenis):
    """Ubah input formulir menjadi nilai JSON. ValueError bila format salah."""
    teks = (teks or "").replace("\r\n", "\n")
    if jenis in ("panjang",):
        return teks.strip()
    if jenis == "daftar":
        return [baris.strip() for baris in teks.split("\n") if baris.strip()]
    teks = teks.strip()
    if jenis == "teks":
        return teks or None
    if teks == "":
        return None
    if jenis == "bulat":
        bersih = teks.replace(".", "").replace(" ", "")
        if not re.fullmatch(r"-?\d+", bersih):
            raise ValueError(f"'{teks}' bukan bilangan bulat")
        return int(bersih)
    bersih = teks.replace(" ", "").replace(",", ".")
    if not re.fullmatch(r"-?\d+(\.\d+)?", bersih):
        raise ValueError(f"'{teks}' bukan angka desimal")
    return float(bersih)


def tetapkan(d, jalur, nilai):
    bagian = jalur.split(".")
    wadah = d
    for b in bagian[:-1]:
        wadah = wadah[int(b)] if isinstance(wadah, list) else wadah[b]
    akhir = bagian[-1]
    if isinstance(wadah, list):
        wadah[int(akhir)] = nilai
    else:
        wadah[akhir] = nilai


def terapkan(d, grup, form):
    """Salinan dokumen dengan nilai formulir. Kembalikan (dokumen, daftar_galat)."""
    baru = copy.deepcopy(d)
    galat = []
    for g in grup:
        for isian in g["isian"]:
            if isian["jalur"] not in form:
                continue
            try:
                tetapkan(baru, isian["jalur"], baca_nilai(form.get(isian["jalur"]), isian["jenis"]))
            except ValueError as e:
                galat.append(f"{isian['label']}: {e}")
    return baru, galat
