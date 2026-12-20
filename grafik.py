"""Grafik dari hasil hitungan. Angkanya datang dari artifact alat di alat.py, bukan dari model AI.

Setiap jenis artifact punya satu fungsi grafik. Fungsinya mengembalikan daftar grafik, dan setiap grafik
berisi judul (kesimpulan dari data), spesifikasi Vega-Lite untuk Streamlit, dan teks alternatif.
Daftar kosong berarti tidak ada yang digambar.
"""

import json

import streamlit as st

from alat import persen, rupiah

# Warna dipilih agar terbaca di mode terang dan gelap. Setiap warna selalu punya label teks.
WARNA_WAJIB = "#C77D3A"
WARNA_DARURAT = "#3F8F6B"
WARNA_BEBAS = "#6F8FBF"
WARNA_POKOK = "#7C8DA6"
WARNA_BUNGA = "#D9822B"
WARNA_ADMIN = "#B5543A"
WARNA_GARIS = "#3F8F6B"

TINGGI_BATANG_DAN_SUMBU = 130
TINGGI_BARIS_LEGENDA = 20

# Label nilai memakai warna teks tema. Aslinya hitam (mode terang), diganti terang di mode gelap.
TEKS_LATAR_TERANG = "#2B2A27"
TEKS_LATAR_GELAP = "#ECE9E3"

# Angka sumbu ditulis Rp1.500.000, bukan 1,500,000.
SUMBU_RUPIAH = {
    "title": None, "tickCount": 4,
    "labelExpr": "'Rp' + replace(format(datum.value, ','), regexp(',', 'g'), '.')",
}
SUMBU_PERSEN = {
    "title": None, "tickCount": 4,
    "labelExpr": "replace(format(datum.value, '.1f'), '.', ',') + '%'",
}


def batang_tumpuk(bagian, batas):
    """Satu batang mendatar yang ditumpuk. `bagian` berisi (nama, nilai, warna), nilai 0 dilewati."""
    terisi = [(nama, nilai, warna) for nama, nilai, warna in bagian if nilai > 0]
    baris = [
        {"bagian": f"{nama} · {rupiah(nilai)}", "nilai": nilai, "urut": urut}
        for urut, (nama, nilai, _) in enumerate(terisi)
    ]
    # Tinggi ini sudah termasuk sumbu dan legenda (satu baris per bagian), bukan hanya batangnya.
    return {
        "height": TINGGI_BATANG_DAN_SUMBU + TINGGI_BARIS_LEGENDA * len(baris),
        "data": {"values": baris},
        "mark": {"type": "bar"},
        "encoding": {
            "x": {
                "field": "nilai", "type": "quantitative", "stack": "zero",
                "scale": {"zero": True, "domain": [0, batas], "nice": False}, "axis": SUMBU_RUPIAH,
            },
            "color": {
                "field": "bagian", "type": "nominal",
                "scale": {"domain": [b["bagian"] for b in baris], "range": [w for _, _, w in terisi]},
                "legend": {
                    "title": None, "orient": "bottom", "direction": "vertical",
                    "labelLimit": 320, "symbolType": "square",
                },
            },
            "order": {"field": "urut", "type": "quantitative"},
            "tooltip": [{"field": "bagian", "type": "nominal", "title": " "}],
        },
    }


def garis_dengan_label(baris, sumbu_x, kunci_y, warna, label_akhir, garis_tambahan=None, dari_nol=True):
    """Garis nilai dari waktu ke waktu. Titik terakhir diberi label kalau label_akhir diisi.

    Sumbu y mulai dari nol, kecuali kenaikannya kecil dibanding nilainya (dari_nol=False).
    """
    lapisan = [
        {
            "data": {"values": baris},
            "mark": {"type": "line", "color": warna, "strokeWidth": 3,
                     "point": {"filled": True, "color": warna}},
            "encoding": {
                "x": {
                    "field": sumbu_x, "type": "quantitative",
                    "axis": {"title": sumbu_x.capitalize(), "tickMinStep": 1, "format": "d"},
                },
                "y": {
                    "field": kunci_y, "type": "quantitative",
                    "scale": {"zero": dari_nol}, "axis": SUMBU_RUPIAH,
                },
                "tooltip": [
                    {"field": sumbu_x, "type": "quantitative", "title": sumbu_x.capitalize()},
                    {"field": "label", "type": "nominal", "title": "Nilai"},
                ],
            },
        },
    ]
    if label_akhir:
        lapisan.append({
            "data": {"values": [{**baris[-1], "label": label_akhir}]},
            "mark": {"type": "text", "align": "right", "dx": -8, "dy": -12, "fontWeight": 600,
                     "color": TEKS_LATAR_TERANG},
            "encoding": {
                "x": {"field": sumbu_x, "type": "quantitative"},
                "y": {"field": kunci_y, "type": "quantitative"},
                "text": {"field": "label", "type": "nominal"},
            },
        })
    return {"height": 240, "layer": lapisan + (garis_tambahan or [])}


def grafik_jadi(judul, spec, keterangan):
    return {"judul": judul, "spec": spec, "alt": f"{judul}. {keterangan}"}


# ---------- Satu fungsi untuk satu jenis artifact ----------

def grafik_anggaran(a):
    if a["setoran_darurat"] > 0 and a["uang_bebas"] == 0:
        judul = f"Sisa {rupiah(a['setoran_darurat'])} seluruhnya untuk dana darurat"
    elif a["setoran_darurat"] > 0:
        judul = f"Sisa {rupiah(a['uang_bebas'])} setelah biaya wajib dan dana darurat"
    elif a["uang_bebas"] > 0:
        judul = f"Sisa {rupiah(a['uang_bebas'])} setelah biaya wajib"
    else:
        judul = "Seluruh sisa uang masuk ke dana darurat"
    spec = batang_tumpuk(
        [
            ("Biaya wajib", a["biaya_wajib"], WARNA_WAJIB),
            ("Dana darurat", a["setoran_darurat"], WARNA_DARURAT),
            ("Uang bebas", a["uang_bebas"], WARNA_BEBAS),
        ],
        batas=a["pemasukan"],
    )
    keterangan = "Pembagian pemasukan " + rupiah(a["pemasukan"]) + ": " + ", ".join(
        b["bagian"] for b in spec["data"]["values"]
    )
    return [grafik_jadi(judul, spec, keterangan)]


def grafik_tabungan(a):
    baris = [
        {"bulan": bulan, "saldo": saldo, "label": rupiah(saldo)} for bulan, saldo in a["titik"]
    ]
    garis_target = [
        {
            "data": {"values": [{"bulan": 0, "saldo": a["target"], "label": f"Target {rupiah(a['target'])}"}]},
            "mark": {"type": "rule", "strokeDash": [6, 4], "color": WARNA_WAJIB, "strokeWidth": 2},
            "encoding": {"y": {"field": "saldo", "type": "quantitative"}},
        },
        {
            "data": {"values": [{"bulan": 0, "saldo": a["target"], "label": f"Target {rupiah(a['target'])}"}]},
            "mark": {"type": "text", "align": "left", "baseline": "bottom", "dx": 4, "dy": -4,
                     "color": WARNA_WAJIB, "fontWeight": 600},
            "encoding": {
                "x": {"field": "bulan", "type": "quantitative"},
                "y": {"field": "saldo", "type": "quantitative"},
                "text": {"field": "label", "type": "nominal"},
            },
        },
    ]
    judul = f"Target {rupiah(a['target'])} tercapai dalam {a['bulan']} bulan"
    spec = garis_dengan_label(
        baris, "bulan", "saldo", WARNA_GARIS, label_akhir=None, garis_tambahan=garis_target
    )
    return [grafik_jadi(judul, spec, f"Saldo tabungan naik dari {rupiah(baris[0]['saldo'])} "
                                     f"ke {rupiah(baris[-1]['saldo'])} dalam {a['bulan']} bulan.")]


def grafik_pinjol_harian(a):
    biaya = a["bunga"] + a["biaya_admin"]
    batang = batang_tumpuk(
        [
            ("Pokok", a["pokok"], WARNA_POKOK),
            ("Bunga", a["bunga"], WARNA_BUNGA),
            ("Biaya admin", a["biaya_admin"], WARNA_ADMIN),
        ],
        batas=a["total_bayar"],
    )
    judul_batang = f"Biaya pinjaman {rupiah(biaya)} untuk pinjam {rupiah(a['pokok'])}"

    baris = [{"hari": hari, "utang": utang, "label": rupiah(utang)} for hari, utang in a["titik"]]
    # Garis putus-putus menandai pokok, jadi jarak ke garis utang adalah biaya yang menumpuk.
    label_pokok = {"hari": 0, "utang": a["pokok"], "label": f"Pokok {rupiah(a['pokok'])}"}
    garis_pokok = [
        {
            "data": {"values": [label_pokok]},
            "mark": {"type": "rule", "strokeDash": [6, 4], "color": WARNA_POKOK, "strokeWidth": 2},
            "encoding": {"y": {"field": "utang", "type": "quantitative"}},
        },
        {
            "data": {"values": [label_pokok]},
            "mark": {"type": "text", "align": "left", "baseline": "bottom", "dx": 4, "dy": -4,
                     "color": WARNA_POKOK, "fontWeight": 600},
            "encoding": {
                "x": {"field": "hari", "type": "quantitative"},
                "y": {"field": "utang", "type": "quantitative"},
                "text": {"field": "label", "type": "nominal"},
            },
        },
    ]
    spec_garis = garis_dengan_label(
        baris, "hari", "utang", WARNA_BUNGA, f"Hari {a['hari']}: {rupiah(a['total_bayar'])}",
        garis_tambahan=garis_pokok, dari_nol=False,
    )
    judul_garis = (
        f"Utang membesar dari {rupiah(baris[0]['utang'])} jadi {rupiah(a['total_bayar'])} "
        f"dalam {a['hari']} hari"
    )
    return [
        grafik_jadi(judul_batang, batang, f"Total bayar {rupiah(a['total_bayar'])}: pokok, bunga, biaya admin."),
        grafik_jadi(judul_garis, spec_garis, f"Total utang naik tiap hari sampai {rupiah(a['total_bayar'])}."),
    ]


def grafik_cicilan(a):
    judul = f"Mencicil menambah {rupiah(a['bunga'])} ({persen(a['bunga_persen_dari_pokok'])} dari pokok)"
    spec = batang_tumpuk(
        [("Pokok", a["pokok"], WARNA_POKOK), ("Bunga", a["bunga"], WARNA_BUNGA)],
        batas=a["total_bayar"],
    )
    return [grafik_jadi(judul, spec, f"Total bayar {rupiah(a['total_bayar'])}: pokok dan bunga.")]


def grafik_bandingkan(a):
    a_, b_ = a["pinjaman"]
    if a_["total_biaya"] == 0 and b_["total_biaya"] == 0:
        return []

    if a["lebih_murah"] == "sama":
        judul = "Total biaya kedua pinjaman sama besar"
    elif a["per_pokok"]:
        murah, mahal = sorted((a_, b_), key=lambda p: p["biaya_persen_dari_pokok"])
        judul = (
            f"{murah['nama']} lebih murah per pokok "
            f"({persen(murah['biaya_persen_dari_pokok'])} dibanding {persen(mahal['biaya_persen_dari_pokok'])})"
        )
    else:
        judul = f"{a['lebih_murah']} lebih murah {rupiah(a['selisih'])}"

    if a["per_pokok"]:
        baris = [
            {"pinjaman": p["nama"][:30], "bagian": "Biaya per pokok", "nilai": p["biaya_persen_dari_pokok"],
             "urut": 0}
            for p in (a_, b_)
        ]
        sumbu_y, urutan = SUMBU_PERSEN, ["Biaya per pokok"]
        warna = [WARNA_BUNGA]
        label_total = [
            {"pinjaman": p["nama"][:30], "total": p["biaya_persen_dari_pokok"],
             "label": persen(p["biaya_persen_dari_pokok"])}
            for p in (a_, b_)
        ]
    else:
        baris = []
        for p in (a_, b_):
            baris.append({"pinjaman": p["nama"][:30], "bagian": "Bunga", "nilai": p["bunga"], "urut": 0})
            baris.append({"pinjaman": p["nama"][:30], "bagian": "Biaya admin", "nilai": p["biaya_admin"], "urut": 1})
        ada_admin = any(p["biaya_admin"] > 0 for p in (a_, b_))
        baris = [b for b in baris if ada_admin or b["bagian"] == "Bunga"]
        sumbu_y = SUMBU_RUPIAH
        urutan = ["Bunga", "Biaya admin"] if ada_admin else ["Bunga"]
        warna = [WARNA_BUNGA, WARNA_ADMIN][: len(urutan)]
        label_total = [
            {"pinjaman": p["nama"][:30], "total": p["total_biaya"], "label": f"Biaya {rupiah(p['total_biaya'])}"}
            for p in (a_, b_)
        ]

    spec = {
        "height": 260,
        "layer": [
            {
                "data": {"values": baris},
                "mark": {"type": "bar"},
                "encoding": {
                    "x": {"field": "pinjaman", "type": "nominal", "axis": {"title": None, "labelAngle": 0}},
                    "y": {
                        "field": "nilai", "type": "quantitative", "stack": "zero",
                        "scale": {"zero": True}, "axis": sumbu_y,
                    },
                    "color": {
                        "field": "bagian", "type": "nominal",
                        "scale": {"domain": urutan, "range": warna},
                        "legend": {"title": None, "orient": "bottom", "symbolType": "square"},
                    },
                    "order": {"field": "urut", "type": "quantitative"},
                    "tooltip": [
                        {"field": "pinjaman", "type": "nominal", "title": "Pinjaman"},
                        {"field": "bagian", "type": "nominal", "title": "Bagian"},
                    ],
                },
            },
            {
                "data": {"values": label_total},
                "mark": {"type": "text", "baseline": "bottom", "dy": -4, "fontWeight": 600,
                     "color": TEKS_LATAR_TERANG},
                "encoding": {
                    "x": {"field": "pinjaman", "type": "nominal"},
                    "y": {"field": "total", "type": "quantitative"},
                    "text": {"field": "label", "type": "nominal"},
                },
            },
        ],
    }
    ringkasan = "; ".join(f"{p['nama']}: biaya {rupiah(p['total_biaya'])}" for p in (a_, b_))
    return [grafik_jadi(judul, spec, ringkasan + ".")]


GRAFIK_PER_JENIS = {
    "anggaran": grafik_anggaran,
    "tabungan": grafik_tabungan,
    "pinjol_harian": grafik_pinjol_harian,
    "cicilan_flat": grafik_cicilan,
    "bandingkan": grafik_bandingkan,
}


def buat_grafik(artifact):
    """Daftar grafik untuk satu artifact. Artifact kosong atau rusak menghasilkan daftar kosong."""
    if not isinstance(artifact, dict) or artifact.get("jenis") not in GRAFIK_PER_JENIS:
        return []
    try:
        return GRAFIK_PER_JENIS[artifact["jenis"]](artifact)
    except (KeyError, TypeError, ValueError, IndexError) as error:
        # Riwayat di browser bisa berubah atau rusak. Lebih baik tanpa grafik daripada error.
        print(f"Grafik dilewati: {type(error).__name__}")
        return []


def sesuaikan_tema(spec, gelap):
    """Ganti warna teks label supaya terbaca di mode gelap."""
    if not gelap:
        return spec
    return json.loads(json.dumps(spec).replace(TEKS_LATAR_TERANG, TEKS_LATAR_GELAP))


def tema_gelap():
    try:
        return st.context.theme.type == "dark"
    except (AttributeError, RuntimeError):  # di luar halaman Streamlit, misalnya saat tes
        return False


def tampilkan_grafik(artifact):
    """Gambar semua grafik dari satu artifact di halaman."""
    for g in buat_grafik(artifact):
        st.markdown(f"**{g['judul']}**")
        st.vega_lite_chart(sesuaikan_tema(g["spec"], tema_gelap()), width="stretch", alt=g["alt"])
