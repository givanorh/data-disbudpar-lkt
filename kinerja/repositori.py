"""Akses data laporan tahunan, riwayat, dan pengguna.

Semua penulisan memakai kunci optimistis: UPDATE ... WHERE versi = ?. Bila
nomor versi berubah sejak formulir dibuka, penyimpanan ditolak (Konflik).
"""
import hashlib
import json
import logging
import threading
from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from .db import sambung

log = logging.getLogger(__name__)
_cache_lock = threading.Lock()
_cache_terbit = {}  # (tahun, versi_terbit) -> dict


class Konflik(Exception):
    """Versi dokumen berubah sejak dibaca."""


class TidakDitemukan(Exception):
    pass


def sekarang():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ke_json(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def hash_data(data):
    kanonik = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(kanonik.encode("utf-8")).hexdigest()


def daftar_tahun():
    rows = sambung().execute(
        "SELECT tahun, versi, versi_terbit, diperbarui_pada, diperbarui_oleh, diterbitkan_pada,"
        " json_extract(data_draf, '$.status') AS status_draf,"
        " json_extract(data_terbit, '$.status') AS status_terbit"
        " FROM laporan_tahun ORDER BY tahun"
    ).fetchall()
    return [dict(r) for r in rows]


def ambil(tahun):
    r = sambung().execute("SELECT * FROM laporan_tahun WHERE tahun = ?", (tahun,)).fetchone()
    if r is None:
        raise TidakDitemukan(tahun)
    hasil = dict(r)
    hasil["draf"] = json.loads(r["data_draf"])
    hasil["terbit"] = json.loads(r["data_terbit"]) if r["data_terbit"] else None
    return hasil


def ambil_terbit(tahun):
    """(baris_meta, data_terbit | None). Data terbit di-cache per nomor versi."""
    r = sambung().execute(
        "SELECT tahun, versi_terbit, diterbitkan_pada FROM laporan_tahun WHERE tahun = ?", (tahun,)
    ).fetchone()
    if r is None:
        raise TidakDitemukan(tahun)
    meta = dict(r)
    if r["versi_terbit"] is None:
        return meta, None
    kunci = (tahun, r["versi_terbit"])
    with _cache_lock:
        if kunci in _cache_terbit:
            return meta, _cache_terbit[kunci]
    teks = sambung().execute("SELECT data_terbit FROM laporan_tahun WHERE tahun = ?", (tahun,)).fetchone()[0]
    data = json.loads(teks)
    with _cache_lock:
        if len(_cache_terbit) > 32:
            _cache_terbit.clear()
        _cache_terbit[kunci] = data
    return meta, data


def _catat_riwayat(db, tahun, versi, aksi, pengguna, data, waktu):
    db.execute(
        "INSERT INTO riwayat (tahun, versi, aksi, pengguna, waktu, sha256, data) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tahun, versi, aksi, pengguna, waktu, hash_data(data), ke_json(data)),
    )


def simpan_draf(tahun, data, versi_diharapkan, pengguna, aksi="ubah"):
    """Simpan draf. Kembalikan (versi_baru, berubah). Konflik bila versi berbeda."""
    db = sambung()
    h = hash_data(data)
    waktu = sekarang()
    db.execute("BEGIN IMMEDIATE")
    try:
        r = db.execute("SELECT versi, hash_draf FROM laporan_tahun WHERE tahun = ?", (tahun,)).fetchone()
        if r is None:
            db.execute(
                "INSERT INTO laporan_tahun (tahun, data_draf, versi, hash_draf, diperbarui_pada, diperbarui_oleh)"
                " VALUES (?, ?, 1, ?, ?, ?)",
                (tahun, ke_json(data), h, waktu, pengguna),
            )
            _catat_riwayat(db, tahun, 1, aksi, pengguna, data, waktu)
            db.execute("COMMIT")
            log.info("draf dibuat", extra={"tahun": tahun, "versi": 1, "pengguna": pengguna, "aksi": aksi})
            return 1, True
        if versi_diharapkan is not None and r["versi"] != versi_diharapkan:
            raise Konflik(f"versi {tahun} sekarang {r['versi']}, bukan {versi_diharapkan}")
        if r["hash_draf"] == h:
            db.execute("ROLLBACK")
            return r["versi"], False
        baru = r["versi"] + 1
        cur = db.execute(
            "UPDATE laporan_tahun SET data_draf = ?, hash_draf = ?, versi = ?, diperbarui_pada = ?,"
            " diperbarui_oleh = ? WHERE tahun = ? AND versi = ?",
            (ke_json(data), h, baru, waktu, pengguna, tahun, r["versi"]),
        )
        if cur.rowcount != 1:
            raise Konflik(f"versi {tahun} berubah saat disimpan")
        _catat_riwayat(db, tahun, baru, aksi, pengguna, data, waktu)
        db.execute("COMMIT")
        log.info("draf disimpan", extra={"tahun": tahun, "versi": baru, "pengguna": pengguna, "aksi": aksi})
        return baru, True
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def terbitkan(tahun, versi_diharapkan, pengguna):
    """Salin draf menjadi dokumen terbit. Kembalikan True bila ada perubahan."""
    db = sambung()
    waktu = sekarang()
    db.execute("BEGIN IMMEDIATE")
    try:
        r = db.execute("SELECT versi, versi_terbit, data_draf FROM laporan_tahun WHERE tahun = ?",
                       (tahun,)).fetchone()
        if r is None:
            raise TidakDitemukan(tahun)
        if versi_diharapkan is not None and r["versi"] != versi_diharapkan:
            raise Konflik(f"versi {tahun} sekarang {r['versi']}, bukan {versi_diharapkan}")
        if r["versi_terbit"] == r["versi"]:
            db.execute("ROLLBACK")
            return False
        db.execute(
            "UPDATE laporan_tahun SET data_terbit = data_draf, versi_terbit = versi, diterbitkan_pada = ?,"
            " diterbitkan_oleh = ? WHERE tahun = ? AND versi = ?",
            (waktu, pengguna, tahun, r["versi"]),
        )
        _catat_riwayat(db, tahun, r["versi"], "terbit", pengguna, json.loads(r["data_draf"]), waktu)
        db.execute("COMMIT")
        log.info("draf diterbitkan", extra={"tahun": tahun, "versi": r["versi"], "pengguna": pengguna})
        return True
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def riwayat(tahun, batas=50):
    rows = sambung().execute(
        "SELECT id, versi, aksi, pengguna, waktu, sha256 FROM riwayat WHERE tahun = ? ORDER BY id DESC LIMIT ?",
        (tahun, batas),
    ).fetchall()
    return [dict(r) for r in rows]


def ambil_riwayat(ident):
    r = sambung().execute("SELECT tahun, versi, aksi, waktu, data FROM riwayat WHERE id = ?", (ident,)).fetchone()
    if r is None:
        raise TidakDitemukan(ident)
    return dict(r)


# Pengguna -------------------------------------------------------------------

_HASH_PALSU = generate_password_hash("sandi-palsu-untuk-waktu-konstan")


def buat_pengguna(nama, sandi, peran):
    sambung().execute(
        "INSERT INTO pengguna (nama_pengguna, hash_sandi, peran, dibuat_pada) VALUES (?, ?, ?, ?)",
        (nama, generate_password_hash(sandi), peran, sekarang()),
    )


def ganti_sandi(nama, sandi):
    cur = sambung().execute("UPDATE pengguna SET hash_sandi = ? WHERE nama_pengguna = ?",
                            (generate_password_hash(sandi), nama))
    return cur.rowcount == 1


def periksa_masuk(nama, sandi):
    """Kembalikan dict pengguna bila nama dan sandi cocok, selain itu None."""
    r = sambung().execute(
        "SELECT id, nama_pengguna, hash_sandi, peran FROM pengguna WHERE nama_pengguna = ? AND aktif = 1",
        (nama,),
    ).fetchone()
    if r is None:
        check_password_hash(_HASH_PALSU, sandi)  # samakan waktu respons
        return None
    if not check_password_hash(r["hash_sandi"], sandi):
        return None
    return {"id": r["id"], "nama": r["nama_pengguna"], "peran": r["peran"]}
