"""Format angka gaya Indonesia: titik pemisah ribuan, koma desimal."""
from datetime import datetime, timedelta, timezone

ROMAWI = {1: "I", 2: "II", 3: "III", 4: "IV"}
WIB = timezone(timedelta(hours=7))


def angka(nilai, desimal=0, buang_nol=False):
    """1234567.891 -> '1.234.567,89' (desimal=2). None -> '-'."""
    if nilai is None:
        return "-"
    teks = f"{nilai:,.{desimal}f}"
    teks = teks.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    if buang_nol and "," in teks:
        teks = teks.rstrip("0").rstrip(",")
    if teks in ("-0", "-0,0", "-0,00"):
        teks = teks[1:]
    return teks


def persen(nilai, desimal=2, buang_nol=True):
    """1.05 -> '1,05%'; -12.7 -> '-12,7%'; 52.0 -> '52%'."""
    if nilai is None:
        return "-"
    return angka(nilai, desimal, buang_nol) + "%"


def rupiah(nilai):
    if nilai is None:
        return "-"
    return "Rp" + angka(nilai)


def rupiah_singkat(nilai):
    """4225947916 -> 'Rp4,23 miliar'."""
    if nilai is None:
        return "-"
    if abs(nilai) >= 1_000_000_000:
        return "Rp" + angka(nilai / 1_000_000_000, 2) + " miliar"
    if abs(nilai) >= 1_000_000:
        return "Rp" + angka(nilai / 1_000_000, 2) + " juta"
    return rupiah(nilai)


def triwulan(nomor):
    return "TW " + ROMAWI.get(nomor, str(nomor))


def waktu_wib(iso):
    """'2026-12-04T01:00:00Z' -> '4 Desember 2026 08.00 WIB'."""
    if not iso:
        return "-"
    bulan = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
             "Agustus", "September", "Oktober", "November", "Desember"]
    t = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(WIB)
    return f"{t.day} {bulan[t.month - 1]} {t.year} {t:%H.%M} WIB"


def tanggal_wib(iso):
    if not iso:
        return "-"
    return waktu_wib(iso).rsplit(" ", 2)[0]


def pasang_filter(app):
    app.jinja_env.filters.update(
        angka=angka, persen=persen, rupiah=rupiah, rupiah_singkat=rupiah_singkat,
        triwulan=triwulan, waktu_wib=waktu_wib, tanggal_wib=tanggal_wib,
    )
