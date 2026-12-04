"""Halaman publik dan kontrak data untuk desain (AGENTS.md bagian 3)."""
from conftest import muat

from kinerja import repositori


def test_laporan_2026_memuat_angka_utama(klien):
    html = klien.get("/2026/").get_data(as_text=True)
    for teks in ["216.301", "78,75%", "BB (70,30)", "Rp4,23 miliar", "62,45%", "280.714", "64.413",
                 "367.784", "151.483", "7,08%", "19,9%", "Rp6.767.070.568", "Rp4.225.947.916", "117,48%"]:
        assert teks in html, teks


def test_laporan_menjaga_kontrak_desain(klien):
    html = klien.get("/2026/").get_data(as_text=True)
    assert 'data-sumber-data="/data/2026.json"' in html
    for ident in ["grafik-kunjungan", "grafik-cagar-budaya", "grafik-opk", "grafik-akip", "grafik-informasi",
                  "grafik-sanggar", "grafik-anggaran", "tabel-ekraf-subsektor", "istilah", "iku-kunjungan",
                  "iku-cagar-budaya", "M1", "M9"]:
        assert f'id="{ident}"' in html, ident
    assert 'data-sumbu-y="nilai_2026"' in html
    assert html.count('data-komponen="kartu-angka"') == 1
    assert html.count("<figure") == 7


def test_narasi_tanpa_token_mentah(klien):
    html = klien.get("/2026/").get_data(as_text=True)
    assert "[[" not in html
    assert "(belum tersedia)" not in html


def test_tahun_belum_diisi_dan_tidak_terdaftar(app, klien):
    with app.app_context():
        kerangka = {"tahun": 2027, "status": "belum diisi", "posisi_data": None,
                    "instansi": "Dinas Kebudayaan dan Pariwisata Kabupaten Langkat"}
        versi, _ = repositori.simpan_draf(2027, kerangka, None, "uji", "impor")
        repositori.terbitkan(2027, versi, "uji")
    r = klien.get("/2027/")
    assert r.status_code == 200 and "halaman disiapkan" in r.get_data(as_text=True)
    assert 'data-tahun="2027" data-status="belum-diisi"' in klien.get("/").get_data(as_text=True)
    assert klien.get("/2030/").status_code == 404
    assert klien.get("/data/2030.json").status_code == 404


def test_beranda_menampilkan_kartu_tahun(klien):
    html = klien.get("/").get_data(as_text=True)
    for tahun in (2023, 2024, 2025, 2026):
        assert f'data-tahun="{tahun}" data-status="terisi"' in html
    assert "216.301" in html
    assert "Akhir tahun anggaran 2023. Kunjungan wisatawan 130.000 orang" in html


def test_data_json_sama_dengan_dokumen_terbit_dan_ber_etag(klien):
    r = klien.get("/data/2026.json")
    assert r.status_code == 200
    assert r.get_json() == muat(2026)
    etag = r.headers["ETag"]
    assert klien.get("/data/2026.json", headers={"If-None-Match": etag}).status_code == 304


def test_api(klien):
    daftar = klien.get("/api/v1/tahun").get_json()["tahun"]
    assert [x["tahun"] for x in daftar] == [2023, 2024, 2025, 2026]
    isi = klien.get("/api/v1/tahun/2026").get_json()
    assert isi["turunan"]["token"]["kunjungan_kumulatif"] == "216.301"
    assert klien.get("/api/v1/tahun/2031").get_json()["kode"] == 404


def test_healthz_dan_header_keamanan(klien):
    r = klien.get("/healthz")
    assert r.status_code == 200 and r.get_json()["status"] == "ok"
    r = klien.get("/2026/")
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Request-ID"]
