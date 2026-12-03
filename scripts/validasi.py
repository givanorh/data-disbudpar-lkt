#!/usr/bin/env python3
"""Validasi data kinerja Disbudpar Langkat.

Memeriksa struktur file data/<tahun>.json dan menghitung ulang angka turunan
(jumlah, persentase, kebutuhan Triwulan IV) agar konsisten dengan angka sumber.

Pemakaian:
    python3 scripts/validasi.py            # semua tahun
    python3 scripts/validasi.py 2026       # satu tahun
Keluar dengan kode 1 bila ada pemeriksaan yang gagal.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TAHUN_TERSEDIA = [2023, 2024, 2025, 2026]
KUNCI_WAJIB = ["tahun", "status", "iku", "kinerja_bidang", "anggaran"]

gagal = []
lulus = []


def cek(kondisi, pesan):
    (lulus if kondisi else gagal).append(pesan)


def rupiah(n):
    return "Rp" + f"{n:,}".replace(",", ".")


def validasi_tahun(tahun):
    path = DATA / f"{tahun}.json"
    if not path.exists():
        gagal.append(f"{tahun}: file {path.name} tidak ditemukan")
        return
    d = json.loads(path.read_text(encoding="utf-8"))
    for k in KUNCI_WAJIB:
        cek(k in d, f"{tahun}: kunci '{k}' tersedia")
    cek(d.get("tahun") == tahun, f"{tahun}: nilai 'tahun' sesuai nama file")
    if d.get("status") != "terisi":
        lulus.append(f"{tahun}: status '{d.get('status')}', pemeriksaan angka dilewati")
        return

    iku = {x["id"]: x for x in d["iku"]}

    # 1. Kunjungan wisatawan
    k = iku["kunjungan"]
    tw = [x["kunjungan"] for x in k["triwulan"] if x["kunjungan"] is not None]
    cek(sum(tw) == k["kumulatif_tw1_tw3"],
        f"kunjungan kumulatif TW I-III = {sum(tw):,} (tertulis {k['kumulatif_tw1_tw3']:,})")
    b = k["baseline"]
    cek(b["wisnus"] + b["wisman"] == b["jumlah_kunjungan"],
        f"kunjungan 2025: wisnus + wisman = {b['wisnus'] + b['wisman']:,}")
    cek(math.isclose(k["baseline"]["realisasi_pct"] + k["target_renstra"], k["target_pk"], abs_tol=0.001),
        "target PK 33,9% = realisasi 2025 31,7% + target Renstra 2,2%")
    sk = k["analisis_kebutuhan_tw4"]
    t_renstra = round(b["jumlah_kunjungan"] * (1 + k["target_renstra"] / 100))
    cek(t_renstra == sk["skenario_renstra_2_2_pct"]["target_jumlah"],
        f"target jumlah skenario Renstra = {t_renstra:,}")
    cek(t_renstra - sum(tw) == sk["skenario_renstra_2_2_pct"]["kebutuhan_tw4"],
        f"kebutuhan TW IV skenario Renstra = {t_renstra - sum(tw):,}")
    t_pk = math.floor(b["jumlah_kunjungan"] * (1 + k["target_pk"] / 100))
    cek(t_pk == sk["skenario_pk_33_9_pct"]["target_jumlah"],
        f"target jumlah skenario PK = {t_pk:,}")
    cek(t_pk - sum(tw) == sk["skenario_pk_33_9_pct"]["kebutuhan_tw4"],
        f"kebutuhan TW IV skenario PK = {t_pk - sum(tw):,}")

    # 2. Cagar budaya dan OPK
    cb = iku["cagar_budaya"]
    cek(math.isclose(25 / 133 * 100, cb["baseline"]["realisasi_pct"], abs_tol=0.01),
        f"cagar budaya 25/133 = {25 / 133 * 100:.2f}%")
    opk = iku["opk"]
    for x in opk["triwulan"]:
        if x["objek_kumulatif"] is None:
            continue
        hitung = x["objek_kumulatif"] / 473 * 100
        cek(abs(hitung - x["pct"]) < 0.02,
            f"OPK TW {x['tw']}: {x['objek_kumulatif']}/473 = {hitung:.2f}% (tertulis {x['pct']}%)")
    cek(len(opk["objek_terealisasi"]) == opk["triwulan"][2]["objek_kumulatif"],
        f"daftar OPK terealisasi berisi {len(opk['objek_terealisasi'])} objek")
    cek(len(d.get("cagar_budaya_ditetapkan", [])) == cb["baseline"]["objek"],
        f"daftar cagar budaya berisi {len(d.get('cagar_budaya_ditetapkan', []))} objek")

    # 3. AKIP
    akip = iku["akip"]
    for kolom in ("nilai_2025", "nilai_2026"):
        total = round(sum(x[kolom] for x in akip["komponen"]), 2)
        cek(math.isclose(total, akip["realisasi"]["skor"], abs_tol=0.001),
            f"AKIP {kolom}: jumlah komponen = {total}")
    cek(sum(x["bobot"] for x in akip["komponen"]) == 100, "bobot komponen AKIP = 100")

    # 4. Anggaran
    a = d["anggaran"]
    p = sum(x["pagu"] for x in a["program"])
    r = sum(x["realisasi"] for x in a["program"])
    cek(p == a["jumlah_pagu_hitung"], f"jumlah pagu program = {rupiah(p)}")
    cek(r == a["jumlah_realisasi_hitung"], f"jumlah realisasi program = {rupiah(r)}")
    cek(math.isclose(round(r / p * 100, 2), a["persentase_hitung"], abs_tol=0.005),
        f"persentase realisasi = {r / p * 100:.2f}%")
    cek(a["jumlah_pagu_tertulis_di_paparan"] - p == 1_000_000_000,
        "selisih pagu tertulis di paparan dan hasil penjumlahan = Rp1.000.000.000 (lihat catatan M7)")

    # 5. Pemasaran dan ekraf
    for bdg in d["kinerja_bidang"]:
        if "informasi_per_tw" in bdg:
            s = sum(x for x in bdg["informasi_per_tw"] if x)
            cek(s == 40, f"informasi pemasaran kumulatif = {s}")
            cek(sum(bdg["pelaku_ekraf_tervalidasi"]["per_subsektor"].values())
                == bdg["pelaku_ekraf_tervalidasi"]["jumlah"],
                "pelaku ekraf per subsektor = jumlah tervalidasi")
        if "pelatihan" in bdg:
            s = sum(x["peserta"] for x in bdg["pelatihan"])
            cek(s == 140, f"peserta pelatihan tenaga pariwisata = {s}")

    # 6. Tindak lanjut LHE
    t = d["tindak_lanjut_lhe"]
    cek(len(t["rekomendasi"]) == t["jumlah_rekomendasi"], "jumlah rekomendasi LHE sesuai daftar")

    # 7. Rujukan catatan metodologi
    catatan = d.get("catatan_metodologi", {})
    rujukan = []
    for x in d["iku"]:
        rujukan += x.get("catatan", [])
    for x in d["kinerja_bidang"]:
        rujukan += x.get("catatan", [])
    rujukan += a.get("catatan", [])
    rujukan += d.get("tindak_lanjut_lhe_2025", {}).get("catatan", [])
    cek(set(catatan) <= set(rujukan) | {"M1", "M2"}, "setiap catatan metodologi dirujuk oleh data")
    for kode in rujukan:
        cek(kode in catatan, f"catatan metodologi {kode} tersedia")


def main():
    tahun = [int(sys.argv[1])] if len(sys.argv) > 1 else TAHUN_TERSEDIA
    for t in tahun:
        validasi_tahun(t)
    for x in lulus:
        print("  OK   ", x)
    for x in gagal:
        print("  GAGAL", x)
    print(f"\n{len(lulus)} lulus, {len(gagal)} gagal")
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    main()
