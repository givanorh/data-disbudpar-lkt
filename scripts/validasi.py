#!/usr/bin/env python3
"""Validasi berkas data/<tahun>.json dengan aturan yang sama dengan aplikasi.

Pemakaian:
    python3 scripts/validasi.py            # semua tahun di data/
    python3 scripts/validasi.py 2026       # satu tahun
Keluar dengan kode 1 bila ada galat atau peringatan pada tahun berstatus 'terisi'.
"""
import json
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))

from kinerja.validasi import periksa  # noqa: E402


def main():
    if len(sys.argv) > 1:
        berkas = [AKAR / "data" / f"{sys.argv[1]}.json"]
    else:
        berkas = sorted(p for p in (AKAR / "data").glob("[0-9][0-9][0-9][0-9].json"))
    total_gagal = 0
    for path in berkas:
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"  GALAT  {path.name}: {e}")
            total_gagal += 1
            continue
        hasil = periksa(d, int(path.stem))
        for tingkat, pesan in hasil.butir:
            label = {"ok": "OK   ", "peringatan": "PERINGATAN", "galat": "GALAT"}[tingkat]
            print(f"  {label} {path.stem}: {pesan}")
        total_gagal += len(hasil.galat_list) + len(hasil.peringatan_list)
    print(f"\n{total_gagal} pemeriksaan gagal")
    sys.exit(1 if total_gagal else 0)


if __name__ == "__main__":
    main()
