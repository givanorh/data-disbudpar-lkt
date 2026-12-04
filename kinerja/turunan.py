"""Angka turunan yang dihitung dari dokumen data satu tahun.

Tidak ada angka turunan yang disimpan di basis data. Semua jumlah, persentase,
dan kebutuhan triwulan berikutnya dihitung di sini sehingga selalu konsisten
dengan angka sumber setelah admin memperbarui data.

`hitung(d)` mengembalikan dict:
- token: nilai terformat untuk narasi ([[nama_token]])
- kunjungan, cagar_budaya, opk, akip, anggaran, ...: angka mentah untuk template
- kartu: kartu angka utama halaman laporan
- sorotan: kartu ringkas untuk beranda
- ringkasan_singkat: satu paragraf untuk kartu tahun di beranda

Dokumen berformat tahunan ("format": "tahunan") dihitung oleh kinerja/tahunan.py.
"""
from . import tahunan
from .format import ROMAWI, angka, persen, rupiah, rupiah_singkat, triwulan

FORMAT_TAHUNAN = "tahunan"


def cari_iku(d, ident):
    return next((x for x in d.get("iku", []) if x.get("id") == ident), None)


def cari_bidang(d, kunci):
    return next((b for b in d.get("kinerja_bidang", []) if kunci in b), None)


def _terakhir(seri, kunci):
    isi = [x for x in seri if x.get(kunci) is not None]
    return isi[-1] if isi else None


def _periode(awal, akhir):
    if awal == akhir:
        return triwulan(awal)
    return f"{triwulan(awal)} sampai {triwulan(akhir)}"


def _faktor(pct):
    return angka(1 + pct / 100, 3, buang_nol=True)


def hitung(d):
    if d.get("format") == FORMAT_TAHUNAN:
        return tahunan.hitung(d)
    h = {"token": {}, "kartu": [], "sorotan": [], "ringkasan_singkat": None}
    if d.get("status") != "terisi":
        return h
    t = h["token"]
    tahun = d.get("tahun")
    posisi = d.get("posisi_tw")
    if posisi:
        t["posisi_tw"] = triwulan(posisi)

    _kunjungan(d, h)
    _cagar_budaya(d, h)
    _opk(d, h)
    _akip(d, h)
    _bidang(d, h)
    _anggaran(d, h)
    _lhe(d, h)
    _kartu(d, h, tahun)
    return h


def _kunjungan(d, h):
    k = cari_iku(d, "kunjungan")
    if not k:
        return
    t = h["token"]
    tw = [(x["tw"], x["kunjungan"]) for x in k.get("triwulan", []) if x.get("kunjungan") is not None]
    for x in k.get("triwulan", []):
        if x.get("kunjungan") is not None:
            t[f"kunjungan_tw{x['tw']}"] = angka(x["kunjungan"])
        if x.get("pertumbuhan_pct") is not None:
            t[f"pertumbuhan_tw{x['tw']}"] = persen(x["pertumbuhan_pct"])
    if not tw:
        return
    kumulatif = sum(v for _, v in tw)
    dasar = k.get("baseline", {}).get("jumlah_kunjungan")
    tertinggi = max(tw, key=lambda x: x[1])
    r = {
        "kumulatif": kumulatif,
        "periode": _periode(tw[0][0], tw[-1][0]),
        "tw_terakhir": tw[-1][0],
        "rata2": round(kumulatif / len(tw)),
        "tertinggi_tw": tertinggi[0],
        "tertinggi": tertinggi[1],
        "kebutuhan": [],
    }
    t.update({
        "kunjungan_kumulatif": angka(kumulatif),
        "kunjungan_periode": r["periode"],
        "kunjungan_rata2": angka(r["rata2"]),
        "kunjungan_tw_tertinggi_label": triwulan(tertinggi[0]),
        "kunjungan_tw_tertinggi": angka(tertinggi[1]),
    })
    if dasar:
        r["persen_tahun_lalu"] = kumulatif / dasar * 100
        t["kunjungan_tahun_lalu"] = angka(dasar)
        t["kunjungan_persen_tahun_lalu"] = persen(r["persen_tahun_lalu"])
        # Kebutuhan triwulan terakhir hanya dihitung saat TW I-III lengkap dan TW IV belum ada.
        if [x for x, _ in tw] == [1, 2, 3]:
            for kode, label, pct in (("renstra", "Renstra", k.get("target_renstra")),
                                     ("pk", "PK", k.get("target_pk"))):
                if pct is None:
                    continue
                target = round(dasar * (1 + pct / 100))
                kebutuhan = target - kumulatif
                r["kebutuhan"].append({
                    "kode": kode,
                    "skenario": f"{label} {persen(pct, 1)}",
                    "rumus": f"{angka(dasar)} × {_faktor(pct)}",
                    "target": target,
                    "kebutuhan": kebutuhan,
                })
                t[f"target_{kode}_jumlah"] = angka(target)
                t[f"kebutuhan_tw4_{kode}"] = angka(kebutuhan)
                t[f"kebutuhan_tw4_{kode}_rasio"] = angka(kebutuhan / tertinggi[1], 2)
    h["kunjungan"] = r


def _cagar_budaya(d, h):
    c = cari_iku(d, "cagar_budaya")
    if not c:
        return
    t = h["token"]
    akhir = _terakhir(c.get("triwulan", []), "objek_kumulatif")
    objek = akhir["objek_kumulatif"] if akhir else c.get("baseline", {}).get("objek")
    pct = akhir["pct"] if akhir else c.get("baseline", {}).get("realisasi_pct")
    basis = c.get("basis_jumlah")
    r = {"ditetapkan": objek, "persen": pct, "basis": basis,
         "target": c.get("target_objek"), "target_pct": c.get("target_pk"),
         "calon": c.get("calon_tw4")}
    if r["calon"] and basis:
        r["calon_persen"] = r["calon"] / basis * 100
    t.update({"cb_ditetapkan": angka(objek), "cb_persen": persen(pct), "cb_basis": angka(basis),
              "cb_target": angka(r["target"]), "cb_calon": angka(r["calon"])})
    h["cagar_budaya"] = r


def _opk(d, h):
    o = cari_iku(d, "opk")
    if not o:
        return
    t = h["token"]
    akhir = _terakhir(o.get("triwulan", []), "objek_kumulatif")
    if not akhir:
        return
    kum = akhir["objek_kumulatif"]
    basis = o.get("basis_jumlah")
    r = {"kumulatif": kum, "persen": akhir.get("pct"), "basis": basis}
    t.update({"opk_kumulatif": angka(kum), "opk_persen": persen(akhir.get("pct")), "opk_basis": angka(basis)})
    if o.get("target_objek"):
        r["capaian_pk"] = kum / o["target_objek"] * 100
        t["opk_target_pk_objek"] = angka(o["target_objek"])
        t["opk_capaian_pk"] = persen(r["capaian_pk"])
    if o.get("target_renstra") and basis:
        objek_renstra = o["target_renstra"] / 100 * basis
        r["capaian_renstra"] = kum / objek_renstra * 100
        t["opk_renstra_objek"] = angka(round(objek_renstra))
        t["opk_capaian_renstra"] = persen(r["capaian_renstra"], 1)
    h["opk"] = r


def _akip(d, h):
    a = cari_iku(d, "akip")
    if not a or not a.get("realisasi"):
        return
    t = h["token"]
    skor = a["realisasi"].get("skor")
    komponen = []
    for x in a.get("komponen", []):
        nilai = x.get("nilai_2026", x.get("nilai"))
        komponen.append({**x, "nilai_tampil": nilai,
                         "rasio": nilai / x["bobot"] * 100 if x.get("bobot") else None})
    r = {"skor": skor, "predikat": a["realisasi"].get("predikat"), "komponen": komponen}
    t.update({"akip_skor": angka(skor, 2), "akip_predikat": r["predikat"]})
    riwayat = sorted(a.get("riwayat_skor", []), key=lambda x: x["tahun"])
    if len(riwayat) >= 2:
        r["sebelumnya"] = riwayat[-2]["skor"]
        t["akip_skor_sebelumnya"] = angka(riwayat[-2]["skor"], 2)
        t["akip_kenaikan"] = angka(skor - riwayat[-2]["skor"], 2)
    if a.get("target_renstra_skor") is not None:
        t["akip_selisih_renstra"] = angka(a["target_renstra_skor"] - skor, 2)
    h["akip"] = r


def _bidang(d, h):
    t = h["token"]
    dest = cari_bidang(d, "pelatihan")
    if dest:
        jumlah = sum(x.get("peserta", 0) for x in dest["pelatihan"])
        h["tenaga_terlatih"] = {"jumlah": jumlah, "target": dest.get("target_tenaga_terlatih")}
        t["tenaga_terlatih"] = angka(jumlah)
    pem = cari_bidang(d, "informasi_per_tw")
    if pem:
        kum = sum(x for x in pem["informasi_per_tw"] if x)
        target = pem.get("target_informasi")
        r = {"kumulatif": kum, "target": target}
        t["informasi_kumulatif"] = angka(kum)
        if target:
            r["persen_target"] = kum / target * 100
            t.update({"informasi_target": angka(target),
                      "informasi_persen_target": persen(r["persen_target"], 1),
                      "informasi_sisa": angka(max(0, target - kum))})
        h["informasi"] = r
        ek = pem.get("pelaku_ekraf_tervalidasi")
        if ek:
            jumlah, target = ek["jumlah"], pem.get("target_pelaku")
            t["ekraf_tervalidasi"] = angka(jumlah)
            h["ekraf"] = {"jumlah": jumlah, "target": target}
            if target:
                t.update({"ekraf_target": angka(target),
                          "ekraf_persen_target": persen(jumlah / target * 100, 1),
                          "ekraf_sisa": angka(max(0, target - jumlah))})
    keb = cari_bidang(d, "sanggar_dibina_kumulatif")
    if keb:
        seri = [x for x in keb["sanggar_dibina_kumulatif"] if x is not None]
        if seri:
            kum, basis = seri[-1], keb.get("basis_sanggar")
            r = {"kumulatif": kum, "basis": basis}
            t.update({"sanggar_kumulatif": angka(kum), "sanggar_basis": angka(basis)})
            if basis and keb.get("target_sanggar_pct"):
                target = round(keb["target_sanggar_pct"] / 100 * basis)
                r["target"] = target
                t.update({"sanggar_target": angka(target), "sanggar_sisa": angka(max(0, target - kum))})
            h["sanggar"] = r


def _anggaran(d, h):
    a = d.get("anggaran") or {}
    program = a.get("program") or []
    if not program:
        return
    t = h["token"]
    baris = []
    for p in program:
        pct = p["realisasi"] / p["pagu"] * 100 if p.get("pagu") else None
        baris.append({**p, "persen": pct})
        if pct is not None:
            t["persen_program_" + p["kode"].replace(".", "_")] = persen(pct)
    pagu = sum(p.get("pagu") or 0 for p in program)
    real = sum(p.get("realisasi") or 0 for p in program)
    kelompok = {}
    for p in program:
        k = kelompok.setdefault(p.get("kelompok", "lain"), {"pagu": 0, "realisasi": 0})
        k["pagu"] += p.get("pagu") or 0
        k["realisasi"] += p.get("realisasi") or 0
    for k in kelompok.values():
        k["persen"] = k["realisasi"] / k["pagu"] * 100 if k["pagu"] else None
    r = {"program": baris, "pagu": pagu, "realisasi": real,
         "persen": real / pagu * 100 if pagu else None, "kelompok": kelompok}
    t.update({"anggaran_pagu": rupiah(pagu), "anggaran_realisasi": rupiah(real),
              "anggaran_persen": persen(r["persen"]),
              "anggaran_pagu_singkat": rupiah_singkat(pagu),
              "anggaran_realisasi_singkat": rupiah_singkat(real)})
    if pagu and "penunjang" in kelompok:
        t["porsi_penunjang"] = persen(kelompok["penunjang"]["pagu"] / pagu * 100)
    for nama in ("pariwisata", "kebudayaan"):
        if nama in kelompok:
            t[f"{nama}_pagu"] = rupiah(kelompok[nama]["pagu"])
            t[f"{nama}_persen"] = persen(kelompok[nama]["persen"])
    h["anggaran"] = r


def _lhe(d, h):
    t = h["token"]
    lhe = d.get("tindak_lanjut_lhe") or {}
    rek = lhe.get("rekomendasi") or []
    if rek:
        selesai = sum(1 for x in rek if str(x.get("status", "")).lower().startswith("telah"))
        h["lhe"] = {"jumlah": len(rek), "selesai": selesai, "tahun": lhe.get("tahun_rekomendasi")}
        t.update({"lhe_jumlah": angka(len(rek)), "lhe_selesai": angka(selesai)})
    l25 = d.get("tindak_lanjut_lhe_2025") or {}
    if l25:
        t.update({"lhe2025_jumlah": angka(l25.get("jumlah_rekomendasi")),
                  "lhe2025_selesai": angka(l25.get("jumlah_selesai"))})


def _kartu(d, h, tahun):
    kartu, sorot = h["kartu"], h["sorotan"]
    ringkas = []
    k = h.get("kunjungan")
    if k:
        teks = f"kunjungan wisatawan pada {k['periode']}"
        if k.get("persen_tahun_lalu") is not None:
            teks += f", setara {persen(k['persen_tahun_lalu'])} dari total kunjungan tahun {tahun - 1}"
        kartu.append({"metrik": "kunjungan_kumulatif", "nilai": k["kumulatif"],
                      "judul": angka(k["kumulatif"]), "teks": teks + "."})
        sorot.append({"metrik": "kunjungan_kumulatif", "nilai": k["kumulatif"],
                      "judul": angka(k["kumulatif"]), "teks": f"kunjungan wisatawan ({k['periode']})"})
        ringkas.append(f"Kunjungan wisatawan {k['periode']} sebanyak {angka(k['kumulatif'])} orang")
    a = h.get("akip")
    if a:
        judul = f"{a['predikat']} ({angka(a['skor'], 2)})"
        target_pk = str((cari_iku(d, "akip") or {}).get("target_pk") or "")
        teks = "nilai evaluasi AKIP dari Inspektorat Kabupaten Langkat"
        if a["predikat"] and target_pk.split(" ")[0] == a["predikat"]:
            teks += ", sesuai target PK"
        kartu.append({"metrik": "akip", "nilai": a["skor"], "judul": judul, "teks": teks + "."})
        sorot.append({"metrik": "akip", "nilai": a["skor"], "judul": judul, "teks": "nilai evaluasi AKIP"})
        ringkas.append(f"nilai AKIP {judul}")
    tt = h.get("tenaga_terlatih")
    if tt:
        teks = "tenaga kerja pariwisata terlatih"
        if tt.get("target"):
            teks += ", memenuhi target tahunan." if tt["jumlah"] >= tt["target"] else f" dari target {angka(tt['target'])} orang."
        kartu.append({"metrik": "tenaga_terlatih", "nilai": tt["jumlah"],
                      "judul": f"{angka(tt['jumlah'])} orang", "teks": teks})
        ringkas.append(f"{angka(tt['jumlah'])} tenaga kerja pariwisata terlatih")
    inf = h.get("informasi")
    if inf and inf.get("target"):
        kartu.append({"metrik": "informasi_pemasaran", "nilai": inf["kumulatif"],
                      "judul": f"{angka(inf['kumulatif'])} dari {angka(inf['target'])}",
                      "teks": "informasi pemasaran pariwisata telah dipublikasikan."})
    o = h.get("opk")
    if o:
        kartu.append({"metrik": "opk", "nilai": o["kumulatif"], "judul": f"{angka(o['kumulatif'])} OPK",
                      "teks": "telah dilindungi, dikembangkan, atau dimanfaatkan."})
        sorot.append({"metrik": "opk", "nilai": o["kumulatif"], "judul": angka(o["kumulatif"]),
                      "teks": "Objek Pemajuan Kebudayaan dilestarikan"})
    c = h.get("cagar_budaya")
    if c and c.get("ditetapkan") is not None:
        teks = "telah ditetapkan"
        if c.get("calon") and d.get("posisi_tw", 4) < 4:
            teks += f"; {angka(c['calon'])} calon dijadwalkan pada TW IV"
        kartu.append({"metrik": "cagar_budaya", "nilai": c["ditetapkan"],
                      "judul": f"{angka(c['ditetapkan'])} cagar budaya", "teks": teks + "."})
    ag = h.get("anggaran")
    if ag and ag.get("pagu"):
        kartu.append({"metrik": "realisasi_anggaran", "nilai": ag["realisasi"],
                      "judul": rupiah_singkat(ag["realisasi"]),
                      "teks": f"realisasi anggaran dari pagu program {rupiah_singkat(ag['pagu'])} ({persen(ag['persen'])})."})
        sorot.append({"metrik": "realisasi_anggaran_pct", "nilai": round(ag["persen"], 2),
                      "judul": persen(ag["persen"]), "teks": "realisasi anggaran program"})
        ringkas.append(f"realisasi anggaran {rupiah_singkat(ag['realisasi'])}")
    lhe = h.get("lhe")
    if lhe:
        kartu.append({"metrik": "lhe", "nilai": lhe["selesai"],
                      "judul": f"{angka(lhe['selesai'])} dari {angka(lhe['jumlah'])}",
                      "teks": f"rekomendasi LHE AKIP {lhe.get('tahun') or tahun} telah ditindaklanjuti."})
    if ringkas:
        awal = f"Posisi {d.get('posisi_data', '').split(' (')[0]}. " if d.get("posisi_data") else ""
        isi = ", ".join(ringkas[:-1]) + (", dan " if len(ringkas) > 1 else "") + ringkas[-1]
        h["ringkasan_singkat"] = awal + isi[0].upper() + isi[1:] + "."
