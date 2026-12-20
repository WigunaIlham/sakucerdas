"""Tes data grafik: angka di artifact harus sama dengan angka di teks untuk model."""

import re

import alat


def panggil(alat_tool, **args):
    """Panggil alat seperti yang dilakukan agen, supaya artifact ikut dikembalikan."""
    return alat_tool.invoke({"name": alat_tool.name, "args": args, "id": "1", "type": "tool_call"})


def angka_di_teks(teks):
    return [int(r[2:].replace(".", "")) for r in re.findall(r"Rp[\d.]+", teks)]


# ---------- Anggaran ----------

def anggaran_biasa():
    return panggil(
        alat.susun_anggaran, pemasukan=2_000_000, biaya_bulanan=[700_000], biaya_harian=[25_000]
    )


def test_artifact_anggaran_sama_dengan_teks():
    pesan = anggaran_biasa()
    a = pesan.artifact
    assert a["jenis"] == "anggaran"
    for nilai in (a["pemasukan"], a["biaya_wajib"], a["setoran_darurat"], a["uang_bebas"]):
        assert nilai in angka_di_teks(pesan.content)


def test_bagian_anggaran_berjumlah_sama_dengan_pemasukan():
    a = anggaran_biasa().artifact
    assert a["biaya_wajib"] + a["setoran_darurat"] + a["uang_bebas"] == a["pemasukan"]


def test_anggaran_defisit_atau_tidak_valid_tidak_menghasilkan_grafik():
    defisit = panggil(alat.susun_anggaran, pemasukan=1_000_000, biaya_bulanan=[1_500_000])
    assert "DEFISIT" in defisit.content and defisit.artifact is None
    salah = panggil(alat.susun_anggaran, pemasukan=0, biaya_bulanan=[1])
    assert "tidak valid" in salah.content and salah.artifact is None


# ---------- Tabungan ----------

def test_grafik_setoran_tabungan_berakhir_di_target():
    pesan = panggil(alat.hitung_setoran_tabungan, target=6_000_000, bulan=10, saldo_awal=1_000_000)
    a = pesan.artifact
    assert a["jenis"] == "tabungan"
    assert a["titik"][0] == [0, 1_000_000]
    assert a["titik"][-1][0] == 10 and a["titik"][-1][1] >= 6_000_000
    assert a["setoran"] in angka_di_teks(pesan.content)


def test_grafik_lama_menabung_berakhir_di_target_pada_bulan_yang_disebut():
    pesan = panggil(alat.hitung_lama_menabung, target=3_000_000, setoran_per_bulan=400_000)
    a = pesan.artifact
    assert a["bulan"] == 8 and f"{a['bulan']} bulan" in pesan.content
    assert a["titik"][-1][0] == 8 and a["titik"][-1][1] >= 3_000_000
    assert all(sebelum[1] < sesudah[1] for sebelum, sesudah in zip(a["titik"], a["titik"][1:]))


def test_titik_tabungan_dibatasi_walau_bulannya_banyak():
    a = panggil(alat.hitung_lama_menabung, target=100_000_000, setoran_per_bulan=10_000).artifact
    assert len(a["titik"]) <= 125
    assert a["titik"][-1][1] >= 100_000_000


def test_tabungan_tanpa_grafik_kalau_sudah_tercapai_atau_tidak_valid():
    assert panggil(alat.hitung_setoran_tabungan, target=1_000, bulan=5, saldo_awal=2_000).artifact is None
    assert panggil(alat.hitung_setoran_tabungan, target=1_000, bulan=0).artifact is None
    assert panggil(alat.hitung_lama_menabung, target=1_000, setoran_per_bulan=0).artifact is None
    assert panggil(alat.hitung_lama_menabung, target=1_000, setoran_per_bulan=500, saldo_awal=1_000).artifact is None
    assert panggil(alat.hitung_setoran_tabungan, target=1_000, bulan=1).artifact is None  # hanya satu bulan


# ---------- Pinjaman ----------

def test_artifact_pinjol_harian_sama_dengan_teks():
    pesan = panggil(
        alat.hitung_pinjol_harian, pokok=1_000_000, bunga_persen_per_hari=0.3, hari=30, biaya_admin=50_000
    )
    a = pesan.artifact
    assert a["jenis"] == "pinjol_harian"
    for nilai in (a["pokok"], a["bunga"], a["biaya_admin"], a["total_bayar"]):
        assert nilai in angka_di_teks(pesan.content)
    assert a["pokok"] + a["bunga"] + a["biaya_admin"] == a["total_bayar"]
    assert a["titik"][0][0] == 0 and a["titik"][-1] == [30, a["total_bayar"]]


def test_pinjol_tanpa_biaya_atau_tidak_valid_tidak_menghasilkan_grafik():
    gratis = panggil(alat.hitung_pinjol_harian, pokok=1_000_000, bunga_persen_per_hari=0, hari=30)
    assert gratis.artifact is None
    salah = panggil(alat.hitung_pinjol_harian, pokok=0, bunga_persen_per_hari=0.3, hari=30)
    assert "tidak valid" in salah.content and salah.artifact is None


def test_artifact_cicilan_flat_sama_dengan_teks():
    pesan = panggil(alat.hitung_cicilan_flat, pokok=3_000_000, bunga_persen_per_bulan=2, bulan=6)
    a = pesan.artifact
    assert a["jenis"] == "cicilan_flat"
    for nilai in (a["pokok"], a["bunga"], a["total_bayar"], a["cicilan_per_bulan"]):
        assert nilai in angka_di_teks(pesan.content)
    assert a["pokok"] + a["bunga"] == a["total_bayar"]


def test_cicilan_tanpa_bunga_atau_tidak_valid_tidak_menghasilkan_grafik():
    assert panggil(alat.hitung_cicilan_flat, pokok=1_000_000, bunga_persen_per_bulan=0, bulan=6).artifact is None
    assert panggil(alat.hitung_cicilan_flat, pokok=1_000_000, bunga_persen_per_bulan=-1, bulan=6).artifact is None


# ---------- Bandingkan pinjaman ----------

def dua_pinjaman(**ubah):
    data = dict(
        nama_a="Pinjaman A", pokok_a=1_000_000, bunga_persen_a=0.3, satuan_bunga_a="hari", lama_a=30,
        biaya_admin_a=0,
        nama_b="Pinjaman B", pokok_b=1_000_000, bunga_persen_b=4, satuan_bunga_b="bulan", lama_b=1,
        biaya_admin_b=0,
    )
    return panggil(alat.bandingkan_pinjaman, **{**data, **ubah})


def test_bandingkan_pinjaman_menyebut_yang_biayanya_lebih_kecil():
    pesan = dua_pinjaman()
    a = pesan.artifact
    assert a["jenis"] == "bandingkan"
    biaya = {p["nama"]: p["total_biaya"] for p in a["pinjaman"]}
    assert biaya == {"Pinjaman A": 90_000, "Pinjaman B": 40_000}
    assert a["lebih_murah"] == "Pinjaman B" and a["selisih"] == 50_000
    for nilai in (90_000, 40_000, 50_000):
        assert nilai in angka_di_teks(pesan.content)


def test_bandingkan_pinjaman_biaya_admin_ikut_dihitung():
    a = dua_pinjaman(biaya_admin_b=100_000).artifact
    assert a["lebih_murah"] == "Pinjaman A"


def test_bandingkan_pinjaman_sama_besar_dan_tidak_menyarankan_penyedia():
    pesan = dua_pinjaman(bunga_persen_b=0.3, satuan_bunga_b="hari", lama_b=30)
    assert pesan.artifact["lebih_murah"] == "sama"
    assert "sarankan" not in pesan.content.lower() and "pilih " not in pesan.content.lower()


def test_bandingkan_pinjaman_pokok_berbeda_dibandingkan_per_pokok():
    pesan = dua_pinjaman(pokok_b=2_000_000, bunga_persen_b=3.5)  # B: 70.000 untuk 2 juta (3,5%) vs A 9%
    assert pesan.artifact["lebih_murah"] == "Pinjaman B"
    assert "per pokok" in pesan.content


def test_bandingkan_pinjaman_data_tidak_valid_tanpa_grafik():
    pesan = dua_pinjaman(pokok_a=0)
    assert "tidak valid" in pesan.content and pesan.artifact is None
    assert "tidak valid" in dua_pinjaman(satuan_bunga_a="tahun").content
