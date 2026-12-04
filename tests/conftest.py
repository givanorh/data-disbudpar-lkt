import json
import re
from pathlib import Path

import pytest

from kinerja import create_app, db, repositori

AKAR = Path(__file__).resolve().parent.parent
SANDI = "sandi-uji-yang-panjang-1"


def muat(tahun):
    return json.loads((AKAR / "data" / f"{tahun}.json").read_text(encoding="utf-8"))


@pytest.fixture()
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "uji.db"), "SECRET_KEY": "uji",
                      "SESSION_COOKIE_SECURE": False})
    with app.app_context():
        db.inisialisasi()
        for tahun in (2023, 2024, 2025, 2026):
            versi, _ = repositori.simpan_draf(tahun, muat(tahun), None, "uji", "impor")
            repositori.terbitkan(tahun, versi, "uji")
        repositori.buat_pengguna("admin1", SANDI, "admin")
        repositori.buat_pengguna("editor1", SANDI, "editor")
    yield app


@pytest.fixture()
def klien(app):
    return app.test_client()


def csrf_dari(html):
    m = re.search(r'name="csrf" value="([^"]+)"', html)
    assert m, "token csrf tidak ditemukan"
    return m.group(1)


def versi_dari(html):
    m = re.search(r'name="versi" value="(\d+)"', html)
    assert m
    return m.group(1)


@pytest.fixture()
def masuk(klien):
    def _masuk(nama="admin1", sandi=SANDI):
        html = klien.get("/admin/masuk").get_data(as_text=True)
        return klien.post("/admin/masuk", data={"nama": nama, "sandi": sandi, "csrf": csrf_dari(html)})
    return _masuk
