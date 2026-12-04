"""Halaman publik, berkas data JSON, API baca, dan healthcheck."""
from flask import Blueprint, abort, current_app, jsonify, make_response, render_template, request, url_for

from . import narasi, repositori, turunan
from .db import sambung

bp = Blueprint("publik", __name__)


def konteks_laporan(d, sumber_data, **lain):
    h = turunan.hitung(d)
    token = h["token"]
    return dict(
        d=d, h=h, sumber_data=sumber_data, tahun_aktif=d.get("tahun"),
        ik={x.get("id"): x for x in d.get("iku", [])},
        n=lambda kunci: narasi.blok((d.get("narasi") or {}).get(kunci, ""), token),
        teks=lambda s: narasi.sebaris(s or "", token),
        blok=lambda s: narasi.blok(s or "", token),
        **lain,
    )


def templat_laporan(d):
    """Dokumen format tahunan memakai templat laporan_tahunan.html; format triwulan memakai laporan.html."""
    return "laporan_tahunan.html" if d.get("format") == turunan.FORMAT_TAHUNAN else "laporan.html"


def _data_terbit(tahun):
    try:
        return repositori.ambil_terbit(tahun)
    except repositori.TidakDitemukan:
        abort(404)


@bp.get("/")
def beranda():
    kartu_tahun, sorotan = [], None
    for baris in reversed(repositori.daftar_tahun()):
        meta, d = repositori.ambil_terbit(baris["tahun"])
        terisi = bool(d and d.get("status") == "terisi")
        h = turunan.hitung(d) if terisi else None
        kartu_tahun.append({"tahun": baris["tahun"], "terisi": terisi,
                            "ringkasan": h["ringkasan_singkat"] if h else None})
        if terisi and sorotan is None:
            sorotan = {"tahun": baris["tahun"], "kartu": h["sorotan"]}
    terakhir = max((b["diterbitkan_pada"] for b in repositori.daftar_tahun() if b["diterbitkan_pada"]), default=None)
    return render_template("beranda.html", kartu_tahun=kartu_tahun, sorotan=sorotan, diperbarui=terakhir,
                           beranda_aktif=True)


@bp.get("/<int:tahun>/")
def laporan(tahun):
    meta, d = _data_terbit(tahun)
    if not d or d.get("status") != "terisi":
        return render_template("tahun_disiapkan.html", tahun=tahun, tahun_aktif=tahun)
    ctx = konteks_laporan(d, url_for("publik.data_json", tahun=tahun), meta=meta, pratinjau=False)
    return render_template(templat_laporan(d), **ctx)


def _json_cache(isi, etag):
    if request.if_none_match.contains(etag):
        resp = make_response("", 304)
    else:
        resp = jsonify(isi)
    resp.set_etag(etag)
    resp.headers["Cache-Control"] = "public, max-age=300"
    return resp


@bp.get("/data/<int:tahun>.json")
def data_json(tahun):
    meta, d = _data_terbit(tahun)
    if d is None:
        abort(404)
    return _json_cache(d, f"{tahun}-{meta['versi_terbit']}")


@bp.get("/api/v1/tahun")
def api_daftar():
    isi = []
    for b in repositori.daftar_tahun():
        if b["versi_terbit"] is None:
            continue
        isi.append({
            "tahun": b["tahun"], "status": b["status_terbit"], "versi": b["versi_terbit"],
            "diterbitkan_pada": b["diterbitkan_pada"],
            "halaman": url_for("publik.laporan", tahun=b["tahun"]),
            "data": url_for("publik.data_json", tahun=b["tahun"]),
        })
    return jsonify({"tahun": isi})


@bp.get("/api/v1/tahun/<int:tahun>")
def api_tahun(tahun):
    meta, d = _data_terbit(tahun)
    if d is None:
        abort(404)
    h = turunan.hitung(d)
    isi = {"meta": meta, "data": d, "turunan": {k: v for k, v in h.items()}}
    return _json_cache(isi, f"api-{tahun}-{meta['versi_terbit']}")


@bp.get("/favicon.ico")
def favicon():
    return "", 204


@bp.get("/healthz")
def healthz():
    try:
        jumlah = sambung().execute("SELECT count(*) FROM laporan_tahun").fetchone()[0]
    except Exception:  # noqa: BLE001 - healthcheck melaporkan semua kegagalan DB
        current_app.logger.exception("healthcheck gagal")
        return jsonify({"status": "gagal", "basis_data": "tidak dapat diakses"}), 503
    return jsonify({"status": "ok", "jumlah_tahun": jumlah})
