"""Angka turunan dibandingkan dengan perhitungan manual dari angka sumber."""
import math

from conftest import muat

from kinerja import turunan
from kinerja.format import angka, persen, rupiah_singkat


def test_angka_kunjungan():
    t = turunan.hitung(muat(2026))["token"]
    kum = 54010 + 95869 + 66422
    assert kum == 216301
    assert t["kunjungan_kumulatif"] == "216.301"
    assert t["kunjungan_persen_tahun_lalu"] == persen(kum / 274671 * 100)
    assert t["target_renstra_jumlah"] == angka(round(274671 * 1.022)) == "280.714"
    assert t["kebutuhan_tw4_renstra"] == angka(280714 - kum) == "64.413"
    assert t["target_pk_jumlah"] == angka(math.floor(274671 * 1.339)) == "367.784"
    assert t["kebutuhan_tw4_pk"] == "151.483"


def test_angka_anggaran():
    h = turunan.hitung(muat(2026))
    pagu = 838014000 + 84988000 + 133714000 + 0 + 86800000 + 204900000 + 246800000 + 5171854568
    real = 205079000 + 60688000 + 66998664 + 0 + 86400000 + 240713090 + 105465650 + 3460603512
    assert h["anggaran"]["pagu"] == pagu == 6767070568
    assert h["anggaran"]["realisasi"] == real == 4225947916
    assert h["token"]["anggaran_persen"] == "62,45%"
    assert h["token"]["anggaran_realisasi_singkat"] == rupiah_singkat(real) == "Rp4,23 miliar"


def test_tw4_terisi_menghapus_analisis_kebutuhan():
    d = muat(2026)
    d["iku"][0]["triwulan"][3]["kunjungan"] = 70000
    h = turunan.hitung(d)
    assert h["kunjungan"]["kumulatif"] == 286301
    assert h["kunjungan"]["periode"] == "TW I sampai TW IV"
    assert h["kunjungan"]["kebutuhan"] == []
    assert "kebutuhan_tw4_pk" not in h["token"]


def test_format_indonesia():
    assert angka(1234567.891, 2) == "1.234.567,89"
    assert persen(-12.7) == "-12,7%"
    assert persen(52.0, 1) == "52%"
    assert persen(74.0, 1, False) == "74,0%"


def test_tahun_kosong_tanpa_turunan():
    kerangka = {"tahun": 2027, "status": "belum diisi"}
    assert turunan.hitung(kerangka)["token"] == {}
    assert turunan.hitung({**kerangka, "format": "tahunan"})["token"] == {}
