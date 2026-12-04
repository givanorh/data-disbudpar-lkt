"""Format tahunan (2023-2025): angka turunan, validasi, halaman, dan formulir admin."""
import copy
import re

import pytest
from conftest import csrf_dari, muat, versi_dari

from kinerja import turunan
from kinerja.validasi import periksa


def test_turunan_2025_menghitung_ulang_capaian():
    h = turunan.hitung(muat(2025))
    t = h["token"]
    assert t["kunjungan_jumlah"] == "274.671"
    assert t["pertumbuhan_hitung"] == "31,80%"          # (274.671 - 208.400) / 208.400
    assert t["target_kunjungan_jumlah"] == "212.568"    # 208.400 x 1,02
    assert t["capaian_kunjungan_hitung"] == "129,22%"   # 274.671 / 212.568
    assert t["budaya_capaian_hitung"] == "144,00%"      # 72 / 50
    assert t["akip_kenaikan"] == "0,24"                 # 70,30 - 70,06
    assert t["anggaran_pagu"] == "Rp9.127.281.406"
    assert t["anggaran_persen"] == "93,99%"
    assert t["tw_melampaui"] == "tiga" and t["tw_terendah_label"] == "TW IV"
    assert t["destinasi_porsi_dua"] == "61,89%"         # (124.200 + 45.800) / 274.671
    assert [x["capaian_hitung"] for x in h["iku_tabel"]] == ["129,22%", "144,00%", "Target predikat tercapai"]


def test_turunan_2024_dan_2023():
    t24 = turunan.hitung(muat(2024))["token"]
    assert t24["anggaran_realisasi"] == "Rp7.768.249.767"   # jumlah program; LAKIP menulis ...267 (M4)
    assert t24["anggaran_tambahan"] == "Rp716.353.355"
    assert t24["pad_persen"] == "138,93%"
    assert t24["capaian_kunjungan_hitung"] == "157,16%"
    h23 = turunan.hitung(muat(2023))
    assert h23["token"]["capaian_kunjungan_hitung"] == "166,57%"
    assert h23["iku_tabel"][2]["capaian_hitung"] == "Target predikat belum tercapai"
    assert h23["ringkasan_singkat"].startswith("Akhir tahun anggaran 2023.")


def test_validasi_menangkap_selisih_tanpa_catatan():
    d = copy.deepcopy(muat(2025))
    d["iku"][0]["catatan"] = []
    d["catatan_metodologi"].pop("M1")
    d["catatan_metodologi"].pop("M2")
    hasil = periksa(d, 2025)
    assert hasil.boleh_simpan and not hasil.boleh_terbit
    assert any("hitung ulang" in p for p in hasil.peringatan_list)

    d = copy.deepcopy(muat(2025))
    d["kunjungan_destinasi"][0]["jumlah"] += 1
    d["kunjungan_destinasi"][0]["wisnus"] += 1
    assert any("per destinasi" in p for p in periksa(d, 2025).peringatan_list)

    d = copy.deepcopy(muat(2025))
    d["iku"][2]["komponen"][0]["nilai"] = 20.0
    assert any("jumlah komponen" in p for p in periksa(d, 2025).peringatan_list)


def test_validasi_struktur_tahunan():
    d = copy.deepcopy(muat(2024))
    d["anggaran"]["program"][0]["kelompok"] = "lainnya"
    assert any("kelompok" in g for g in periksa(d, 2024).galat_list)
    d = copy.deepcopy(muat(2024))
    d["format"] = "bulanan"
    assert periksa(d, 2024).galat_list


@pytest.mark.parametrize("tahun", [2023, 2024, 2025])
def test_halaman_tahunan_menjaga_kontrak(klien, tahun):
    html = klien.get(f"/{tahun}/").get_data(as_text=True)
    assert f'data-sumber-data="/data/{tahun}.json"' in html and 'data-format="tahunan"' in html
    for ident in ["ringkasan", "tabel-iku", "iku-kunjungan", "grafik-kunjungan-tahunan", "iku-budaya", "iku-akip",
                  "kinerja-bidang", "grafik-anggaran", "metodologi", "istilah", "M1"]:
        assert f'id="{ident}"' in html, ident
    assert html.count('data-komponen="kartu-angka"') == 1
    figur = re.findall(r"<figure[^>]*data-grafik[^>]*>(.*?)</figure>", html, flags=re.S)
    assert figur and all("<table" in f for f in figur)
    assert "[[" not in html and "(belum tersedia)" not in html
    assert "laporan_tahunan" not in html


def test_halaman_2025_memuat_angka_utama(klien):
    html = klien.get("/2025/").get_data(as_text=True)
    for teks in ["274.671", "31,80%", "129,22%", "212.568", "BB (70,30)", "Rp9.127.281.406", "93,99%",
                 'id="grafik-kunjungan"', 'data-sumbu-y="nilai"', "Halua"]:
        assert teks in html, teks


def test_formulir_tahunan_mengubah_realisasi(klien, masuk):
    masuk()
    html = klien.get("/admin/2024/triwulan").get_data(as_text=True)
    assert 'name="iku.0.realisasi_nilai"' in html and 'name="kinerja_bidang.0.indikator.0.realisasi"' in html
    r = klien.post("/admin/2024/triwulan", data={
        "csrf": csrf_dari(html), "versi": versi_dari(html),
        "kinerja_bidang.0.indikator.0.realisasi": "162 orang"})
    assert r.status_code == 302
    draf = klien.get("/admin/2024/draf.json").get_json()
    assert draf["kinerja_bidang"][0]["indikator"][0]["realisasi"] == "162 orang"
    pratinjau = klien.get("/admin/2024/pratinjau").get_data(as_text=True)
    assert 'data-pratinjau="ya"' in pratinjau and "162 orang" in pratinjau
