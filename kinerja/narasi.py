"""Render narasi Markdown dengan token angka turunan.

Token ditulis `[[nama_token]]` dan diganti dengan nilai dari `turunan.hitung()`.
Penggantian memakai daftar nilai yang sudah dihitung, bukan evaluasi template,
sehingga teks narasi tidak dapat menjalankan kode. Markdown dirender tanpa HTML
mentah.
"""
import logging
import re

from markupsafe import Markup
from markdown_it import MarkdownIt

log = logging.getLogger(__name__)
POLA_TOKEN = re.compile(r"\[\[([a-z0-9_]+)\]\]")
PENGGANTI_KOSONG = "(belum tersedia)"
_md = MarkdownIt("commonmark", {"html": False, "linkify": False, "typographer": False}).disable("image")


def isi_token(teks, token):
    def ganti(m):
        nilai = token.get(m.group(1))
        if nilai is None:
            log.warning("token narasi tidak tersedia: %s", m.group(1))
            return PENGGANTI_KOSONG
        return str(nilai)
    return POLA_TOKEN.sub(ganti, teks or "")


def token_tak_dikenal(teks, token):
    return sorted({m.group(1) for m in POLA_TOKEN.finditer(teks or "") if m.group(1) not in token})


def blok(teks, token):
    """Paragraf Markdown -> HTML aman."""
    return Markup(_md.render(isi_token(teks, token)))


def sebaris(teks, token):
    """Teks satu baris (tanpa <p>) -> HTML aman."""
    return Markup(_md.renderInline(isi_token(teks, token)))
