"""Alur admin: autentikasi, CSRF, simpan draf, konflik versi, terbit, keamanan narasi."""
import json

from conftest import csrf_dari, versi_dari


def test_admin_wajib_masuk(klien):
    r = klien.get("/admin/2026/triwulan")
    assert r.status_code == 302 and "/admin/masuk" in r.headers["Location"]


def test_masuk_salah_dan_pembatas(klien, masuk):
    for _ in range(5):
        assert masuk(sandi="salah-sandi").status_code == 401
    assert masuk().status_code == 429  # terkunci walau sandi benar


def test_post_tanpa_csrf_ditolak(klien, masuk):
    masuk()
    assert klien.post("/admin/2026/triwulan", data={"versi": "1"}).status_code == 400


def _isi_tw4(klien, versi, kunjungan="70.000"):
    html = klien.get("/admin/2026/triwulan").get_data(as_text=True)
    return klien.post("/admin/2026/triwulan", data={
        "csrf": csrf_dari(html), "versi": versi, "iku.0.triwulan.3.kunjungan": kunjungan,
    })


def test_ubah_triwulan_lalu_terbit(klien, masuk):
    masuk()
    r = _isi_tw4(klien, "1")
    assert r.status_code == 302
    # Halaman publik belum berubah sebelum terbit
    assert "286.301" not in klien.get("/2026/").get_data(as_text=True)
    pratinjau = klien.get("/admin/2026/pratinjau").get_data(as_text=True)
    assert "286.301" in pratinjau and 'id="tabel-kebutuhan-tw4"' not in pratinjau
    dasbor = klien.get("/admin/").get_data(as_text=True)
    r = klien.post("/admin/2026/terbitkan", data={"csrf": csrf_dari(dasbor), "versi": "2"})
    assert r.status_code == 302 and r.headers["Location"] == "/admin/"
    publik = klien.get("/2026/").get_data(as_text=True)
    assert "286.301" in publik and "TW I sampai TW IV" in publik
    assert klien.get("/data/2026.json").get_json()["iku"][0]["triwulan"][3]["kunjungan"] == 70000


def test_konflik_versi(klien, masuk):
    masuk()
    assert _isi_tw4(klien, "1", "70000").status_code == 302
    r = _isi_tw4(klien, "1", "71000")  # formulir lama dengan versi 1
    assert r.status_code == 409


def test_editor_tidak_boleh_terbit(klien, masuk):
    masuk("editor1")
    dasbor = klien.get("/admin/").get_data(as_text=True)
    assert "Terbitkan versi" not in dasbor
    r = klien.post("/admin/2026/terbitkan", data={"csrf": csrf_dari(dasbor), "versi": "1"})
    assert r.status_code == 403


def test_input_angka_salah_ditolak(klien, masuk):
    masuk()
    r = _isi_tw4(klien, "1", "tujuh puluh")
    assert r.status_code == 400 and "bukan bilangan bulat" in r.get_data(as_text=True)


def test_json_tidak_valid(klien, masuk):
    masuk()
    html = klien.get("/admin/2026/json").get_data(as_text=True)
    r = klien.post("/admin/2026/json", data={"csrf": csrf_dari(html), "versi": versi_dari(html), "dokumen": "{"})
    assert r.status_code == 400 and "JSON tidak valid" in r.get_data(as_text=True)


def test_peringatan_menahan_penerbitan(klien, masuk):
    masuk()
    html = klien.get("/admin/2026/json").get_data(as_text=True)
    d = json.loads(klien.get("/admin/2026/draf.json").get_data(as_text=True))
    d["iku"][2]["triwulan"][2]["pct"] = 5.0  # tidak sesuai 8/473
    r = klien.post("/admin/2026/json", data={"csrf": csrf_dari(html), "versi": versi_dari(html),
                                              "dokumen": json.dumps(d)})
    assert r.status_code == 302
    dasbor = klien.get("/admin/").get_data(as_text=True)
    r = klien.post("/admin/2026/terbitkan", data={"csrf": csrf_dari(dasbor), "versi": "2"})
    assert "/admin/2026/validasi" in r.headers["Location"]
    assert klien.get("/data/2026.json").get_json()["iku"][2]["triwulan"][2]["pct"] == 1.68


def test_narasi_tidak_meloloskan_html(klien, masuk, app):
    masuk()
    html = klien.get("/admin/2026/narasi").get_data(as_text=True)
    r = klien.post("/admin/2026/narasi", data={
        "csrf": csrf_dari(html), "versi": versi_dari(html),
        "narasi.pengantar": "<script>alert(1)</script> Kunjungan [[kunjungan_kumulatif]] orang.",
    })
    assert r.status_code == 302
    pratinjau = klien.get("/admin/2026/pratinjau").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in pratinjau
    assert "&lt;script&gt;" in pratinjau and "Kunjungan 216.301 orang." in pratinjau


def test_riwayat_tercatat(klien, masuk):
    masuk()
    _isi_tw4(klien, "1")
    html = klien.get("/admin/2026/riwayat").get_data(as_text=True)
    assert html.count("<tr>") >= 3  # impor, terbit, ubah
