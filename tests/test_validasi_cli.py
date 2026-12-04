"""Aturan validasi dan perintah CLI impor."""
from conftest import muat

from kinerja.validasi import periksa


def test_data_repositori_lulus():
    for tahun in (2023, 2024, 2025, 2026):
        hasil = periksa(muat(tahun), tahun)
        assert hasil.boleh_terbit, (tahun, hasil.galat_list, hasil.peringatan_list)


def test_galat_struktur():
    d = muat(2026)
    d["iku"][0]["triwulan"][0]["kunjungan"] = "banyak"
    assert not periksa(d, 2026).boleh_simpan
    assert not periksa(muat(2026), 2025).boleh_simpan  # tahun tidak cocok


def test_peringatan_aritmetika():
    d = muat(2026)
    d["iku"][3]["komponen"][0]["nilai_2026"] = 25
    hasil = periksa(d, 2026)
    assert hasil.boleh_simpan and not hasil.boleh_terbit


def test_realisasi_di_atas_pagu_wajib_catatan():
    d = muat(2026)
    d["anggaran"]["program"][4]["catatan"] = []
    d["catatan_metodologi"].pop("M8")
    for p in d["anggaran"]["program"]:
        p["catatan"] = []
    d["anggaran"]["catatan"] = ["M7"]
    assert any("melebihi pagu" in p for p in periksa(d, 2026).peringatan_list)


def test_cli_impor_idempoten(app):
    jalankan = app.test_cli_runner()
    r1 = jalankan.invoke(args=["impor", "data/2026.json"])
    assert "tidak berubah" in r1.output and r1.exit_code == 0
