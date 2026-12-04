"""Titik masuk produksi: gunicorn kinerja.wsgi:app"""
import os

from . import create_app

if not os.environ.get("SECRET_KEY"):
    raise RuntimeError("SECRET_KEY wajib diisi pada lingkungan produksi")

app = create_app()
with app.app_context():
    from . import db
    db.inisialisasi()
