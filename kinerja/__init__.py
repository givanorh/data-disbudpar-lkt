"""Aplikasi web data kinerja Disbudpar Kabupaten Langkat (data.zivdec.io)."""
import json
import logging
import os
import re
import secrets
import sqlite3
import sys
import time
import uuid
from datetime import timedelta
from pathlib import Path

from flask import Flask, g, jsonify, render_template, request
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from . import db, format as fmt
from .auth import pengguna_aktif, token_csrf

AKAR = Path(__file__).resolve().parent.parent
CSP_BAWAAN = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
              "script-src 'self' https://cdn.jsdelivr.net; font-src 'self' data:; "
              "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
_ATRIBUT_STANDAR = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime"}


class FormatJSON(logging.Formatter):
    def format(self, record):
        isi = {"waktu": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"), "tingkat": record.levelname,
               "logger": record.name, "pesan": record.getMessage()}
        isi.update({k: v for k, v in record.__dict__.items() if k not in _ATRIBUT_STANDAR})
        if record.exc_info:
            isi["galat"] = self.formatException(record.exc_info)
        return json.dumps(isi, ensure_ascii=False, default=str)


def _atur_log():
    akar = logging.getLogger()
    if any(getattr(h, "_kinerja", False) for h in akar.handlers):
        return
    h = logging.StreamHandler(sys.stdout)
    h.setFormatter(FormatJSON())
    h._kinerja = True
    akar.addHandler(h)
    akar.setLevel(os.environ.get("KINERJA_LOG_LEVEL", "INFO"))


def create_app(uji=None):
    _atur_log()
    app = Flask(__name__, instance_relative_config=True, static_folder=str(AKAR / "assets"),
                static_url_path="/assets", template_folder=str(AKAR / "templates"))
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        DATABASE=os.environ.get("KINERJA_DB", os.path.join(app.instance_path, "kinerja.db")),
        MAX_CONTENT_LENGTH=1024 * 1024,
        SESSION_COOKIE_NAME="kinerja_sesi",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("KINERJA_COOKIE_AMAN", "1") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        SEND_FILE_MAX_AGE_DEFAULT=3600,
        CSP=os.environ.get("KINERJA_CSP", CSP_BAWAAN),
        JSON_SORT_KEYS=False,
    )
    if uji:
        app.config.update(uji)
    if not app.config["SECRET_KEY"]:
        app.logger.warning("SECRET_KEY tidak diatur; memakai kunci acak sementara (sesi hilang saat restart)")
        app.config["SECRET_KEY"] = secrets.token_hex(32)
    app.json.sort_keys = False
    app.json.ensure_ascii = False
    if os.environ.get("KINERJA_DI_BALIK_PROXY") == "1":
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    db.pasang(app)
    fmt.pasang_filter(app)

    from . import admin, cli, publik
    app.register_blueprint(publik.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(cli.bp)

    @app.context_processor
    def _global():
        from . import repositori

        def daftar_tahun_nav():
            try:
                return [b["tahun"] for b in repositori.daftar_tahun()]
            except sqlite3.Error:
                return []
        return {"csrf_token": token_csrf, "pengguna_aktif": pengguna_aktif, "daftar_tahun_nav": daftar_tahun_nav}

    akses = logging.getLogger("kinerja.akses")

    @app.before_request
    def _mulai():
        g.mulai = time.perf_counter()
        rid = request.headers.get("X-Request-ID", "")
        g.rid = rid if re.fullmatch(r"[A-Za-z0-9._-]{1,64}", rid) else uuid.uuid4().hex

    @app.after_request
    def _selesai(resp):
        resp.headers["X-Request-ID"] = g.get("rid", "-")
        resp.headers.setdefault("Content-Security-Policy", app.config["CSP"])
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        if request.path != "/healthz":
            p = pengguna_aktif()
            akses.info("permintaan", extra={
                "metode": request.method, "path": request.path, "status": resp.status_code,
                "durasi_ms": round((time.perf_counter() - g.get("mulai", time.perf_counter())) * 1000, 1),
                "id_permintaan": g.get("rid"), "pengguna": p["nama"] if p else None,
            })
        return resp

    def _galat(kode, pesan):
        if request.path.startswith(("/api/", "/data/")):
            return jsonify({"galat": pesan, "kode": kode}), kode
        return render_template("galat.html", kode=kode, pesan=pesan), kode

    @app.errorhandler(HTTPException)
    def _http(e):
        pesan = {404: "Halaman tidak ditemukan.", 403: "Akses tidak diizinkan untuk akun ini.",
                 413: "Berkas terlalu besar (maksimal 1 MB)."}.get(e.code, e.description)
        if e.code == 400 and e.description:
            pesan = e.description
        return _galat(e.code, pesan)

    @app.errorhandler(sqlite3.OperationalError)
    def _db_sibuk(e):
        app.logger.exception("basis data sibuk atau tidak tersedia")
        return _galat(503, "Layanan sedang sibuk. Coba lagi beberapa saat lagi.")

    @app.errorhandler(Exception)
    def _tak_terduga(e):
        app.logger.exception("galat tak terduga", extra={"id_permintaan": g.get("rid")})
        return _galat(500, "Terjadi galat pada server. Kode penelusuran: " + str(g.get("rid", "-")))

    return app
