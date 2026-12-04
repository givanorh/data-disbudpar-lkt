"""Perintah CLI: flask --app kinerja <perintah>."""
import json
import sys
from pathlib import Path

import click
from flask import Blueprint

from . import db, repositori, validasi

bp = Blueprint("cli", __name__, cli_group=None)


@bp.cli.command("init-db")
def init_db():
    """Buat tabel basis data (aman dijalankan berulang)."""
    db.inisialisasi()
    click.echo("Basis data siap.")


@bp.cli.command("impor")
@click.argument("berkas", nargs=-1, type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--terbitkan", is_flag=True, help="Terbitkan setelah impor bila semua pemeriksaan lulus.")
@click.option("--oleh", default="cli", show_default=True, help="Nama yang dicatat di riwayat.")
def impor(berkas, terbitkan, oleh):
    """Impor data/<tahun>.json ke draf. Idempoten: isi yang sama tidak membuat versi baru."""
    db.inisialisasi()
    gagal = False
    for path in berkas:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            click.echo(f"GAGAL {path}: JSON tidak valid ({e})", err=True)
            gagal = True
            continue
        tahun = data.get("tahun") if isinstance(data, dict) else None
        hasil = validasi.periksa(data, tahun)
        if not hasil.boleh_simpan:
            click.echo(f"GAGAL {path}: " + "; ".join(hasil.galat_list), err=True)
            gagal = True
            continue
        versi, berubah = repositori.simpan_draf(tahun, data, None, oleh, "impor")
        click.echo(f"{path}: draf {tahun} versi {versi} ({'diperbarui' if berubah else 'tidak berubah'})")
        if terbitkan:
            if not hasil.boleh_terbit:
                click.echo(f"  tidak diterbitkan: {len(hasil.peringatan_list)} peringatan", err=True)
                for p in hasil.peringatan_list:
                    click.echo(f"  - {p}", err=True)
                gagal = True
                continue
            berubah = repositori.terbitkan(tahun, versi, oleh)
            click.echo(f"  {'diterbitkan' if berubah else 'sudah terbit'}")
    sys.exit(1 if gagal else 0)


@bp.cli.command("ekspor")
@click.argument("folder", type=click.Path(file_okay=False, path_type=Path))
@click.option("--draf", is_flag=True, help="Ekspor draf, bukan dokumen terbit.")
def ekspor(folder, draf):
    """Tulis dokumen setiap tahun ke FOLDER/<tahun>.json (untuk disinkronkan ke repositori)."""
    folder.mkdir(parents=True, exist_ok=True)
    for b in repositori.daftar_tahun():
        r = repositori.ambil(b["tahun"])
        data = r["draf"] if draf else r["terbit"]
        if data is None:
            continue
        (folder / f"{b['tahun']}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                                   encoding="utf-8")
        click.echo(f"{folder / (str(b['tahun']) + '.json')}")


@bp.cli.command("buat-pengguna")
@click.argument("nama")
@click.option("--peran", type=click.Choice(["editor", "admin"]), default="editor", show_default=True)
@click.password_option("--sandi", prompt="Sandi", confirmation_prompt=True)
def buat_pengguna(nama, peran, sandi):
    """Buat akun panel admin."""
    if len(sandi) < 12:
        raise click.BadParameter("sandi minimal 12 karakter", param_hint="--sandi")
    db.inisialisasi()
    repositori.buat_pengguna(nama, sandi, peran)
    click.echo(f"Pengguna {nama} ({peran}) dibuat.")


@bp.cli.command("ganti-sandi")
@click.argument("nama")
@click.password_option("--sandi", prompt="Sandi baru", confirmation_prompt=True)
def ganti_sandi(nama, sandi):
    """Ganti sandi akun panel admin."""
    if len(sandi) < 12:
        raise click.BadParameter("sandi minimal 12 karakter", param_hint="--sandi")
    if not repositori.ganti_sandi(nama, sandi):
        raise click.ClickException(f"pengguna {nama} tidak ditemukan")
    click.echo("Sandi diperbarui.")


@bp.cli.command("cadangan")
@click.argument("tujuan", type=click.Path(dir_okay=False, path_type=Path))
def cadangan(tujuan):
    """Salin basis data secara konsisten (aman saat aplikasi berjalan)."""
    import sqlite3

    tujuan.parent.mkdir(parents=True, exist_ok=True)
    sumber = db.sambung()
    with sqlite3.connect(tujuan) as target:
        sumber.backup(target)
    click.echo(f"Cadangan ditulis ke {tujuan}")
