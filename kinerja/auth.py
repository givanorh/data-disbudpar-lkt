"""Autentikasi sesi, peran, CSRF, dan pembatas percobaan masuk."""
import functools
import hmac
import secrets
import threading
import time

from flask import abort, current_app, g, redirect, request, session, url_for

PERAN_URUT = {"editor": 1, "admin": 2}


def pengguna_aktif():
    return session.get("pengguna")


def perlu_masuk(peran="editor"):
    def dekor(fungsi):
        @functools.wraps(fungsi)
        def bungkus(*args, **kwargs):
            p = pengguna_aktif()
            if not p:
                return redirect(url_for("admin.masuk", lanjut=request.path))
            if PERAN_URUT.get(p["peran"], 0) < PERAN_URUT[peran]:
                abort(403)
            g.pengguna = p
            return fungsi(*args, **kwargs)
        return bungkus
    return dekor


def token_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def periksa_csrf():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        kiriman = request.form.get("csrf", "")
        if not kiriman or not hmac.compare_digest(kiriman, session.get("csrf", "")):
            current_app.logger.warning("csrf ditolak", extra={"path": request.path})
            abort(400, description="Token formulir tidak valid. Muat ulang halaman lalu coba lagi.")


def mulai_sesi(pengguna):
    session.clear()
    session.permanent = True
    session["pengguna"] = pengguna
    token_csrf()


class PembatasMasuk:
    """Kunci 15 menit setelah 5 kali gagal per (IP, nama) atau 20 kali per IP."""

    def __init__(self, batas_nama=5, batas_ip=20, jendela=900):
        self.batas_nama, self.batas_ip, self.jendela = batas_nama, batas_ip, jendela
        self._gagal = {}
        self._kunci = threading.Lock()

    def _bersihkan(self, kunci, kini):
        daftar = [t for t in self._gagal.get(kunci, []) if kini - t < self.jendela]
        self._gagal[kunci] = daftar
        return daftar

    def terkunci(self, ip, nama):
        kini = time.monotonic()
        with self._kunci:
            return (len(self._bersihkan((ip, nama), kini)) >= self.batas_nama
                    or len(self._bersihkan((ip, None), kini)) >= self.batas_ip)

    def gagal(self, ip, nama):
        kini = time.monotonic()
        with self._kunci:
            for k in ((ip, nama), (ip, None)):
                self._bersihkan(k, kini).append(kini)

    def berhasil(self, ip, nama):
        with self._kunci:
            self._gagal.pop((ip, nama), None)
