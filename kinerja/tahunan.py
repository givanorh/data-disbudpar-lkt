"""Angka turunan dan aturan validasi untuk dokumen berformat tahunan.

Format tahunan ("format": "tahunan") dipakai untuk tahun yang sudah ditutup
dengan LAKIP, misalnya 2023 sampai 2025. Strukturnya lebih sederhana daripada
format triwulan 2026: setiap IKU memuat target, realisasi, dan capaian tertulis,
lalu modul ini menghitung ulang capaian dari angka sumber. Rincian skema ada
di docs/SKEMA-DATA.md bagian "Format tahunan".
"""
import math

from .format import angka, persen, rupiah, rupiah_singkat, triwulan


def _p(nilai, desimal=2):
    """Persentase hasil hitung selalu dengan jumlah desimal tetap: 31,80%; 82,0%."""
    return persen(nilai, desimal, buang_nol=False)

KELOMPOK = ("pariwisata", "kebudayaan", "penunjang")
ANGKA_HURUF = {0: "nol", 1: "satu", 2: "dua", 3: "tiga", 4: "empat"}


def _angka(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _iku(d, ident):
    return next((x for x in d.get("iku", []) if x.get("id") == ident), None)


def _pct(bagian, total):
    return bagian / total * 100 if total else None


def _kode_token(kode):
    return "persen_program_" + kode.replace(".", "_").replace("-", "_")


# ------------------------------------------------------------------ turunan

def hitung(d):
    h = {"token": {}, "kartu": [], "sorotan": [], "ringkasan_singkat": None,
         "iku_tabel": [], "kunjungan": None, "anggaran": None}
    if d.get("status") != "terisi":
        return h
    t = h["token"]
    tahun = d.get("tahun")
    t["tahun"] = str(tahun)
    t["tahun_lalu"] = str(tahun - 1)
    _kunjungan(d, h)
    _budaya(d, h)
    _akip(d, h)
    _anggaran(d, h)
    _iku_tabel(d, h)
    _kartu(d, h)
    return h


def _kunjungan(d, h):
    t = h["token"]
    tahun = d["tahun"]
    seri = {x["tahun"]: x for x in d.get("kunjungan_tahunan", [])}
    kini, lalu = seri.get(tahun), seri.get(tahun - 1)
    if not kini:
        return
    k = {"jumlah": kini["jumlah"], "wisnus": kini.get("wisnus"), "wisman": kini.get("wisman"),
         "seri": [], "triwulan": [], "destinasi": []}
    sebelumnya = None
    for x in sorted(seri.values(), key=lambda x: x["tahun"]):
        tumbuh = _pct(x["jumlah"] - sebelumnya, sebelumnya) if sebelumnya else None
        k["seri"].append({**x, "pertumbuhan_pct": tumbuh})
        sebelumnya = x["jumlah"]
    t["kunjungan_jumlah"] = angka(kini["jumlah"])
    if kini.get("wisnus") is not None:
        t["kunjungan_wisnus"] = angka(kini["wisnus"])
        t["kunjungan_wisman"] = angka(kini["wisman"])
        t["porsi_wisman"] = _p(_pct(kini["wisman"], kini["jumlah"]))
    iku = _iku(d, "kunjungan") or {}
    if lalu:
        k["tahun_lalu"] = lalu["jumlah"]
        k["pertumbuhan_pct"] = _pct(kini["jumlah"] - lalu["jumlah"], lalu["jumlah"])
        t["kunjungan_tahun_lalu"] = angka(lalu["jumlah"])
        t["kunjungan_selisih"] = angka(kini["jumlah"] - lalu["jumlah"])
        t["pertumbuhan_hitung"] = _p(k["pertumbuhan_pct"])
        target_pct = iku.get("target_nilai")
        if _angka(target_pct):
            faktor = 1 + target_pct / 100
            k["target_jumlah"] = round(lalu["jumlah"] * faktor)
            k["capaian_pct"] = _pct(kini["jumlah"], lalu["jumlah"] * faktor)
            t["target_kunjungan_pct"] = persen(target_pct)
            t["target_faktor"] = angka(faktor, 3, buang_nol=True)
            t["target_kunjungan_jumlah"] = angka(k["target_jumlah"])
            t["capaian_kunjungan_hitung"] = _p(k["capaian_pct"])
    tw = [x for x in iku.get("triwulan", []) if x.get("kunjungan") is not None]
    if tw:
        for x in tw:
            capai = _pct(x["kunjungan"], x["target"]) if x.get("target") else None
            k["triwulan"].append({**x, "capaian_pct": capai})
            t[f"kunjungan_tw{x['tw']}"] = angka(x["kunjungan"])
            if x.get("target"):
                t[f"target_tw{x['tw']}"] = angka(x["target"])
                t[f"capaian_tw{x['tw']}"] = _p(capai)
        tinggi = max(tw, key=lambda x: x["kunjungan"])
        rendah = min(tw, key=lambda x: x["kunjungan"])
        t["tw_tertinggi_label"] = triwulan(tinggi["tw"])
        t["tw_tertinggi_jumlah"] = angka(tinggi["kunjungan"])
        t["tw_terendah_label"] = triwulan(rendah["tw"])
        t["tw_terendah_jumlah"] = angka(rendah["kunjungan"])
        if rendah.get("target"):
            t["tw_terendah_capaian"] = _p(_pct(rendah["kunjungan"], rendah["target"]))
        lewat = sum(1 for x in tw if x.get("target") and x["kunjungan"] >= x["target"])
        t["tw_melampaui"] = ANGKA_HURUF.get(lewat, str(lewat))
    dest = sorted(d.get("kunjungan_destinasi", []), key=lambda x: -x["jumlah"])
    if dest:
        k["destinasi"] = [{**x, "porsi_pct": _pct(x["jumlah"], kini["jumlah"])} for x in dest]
        for i, x in enumerate(dest[:2], start=1):
            t[f"destinasi_{i}"] = x["destinasi"]
            t[f"destinasi_{i}_jumlah"] = angka(x["jumlah"])
        if len(dest) >= 2:
            t["destinasi_porsi_dua"] = _p(_pct(dest[0]["jumlah"] + dest[1]["jumlah"], kini["jumlah"]))
        wis = max(dest, key=lambda x: x.get("wisman", 0))
        if wis.get("wisman") and kini.get("wisman"):
            t["destinasi_wisman"] = wis["destinasi"]
            t["destinasi_wisman_jumlah"] = angka(wis["wisman"])
            t["destinasi_wisman_porsi"] = _p(_pct(wis["wisman"], kini["wisman"]))
    h["kunjungan"] = k


def _budaya(d, h):
    t = h["token"]
    x = _iku(d, "budaya")
    if not x:
        return
    if _angka(x.get("target_nilai")):
        t["budaya_target"] = angka(x["target_nilai"])
    if _angka(x.get("realisasi_nilai")):
        t["budaya_realisasi"] = angka(x["realisasi_nilai"])
        if x.get("target_nilai"):
            t["budaya_capaian_hitung"] = _p(_pct(x["realisasi_nilai"], x["target_nilai"]))
    r = x.get("rincian") or {}
    if r.get("cagar_budaya") is not None:
        t["budaya_cb"] = angka(r["cagar_budaya"])
    if r.get("opk") is not None:
        t["budaya_opk"] = angka(r["opk"])


def _akip(d, h):
    t = h["token"]
    x = _iku(d, "akip")
    if not x:
        return
    if x.get("predikat"):
        t["akip_predikat"] = x["predikat"]
    skor = x.get("realisasi_nilai")
    if _angka(skor):
        t["akip_skor"] = angka(skor, 2)
    lalu = x.get("realisasi_sebelumnya") or {}
    if lalu.get("predikat"):
        t["akip_predikat_sebelumnya"] = lalu["predikat"]
    if _angka(lalu.get("skor")):
        t["akip_skor_sebelumnya"] = angka(lalu["skor"], 2)
        if _angka(skor):
            t["akip_kenaikan"] = angka(skor - lalu["skor"], 2)
    komponen = [k for k in x.get("komponen", []) if _angka(k.get("nilai")) and k.get("bobot")]
    if komponen:
        rasio = lambda k: k["nilai"] / k["bobot"] * 100  # noqa: E731
        tinggi, rendah = max(komponen, key=rasio), min(komponen, key=rasio)
        t["akip_komponen_tertinggi"] = tinggi["komponen"].lower()
        t["akip_komponen_tertinggi_persen"] = _p(rasio(tinggi), 1)
        t["akip_komponen_terendah"] = rendah["komponen"].lower()
        t["akip_komponen_terendah_persen"] = _p(rasio(rendah), 1)


def _anggaran(d, h):
    t = h["token"]
    ang = d.get("anggaran") or {}
    prog = ang.get("program") or []
    if not prog:
        return
    pagu = sum(p["pagu"] for p in prog)
    real = sum(p["realisasi"] for p in prog)
    a = {"pagu": pagu, "realisasi": real, "persen": _pct(real, pagu), "sisa": pagu - real,
         "program": [{**p, "persen": _pct(p["realisasi"], p["pagu"])} for p in prog], "kelompok": {}}
    t["anggaran_pagu"] = rupiah(pagu)
    t["anggaran_realisasi"] = rupiah(real)
    t["anggaran_persen"] = _p(a["persen"])
    t["anggaran_sisa"] = rupiah(pagu - real)
    t["anggaran_pagu_singkat"] = rupiah_singkat(pagu)
    t["anggaran_realisasi_singkat"] = rupiah_singkat(real)
    if all(_angka(p.get("pagu_awal")) for p in prog):
        awal = sum(p["pagu_awal"] for p in prog)
        a["pagu_awal"] = awal
        t["anggaran_pagu_awal"] = rupiah(awal)
        t["anggaran_tambahan"] = rupiah(pagu - awal)
        besar = max(prog, key=lambda p: p["pagu"] - p["pagu_awal"])
        t["program_tambahan_terbesar"] = besar["program"]
        t["program_tambahan_terbesar_jumlah"] = rupiah(besar["pagu"] - besar["pagu_awal"])
    for kel in KELOMPOK:
        isi = [p for p in prog if p.get("kelompok") == kel]
        if not isi:
            continue
        kp, kr = sum(p["pagu"] for p in isi), sum(p["realisasi"] for p in isi)
        a["kelompok"][kel] = {"pagu": kp, "realisasi": kr, "persen": _pct(kr, kp)}
        if kel == "penunjang":
            t["porsi_penunjang"] = _p(_pct(kp, pagu))
        else:
            t[f"{kel}_pagu"] = rupiah(kp)
            t[f"{kel}_realisasi"] = rupiah(kr)
            t[f"{kel}_persen"] = _p(_pct(kr, kp))
    berpagu = [p for p in a["program"] if p["pagu"]]
    if berpagu:
        rendah = min(berpagu, key=lambda p: p["persen"])
        t["program_terendah"] = rendah["program"]
        t["program_terendah_persen"] = _p(rendah["persen"])
    for p in a["program"]:
        if p.get("kode") and p["persen"] is not None:
            t[_kode_token(p["kode"])] = _p(p["persen"])
    pd = ang.get("pendapatan")
    if pd and pd.get("target"):
        a["pendapatan"] = {**pd, "persen": _pct(pd["realisasi"], pd["target"])}
        t["pad_target"] = rupiah(pd["target"])
        t["pad_realisasi"] = rupiah(pd["realisasi"])
        t["pad_persen"] = _p(a["pendapatan"]["persen"])
    h["anggaran"] = a


def _iku_tabel(d, h):
    """Baris tabel IKU: target, realisasi, capaian tertulis, dan capaian hitung ulang."""
    k = h.get("kunjungan") or {}
    for x in d.get("iku", []):
        hitung_ulang = None
        if x.get("id") == "kunjungan" and k.get("capaian_pct") is not None:
            hitung_ulang = _p(k["capaian_pct"])
        elif x.get("satuan") == "objek" and x.get("target_nilai") and _angka(x.get("realisasi_nilai")):
            hitung_ulang = _p(_pct(x["realisasi_nilai"], x["target_nilai"]))
        elif x.get("satuan") == "predikat" and x.get("predikat"):
            target = str(x.get("target") or "").split(" ")[0]
            hitung_ulang = "Target predikat tercapai" if target == x["predikat"] else "Target predikat belum tercapai"
        h["iku_tabel"].append({"id": x.get("id"), "sasaran": x.get("sasaran"), "indikator": x.get("indikator"),
                               "target_pk_murni": x.get("target_pk_murni"), "target": x.get("target"),
                               "realisasi": x.get("realisasi"), "capaian_tertulis": x.get("capaian_tertulis"),
                               "capaian_hitung": hitung_ulang, "catatan": x.get("catatan", [])})


def _kartu(d, h):
    kartu, sorot, ringkas = h["kartu"], h["sorotan"], []
    tahun = d["tahun"]
    k = h.get("kunjungan")
    if k:
        teks = "kunjungan wisatawan sepanjang tahun"
        if k.get("pertumbuhan_pct") is not None:
            teks += f", tumbuh {_p(k['pertumbuhan_pct'])} dari tahun {tahun - 1}"
        kartu.append({"metrik": "kunjungan_tahunan", "nilai": k["jumlah"], "judul": angka(k["jumlah"]), "teks": teks + "."})
        sorot.append({"metrik": "kunjungan_tahunan", "nilai": k["jumlah"], "judul": angka(k["jumlah"]),
                      "teks": f"kunjungan wisatawan tahun {tahun}"})
        ringkas.append(f"kunjungan wisatawan {angka(k['jumlah'])} orang")
    b = _iku(d, "budaya")
    if b and _angka(b.get("realisasi_nilai")):
        teks = b.get("label") or "objek budaya"
        kartu.append({"metrik": "objek_budaya", "nilai": b["realisasi_nilai"], "judul": angka(b["realisasi_nilai"]),
                      "teks": f"{teks} dari target {b.get('target')}."})
        sorot.append({"metrik": "objek_budaya", "nilai": b["realisasi_nilai"], "judul": angka(b["realisasi_nilai"]),
                      "teks": teks})
        ringkas.append(f"{angka(b['realisasi_nilai'])} {teks}")
    a = _iku(d, "akip")
    if a and a.get("realisasi"):
        nilai = a.get("realisasi_nilai") if _angka(a.get("realisasi_nilai")) else None
        kartu.append({"metrik": "akip", "nilai": nilai, "judul": a["realisasi"],
                      "teks": f"nilai evaluasi AKIP dengan target {a.get('target')}."})
        sorot.append({"metrik": "akip", "nilai": nilai, "judul": a["realisasi"], "teks": "nilai evaluasi AKIP"})
        ringkas.append(f"nilai AKIP {a['realisasi']}")
    ag = h.get("anggaran")
    if ag and ag.get("pagu"):
        kartu.append({"metrik": "realisasi_anggaran", "nilai": ag["realisasi"], "judul": rupiah_singkat(ag["realisasi"]),
                      "teks": f"realisasi anggaran dari pagu {rupiah_singkat(ag['pagu'])} ({_p(ag['persen'])})."})
        sorot.append({"metrik": "realisasi_anggaran_pct", "nilai": round(ag["persen"], 2), "judul": _p(ag["persen"]),
                      "teks": "realisasi anggaran program"})
        ringkas.append(f"realisasi anggaran {_p(ag['persen'])}")
    if ringkas:
        isi = ", ".join(ringkas[:-1]) + (", dan " if len(ringkas) > 1 else "") + ringkas[-1]
        h["ringkasan_singkat"] = f"Akhir tahun anggaran {tahun}. " + isi[0].upper() + isi[1:] + "."


# ------------------------------------------------------------------ validasi

def periksa_struktur(d, hasil):
    for kunci, tipe in (("iku", list), ("kinerja_bidang", list), ("anggaran", dict), ("narasi", dict),
                        ("catatan_metodologi", dict), ("kunjungan_tahunan", list)):
        if not isinstance(d.get(kunci), tipe):
            hasil.galat(f"kunci '{kunci}' wajib ada dengan tipe {tipe.__name__}")
    if hasil.galat_list:
        return
    if d.get("posisi_tw") != 4:
        hasil.galat("format tahunan wajib memakai 'posisi_tw' = 4")
    for i, x in enumerate(d["iku"]):
        if not isinstance(x, dict) or not x.get("id") or not x.get("indikator"):
            hasil.galat(f"iku[{i}] wajib memiliki 'id' dan 'indikator'")
            continue
        for k in ("target_nilai", "realisasi_nilai"):
            if x.get(k) is not None and not _angka(x[k]):
                hasil.galat(f"iku '{x['id']}': '{k}' wajib angka atau null")
        for tw in x.get("triwulan", []):
            if tw.get("tw") not in (1, 2, 3, 4):
                hasil.galat(f"iku '{x['id']}': nomor triwulan wajib 1 sampai 4")
            for k, v in tw.items():
                if k != "tw" and v is not None and not _angka(v):
                    hasil.galat(f"iku '{x['id']}' TW {tw.get('tw')}: '{k}' wajib angka atau null")
    for x in d["kunjungan_tahunan"]:
        if not isinstance(x.get("tahun"), int) or not _angka(x.get("jumlah")):
            hasil.galat("kunjungan_tahunan wajib berisi 'tahun' (bulat) dan 'jumlah' (angka)")
    for i, b in enumerate(d["kinerja_bidang"]):
        if not b.get("id") or not isinstance(b.get("indikator"), list):
            hasil.galat(f"kinerja_bidang[{i}] wajib memiliki 'id' dan daftar 'indikator'")
            continue
        for ind in b["indikator"]:
            if not ind.get("indikator"):
                hasil.galat(f"{b['id']}: setiap indikator wajib memiliki nama 'indikator'")
    for p in d["anggaran"].get("program", []):
        for k in ("pagu", "realisasi"):
            if not _angka(p.get(k)):
                hasil.galat(f"anggaran program {p.get('kode')}: '{k}' wajib angka")
        if p.get("pagu_awal") is not None and not _angka(p["pagu_awal"]):
            hasil.galat(f"anggaran program {p.get('kode')}: 'pagu_awal' wajib angka")
        if p.get("kelompok") not in KELOMPOK:
            hasil.galat(f"anggaran program {p.get('kode')}: 'kelompok' wajib salah satu dari {', '.join(KELOMPOK)}")
    for k, v in d["narasi"].items():
        if not isinstance(v, str):
            hasil.galat(f"narasi '{k}' wajib berupa teks")
    for k, v in d["catatan_metodologi"].items():
        if not (isinstance(v, dict) and v.get("judul") and v.get("isi")):
            hasil.galat(f"catatan metodologi {k} wajib memiliki 'judul' dan 'isi'")
    for x in d.get("kendala_dan_strategi", []):
        if not (x.get("id") and isinstance(x.get("strategi", []), list)):
            hasil.galat("kendala_dan_strategi wajib memiliki 'id' dan daftar 'strategi'")


def periksa_aturan(d, hasil):
    tahun = d["tahun"]
    seri = {x["tahun"]: x for x in d["kunjungan_tahunan"]}
    for th, x in sorted(seri.items()):
        if x.get("wisnus") is not None and x.get("wisman") is not None:
            hasil.cek(x["wisnus"] + x["wisman"] == x["jumlah"],
                      f"kunjungan {th}: wisnus + wisman = {x['wisnus'] + x['wisman']:,} (tertulis {x['jumlah']:,})")
    hasil.cek(tahun in seri and tahun - 1 in seri, f"kunjungan_tahunan memuat tahun {tahun} dan {tahun - 1}")
    k = _iku(d, "kunjungan")
    if k and tahun in seri and tahun - 1 in seri and _angka(k.get("realisasi_nilai")):
        hitung_ulang = (seri[tahun]["jumlah"] - seri[tahun - 1]["jumlah"]) / seri[tahun - 1]["jumlah"] * 100
        selisih = abs(hitung_ulang - k["realisasi_nilai"])
        if selisih >= 0.05:
            hasil.cek(bool(k.get("catatan")),
                      f"pertumbuhan tertulis {k['realisasi_nilai']}% berbeda {selisih:.2f} poin dari hitung ulang "
                      f"{hitung_ulang:.2f}%: wajib disertai catatan metodologi")
        else:
            hasil.cek(True, f"pertumbuhan tertulis {k['realisasi_nilai']}% sesuai hitung ulang {hitung_ulang:.2f}%")
        tw = [x for x in k.get("triwulan", []) if x.get("kunjungan") is not None]
        if len(tw) == 4:
            hasil.cek(sum(x["kunjungan"] for x in tw) == seri[tahun]["jumlah"],
                      f"jumlah kunjungan empat triwulan = kunjungan tahun {tahun}")
        for x in tw:
            hasil.cek(x["kunjungan"] >= 0, f"kunjungan TW {x['tw']} tidak negatif")
    dest = d.get("kunjungan_destinasi") or []
    if dest and tahun in seri:
        for x in dest:
            hasil.cek(x["wisnus"] + x["wisman"] == x["jumlah"], f"destinasi {x['destinasi']}: wisnus + wisman = jumlah")
        hasil.cek(sum(x["jumlah"] for x in dest) == seri[tahun]["jumlah"],
                  f"jumlah kunjungan per destinasi = kunjungan tahun {tahun}")
    b = _iku(d, "budaya")
    if b and b.get("rincian") and _angka(b.get("realisasi_nilai")):
        r = b["rincian"]
        hasil.cek(r.get("cagar_budaya", 0) + r.get("opk", 0) == b["realisasi_nilai"],
                  f"rincian cagar budaya + OPK = realisasi {b['realisasi_nilai']}")
        if d.get("cagar_budaya") is not None:
            hasil.cek(len(d["cagar_budaya"]) == r.get("cagar_budaya"),
                      f"daftar cagar budaya berisi {len(d['cagar_budaya'])} objek (rincian {r.get('cagar_budaya')})")
        if d.get("opk_dilestarikan") is not None:
            jumlah = sum(x.get("jumlah_objek", 1) for x in d["opk_dilestarikan"])
            hasil.cek(jumlah == r.get("opk"), f"daftar OPK berisi {jumlah} objek (rincian {r.get('opk')})")
    a = _iku(d, "akip")
    if a and a.get("komponen") and _angka(a.get("realisasi_nilai")):
        hasil.cek(sum(x["bobot"] for x in a["komponen"]) == 100, "bobot komponen AKIP = 100")
        total = round(sum(x["nilai"] for x in a["komponen"]), 2)
        hasil.cek(math.isclose(total, a["realisasi_nilai"], abs_tol=0.001),
                  f"AKIP: jumlah komponen {total} = skor {a['realisasi_nilai']}")

    ang = d["anggaran"]
    for p in ang.get("program", []):
        hasil.cek(p["pagu"] >= 0 and p["realisasi"] >= 0, f"anggaran {p['kode']}: pagu dan realisasi tidak negatif")
        if p["pagu"] and p["realisasi"] > p["pagu"]:
            hasil.cek(bool(p.get("catatan")), f"anggaran {p['kode']}: realisasi melebihi pagu wajib disertai catatan metodologi")
    for kunci_tertulis, kunci in (("jumlah_pagu_tertulis", "pagu"), ("jumlah_realisasi_tertulis", "realisasi")):
        if ang.get(kunci_tertulis) is not None:
            jumlah = sum(p[kunci] for p in ang.get("program", []))
            if jumlah != ang[kunci_tertulis]:
                hasil.cek(bool(ang.get("catatan_total")),
                          f"selisih {kunci} tertulis ({ang[kunci_tertulis]:,}) dan hasil penjumlahan ({jumlah:,}) "
                          "wajib disertai catatan metodologi")

    catatan = d["catatan_metodologi"]
    rujukan = set()
    for x in d["iku"] + d["kinerja_bidang"] + d.get("prestasi", []) + d.get("kendala_dan_strategi", []):
        rujukan |= set(x.get("catatan", []))
    rujukan |= set(ang.get("catatan", [])) | set(ang.get("catatan_total", []))
    for p in ang.get("program", []):
        rujukan |= set(p.get("catatan", []))
    for kode in sorted(rujukan):
        hasil.cek(kode in catatan, f"catatan metodologi {kode} tersedia")
    for kode in sorted(set(catatan) - rujukan):
        hasil.cek(False, f"catatan metodologi {kode} tidak dirujuk oleh data")
