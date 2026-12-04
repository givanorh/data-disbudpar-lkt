"""Panel admin: masuk, dasbor, formulir triwulan, narasi, JSON, pratinjau, terbit, riwayat."""
import json
import logging

from flask import (Blueprint, Response, abort, current_app, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)

from . import formulir, repositori, turunan, validasi
from .auth import PembatasMasuk, mulai_sesi, pengguna_aktif, periksa_csrf, perlu_masuk
from .publik import konteks_laporan, templat_laporan

bp = Blueprint("admin", __name__, url_prefix="/admin")
log = logging.getLogger(__name__)


def _pembatas():
    return current_app.extensions.setdefault("pembatas_masuk", PembatasMasuk())


@bp.before_request
def _csrf():
    periksa_csrf()


@bp.after_request
def _tanpa_cache(resp):
    resp.headers["Cache-Control"] = "no-store"
    return resp


def _ambil(tahun):
    try:
        return repositori.ambil(tahun)
    except repositori.TidakDitemukan:
        abort(404)


def _versi_form():
    try:
        return int(request.form.get("versi", ""))
    except ValueError:
        abort(400, description="Nomor versi formulir tidak valid.")


def _simpan(tahun, data, versi, aksi="ubah"):
    """Validasi lalu simpan draf. Kembalikan (respons_redirect | None, hasil_validasi, status_http)."""
    hasil = validasi.periksa(data, tahun)
    if not hasil.boleh_simpan:
        return None, hasil, 400
    try:
        versi_baru, berubah = repositori.simpan_draf(tahun, data, versi, g.pengguna["nama"], aksi)
    except repositori.Konflik:
        return None, hasil, 409
    if berubah:
        flash(f"Draf {tahun} tersimpan sebagai versi {versi_baru}.", "info")
    else:
        flash("Tidak ada perubahan; draf tetap pada versi yang sama.", "info")
    for p in hasil.peringatan_list:
        flash("Peringatan: " + p, "peringatan")
    return redirect(url_for("admin.dasbor")), hasil, 302


# Sesi ----------------------------------------------------------------------

@bp.route("/masuk", methods=["GET", "POST"])
def masuk():
    pesan = None
    status = 200
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        sandi = request.form.get("sandi", "")
        ip = request.remote_addr or "-"
        pembatas = _pembatas()
        if pembatas.terkunci(ip, nama):
            log.warning("masuk dikunci sementara", extra={"pengguna": nama, "ip": ip})
            pesan, status = "Terlalu banyak percobaan. Coba lagi dalam 15 menit.", 429
        else:
            p = repositori.periksa_masuk(nama, sandi)
            if p:
                pembatas.berhasil(ip, nama)
                mulai_sesi(p)
                log.info("masuk berhasil", extra={"pengguna": nama, "ip": ip})
                lanjut = request.args.get("lanjut", "")
                if not lanjut.startswith("/admin") or lanjut.startswith("//"):
                    lanjut = url_for("admin.dasbor")
                return redirect(lanjut)
            pembatas.gagal(ip, nama)
            log.warning("masuk gagal", extra={"pengguna": nama, "ip": ip})
            pesan, status = "Nama pengguna atau sandi tidak sesuai.", 401
    return render_template("admin/masuk.html", pesan=pesan), status


@bp.post("/keluar")
def keluar():
    p = pengguna_aktif()
    session.clear()
    if p:
        log.info("keluar", extra={"pengguna": p["nama"]})
    return redirect(url_for("publik.beranda"))


# Dasbor --------------------------------------------------------------------

@bp.get("/")
@perlu_masuk()
def dasbor():
    baris = []
    for b in repositori.daftar_tahun():
        r = repositori.ambil(b["tahun"])
        hasil = validasi.periksa(r["draf"], b["tahun"])
        baris.append({**b, "boleh_terbit": hasil.boleh_terbit, "jumlah_peringatan": len(hasil.peringatan_list),
                      "sudah_terbit": b["versi_terbit"] == b["versi"]})
    return render_template("admin/dasbor.html", baris=baris)


@bp.post("/tahun-baru")
@perlu_masuk("admin")
def tahun_baru():
    try:
        tahun = int(request.form.get("tahun", ""))
    except ValueError:
        abort(400, description="Tahun tidak valid.")
    if not 2000 <= tahun <= 2100:
        abort(400, description="Tahun harus antara 2000 dan 2100.")
    try:
        repositori.ambil(tahun)
        flash(f"Tahun {tahun} sudah terdaftar.", "peringatan")
    except repositori.TidakDitemukan:
        kerangka = {"tahun": tahun, "status": "belum diisi", "posisi_data": None,
                    "instansi": "Dinas Kebudayaan dan Pariwisata Kabupaten Langkat"}
        repositori.simpan_draf(tahun, kerangka, None, g.pengguna["nama"], "impor")
        flash(f"Tahun {tahun} ditambahkan sebagai draf kosong.", "info")
    return redirect(url_for("admin.dasbor"))


# Formulir ------------------------------------------------------------------

def _formulir(tahun, jenis):
    r = _ambil(tahun)
    d = r["draf"]
    if d.get("status") != "terisi":
        flash("Draf tahun ini belum diisi. Gunakan menu JSON untuk mengimpor dokumen lengkap.", "peringatan")
        return redirect(url_for("admin.json_editor", tahun=tahun))
    grup = formulir.grup_triwulan(d) if jenis == "triwulan" else formulir.grup_narasi(d)
    galat, status = [], 200
    if request.method == "POST":
        versi = _versi_form()
        baru, galat = formulir.terapkan(d, grup, request.form)
        if not galat:
            resp, hasil, status = _simpan(tahun, baru, versi)
            if resp:
                return resp
            if status == 409:
                galat = ["Draf telah diubah pengguna lain sejak formulir dibuka. Muat ulang halaman, lalu ulangi perubahan."]
            else:
                galat = hasil.galat_list
        else:
            status = 400
        grup = formulir.grup_triwulan(baru) if jenis == "triwulan" else formulir.grup_narasi(baru)
    return render_template("admin/formulir.html", tahun=tahun, jenis=jenis, grup=grup, versi=r["versi"],
                           galat=galat), status


@bp.route("/<int:tahun>/triwulan", methods=["GET", "POST"])
@perlu_masuk()
def triwulan(tahun):
    return _formulir(tahun, "triwulan")


@bp.route("/<int:tahun>/narasi", methods=["GET", "POST"])
@perlu_masuk()
def narasi(tahun):
    return _formulir(tahun, "narasi")


@bp.route("/<int:tahun>/json", methods=["GET", "POST"])
@perlu_masuk()
def json_editor(tahun):
    r = _ambil(tahun)
    teks = json.dumps(r["draf"], ensure_ascii=False, indent=2)
    galat, peringatan, status = [], [], 200
    if request.method == "POST":
        versi = _versi_form()
        berkas = request.files.get("berkas")
        teks = berkas.read().decode("utf-8", errors="replace") if berkas and berkas.filename else request.form.get("dokumen", "")
        try:
            data = json.loads(teks)
        except json.JSONDecodeError as e:
            galat, status = [f"JSON tidak valid pada baris {e.lineno}, kolom {e.colno}: {e.msg}"], 400
        else:
            resp, hasil, status = _simpan(tahun, data, versi)
            if resp:
                return resp
            galat = (["Draf telah diubah pengguna lain sejak halaman dibuka. Muat ulang halaman."]
                     if status == 409 else hasil.galat_list)
            peringatan = hasil.peringatan_list
    return render_template("admin/json.html", tahun=tahun, teks=teks, versi=r["versi"], galat=galat,
                           peringatan=peringatan), status


# Pratinjau, terbit, riwayat ------------------------------------------------

@bp.get("/<int:tahun>/pratinjau")
@perlu_masuk()
def pratinjau(tahun):
    r = _ambil(tahun)
    d = r["draf"]
    if d.get("status") != "terisi":
        return render_template("tahun_disiapkan.html", tahun=tahun, pratinjau=True)
    ctx = konteks_laporan(d, url_for("admin.draf_json", tahun=tahun), meta=r, pratinjau=True)
    return render_template(templat_laporan(d), **ctx)


@bp.get("/<int:tahun>/draf.json")
@perlu_masuk()
def draf_json(tahun):
    return jsonify(_ambil(tahun)["draf"])


@bp.get("/<int:tahun>/validasi")
@perlu_masuk()
def laporan_validasi(tahun):
    r = _ambil(tahun)
    return render_template("admin/validasi.html", tahun=tahun, hasil=validasi.periksa(r["draf"], tahun),
                           versi=r["versi"], token=turunan.hitung(r["draf"])["token"])


@bp.post("/<int:tahun>/terbitkan")
@perlu_masuk("admin")
def terbitkan(tahun):
    versi = _versi_form()
    r = _ambil(tahun)
    hasil = validasi.periksa(r["draf"], tahun)
    if not hasil.boleh_terbit:
        flash(f"Draf {tahun} belum dapat diterbitkan karena {len(hasil.galat_list) + len(hasil.peringatan_list)}"
              " pemeriksaan belum lulus.", "peringatan")
        return redirect(url_for("admin.laporan_validasi", tahun=tahun))
    try:
        berubah = repositori.terbitkan(tahun, versi, g.pengguna["nama"])
    except repositori.Konflik:
        flash("Draf berubah sejak halaman dibuka. Periksa pratinjau lalu terbitkan ulang.", "peringatan")
        return redirect(url_for("admin.dasbor")), 409
    flash(f"Tahun {tahun} versi {r['versi']} diterbitkan." if berubah else "Draf ini sudah terbit.", "info")
    return redirect(url_for("admin.dasbor"))


@bp.get("/<int:tahun>/riwayat")
@perlu_masuk()
def riwayat(tahun):
    _ambil(tahun)
    return render_template("admin/riwayat.html", tahun=tahun, baris=repositori.riwayat(tahun))


@bp.get("/riwayat/<int:ident>.json")
@perlu_masuk()
def unduh_riwayat(ident):
    try:
        r = repositori.ambil_riwayat(ident)
    except repositori.TidakDitemukan:
        abort(404)
    isi = json.dumps(json.loads(r["data"]), ensure_ascii=False, indent=2) + "\n"
    nama = f"{r['tahun']}-v{r['versi']}-{r['aksi']}.json"
    return Response(isi, mimetype="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{nama}"'})
