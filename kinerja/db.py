"""Koneksi SQLite per permintaan."""
import sqlite3
from importlib import resources

from flask import current_app, g


def sambung():
    if "db" not in g:
        db = sqlite3.connect(current_app.config["DATABASE"], timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 5000")
        g.db = db
    return g.db


def tutup(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def inisialisasi():
    db = sambung()
    db.execute("PRAGMA journal_mode = WAL")
    db.executescript(resources.files("kinerja").joinpath("skema.sql").read_text(encoding="utf-8"))


def pasang(app):
    app.teardown_appcontext(tutup)
