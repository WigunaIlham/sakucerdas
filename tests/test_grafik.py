"""Tes spesifikasi grafik. Grafik dibuat dari artifact alat, tanpa model AI."""

import json

import pytest

import alat
import grafik
from test_grafik_data import dua_pinjaman, panggil

ANGGARAN = {
    "jenis": "anggaran", "pemasukan": 1_500_000, "biaya_wajib": 800_000,
    "setoran_darurat": 0, "uang_bebas": 700_000,
}


def semua_jenis_mark(spec):
    lapisan = spec.get("layer", [spec])
    return {(l["mark"]["type"] if isinstance(l["mark"], dict) else l["mark"]) for l in lapisan}


def artifact_contoh():
    """Satu artifact asli untuk setiap jenis, dari alat yang sebenarnya."""
    return {
        "anggaran": panggil(alat.susun_anggaran, pemasukan=2_000_000, biaya_bulanan=[700_000],
                            biaya_harian=[25_000]).artifact,
        "tabungan": panggil(alat.hitung_setoran_tabungan, target=6_000_000, bulan=10,
                            saldo_awal=1_000_000).artifact,
        "pinjol_harian": panggil(alat.hitung_pinjol_harian, pokok=1_000_000,
                                 bunga_persen_per_hari=0.3, hari=30, biaya_admin=50_000).artifact,
        "cicilan_flat": panggil(alat.hitung_cicilan_flat, pokok=3_000_000,
                                bunga_persen_per_bulan=2, bulan=6).artifact,
        "bandingkan": dua_pinjaman().artifact,
    }


def test_judul_anggaran_berisi_kesimpulan_dari_angka():
    [g] = grafik.buat_grafik(ANGGARAN)
    assert g["judul"] == "Sisa Rp700.000 setelah biaya wajib"


def test_judul_anggaran_menyebut_dana_darurat_kalau_ada():
    [g] = grafik.buat_grafik({**ANGGARAN, "setoran_darurat": 100_000, "uang_bebas": 600_000})
    assert g["judul"] == "Sisa Rp600.000 setelah biaya wajib dan dana darurat"


def test_judul_anggaran_kalau_seluruh_sisa_masuk_dana_darurat():
    [g] = grafik.buat_grafik({**ANGGARAN, "setoran_darurat": 700_000, "uang_bebas": 0})
    assert g["judul"] == "Sisa Rp700.000 seluruhnya untuk dana darurat"


def test_batang_anggaran_mulai_dari_nol_dan_setiap_warna_punya_label_teks():
    [g] = grafik.buat_grafik({**ANGGARAN, "setoran_darurat": 100_000, "uang_bebas": 600_000})
    spec = g["spec"]
    assert spec["encoding"]["x"]["scale"]["zero"] is True
    label = spec["encoding"]["color"]["scale"]["domain"]
    assert label == ["Biaya wajib · Rp800.000", "Dana darurat · Rp100.000", "Uang bebas · Rp600.000"]
    assert spec["encoding"]["color"]["legend"] is not None
    assert len(spec["encoding"]["color"]["scale"]["range"]) == len(label)


def test_bagian_bernilai_nol_tidak_digambar():
    [g] = grafik.buat_grafik(ANGGARAN)
    assert [b["bagian"] for b in g["spec"]["data"]["values"]] == [
        "Biaya wajib · Rp800.000", "Uang bebas · Rp700.000"]


def test_grafik_tabungan_punya_garis_target_dan_berakhir_di_target():
    artifact = panggil(alat.hitung_setoran_tabungan, target=6_000_000, bulan=10,
                       saldo_awal=1_000_000).artifact
    [g] = grafik.buat_grafik(artifact)
    assert g["judul"] == "Target Rp6.000.000 tercapai dalam 10 bulan"
    jenis = semua_jenis_mark(g["spec"])
    assert {"line", "rule"} <= jenis
    garis = g["spec"]["layer"][0]["data"]["values"]
    assert garis[-1]["bulan"] == 10 and garis[-1]["saldo"] >= 6_000_000
    assert g["spec"]["layer"][0]["encoding"]["y"]["scale"]["zero"] is True


def test_grafik_pinjol_harian_dua_grafik_batang_lalu_garis():
    artifact = panggil(alat.hitung_pinjol_harian, pokok=1_000_000, bunga_persen_per_hari=0.3,
                       hari=30).artifact
    batang, garis = grafik.buat_grafik(artifact)
    assert batang["judul"] == "Biaya pinjaman Rp90.000 untuk pinjam Rp1.000.000"
    assert "bar" in semua_jenis_mark(batang["spec"])
    assert garis["judul"] == "Utang membesar dari Rp1.000.000 jadi Rp1.090.000 dalam 30 hari"
    assert "line" in semua_jenis_mark(garis["spec"])
    assert garis["spec"]["layer"][0]["data"]["values"][-1]["utang"] == 1_090_000


def test_grafik_cicilan_flat_menyebut_harga_tambahan():
    artifact = panggil(alat.hitung_cicilan_flat, pokok=3_000_000, bunga_persen_per_bulan=2,
                       bulan=6).artifact
    [g] = grafik.buat_grafik(artifact)
    assert g["judul"] == "Mencicil menambah Rp360.000 (12,0% dari pokok)"
    assert g["spec"]["encoding"]["x"]["scale"]["zero"] is True


def test_grafik_bandingkan_menyebut_yang_lebih_murah():
    [g] = grafik.buat_grafik(dua_pinjaman().artifact)
    assert g["judul"] == "Pinjaman B lebih murah Rp50.000"
    nama = {b["pinjaman"] for b in g["spec"]["layer"][0]["data"]["values"]}
    assert nama == {"Pinjaman A", "Pinjaman B"}
    assert g["spec"]["layer"][0]["encoding"]["y"]["scale"]["zero"] is True


def test_grafik_bandingkan_pokok_berbeda_memakai_persen():
    [g] = grafik.buat_grafik(dua_pinjaman(pokok_b=2_000_000, bunga_persen_b=3.5).artifact)
    assert g["judul"] == "Pinjaman B lebih murah per pokok (3,5% dibanding 9,0%)"


def test_grafik_bandingkan_sama_besar_dan_tanpa_biaya():
    [g] = grafik.buat_grafik(dua_pinjaman(bunga_persen_b=0.3, satuan_bunga_b="hari", lama_b=30).artifact)
    assert g["judul"] == "Total biaya kedua pinjaman sama besar"
    nol = dua_pinjaman(bunga_persen_a=0, bunga_persen_b=0).artifact
    assert grafik.buat_grafik(nol) == []


@pytest.mark.parametrize("rusak", [
    None, {}, [], "teks", {"jenis": "tidak_dikenal"},
    {"jenis": "anggaran"}, {"jenis": "tabungan", "titik": "bukan daftar"},
    {"jenis": "bandingkan", "pinjaman": []},
])
def test_artifact_kosong_atau_rusak_tidak_menghasilkan_grafik_dan_tidak_error(rusak):
    assert grafik.buat_grafik(rusak) == []


@pytest.mark.parametrize("jenis", ["anggaran", "tabungan", "pinjol_harian", "cicilan_flat", "bandingkan"])
def test_aturan_semua_grafik(jenis):
    for g in grafik.buat_grafik(artifact_contoh()[jenis]):
        teks = json.dumps(g["spec"])
        assert not {"arc", "theta"} & set(semua_jenis_mark(g["spec"]))  # tanpa pie
        assert "3d" not in teks.lower()
        assert g["spec"]["data"]["values"] if "data" in g["spec"] else True
        assert g["alt"] and g["judul"]
        assert "Rp" in teks  # sumbu atau label memakai format rupiah
        json.dumps(g)  # harus bisa disimpan sebagai JSON


def test_label_nilai_memakai_teks_terang_di_mode_gelap():
    [g] = grafik.buat_grafik(dua_pinjaman().artifact)
    terang = json.dumps(grafik.sesuaikan_tema(g["spec"], gelap=False))
    gelap = json.dumps(grafik.sesuaikan_tema(g["spec"], gelap=True))
    assert grafik.TEKS_LATAR_TERANG in terang and grafik.TEKS_LATAR_GELAP not in terang
    assert grafik.TEKS_LATAR_TERANG not in gelap and grafik.TEKS_LATAR_GELAP in gelap
    assert "Rp" in gelap  # isi lain tidak berubah
