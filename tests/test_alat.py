"""Tes untuk alat hitung dan cek pinjol. Jalankan: python -m pytest"""

import alat


# ---------- Anggaran ----------

def test_anggaran_cukup_mengisi_dana_darurat_lalu_menyisakan_uang_bebas():
    hasil = alat.susun_anggaran.invoke({
        "pemasukan": 2_000_000,
        "biaya_bulanan": [600_000, 100_000],
        "biaya_harian": [20_000],
        "cicilan": 0,
        "pemasukan_tetap": True,
        "jumlah_tanggungan": 0,
    })
    # Wajib: 600.000 + 100.000 + (20.000 x 30) = 1.300.000
    assert "Total biaya wajib: Rp1.300.000" in hasil
    # Dana darurat: 3 x 1.300.000 = 3.900.000, dicicil 12 bulan
    assert "Target dana darurat: Rp3.900.000 (3 bulan biaya wajib)" in hasil
    assert "Setoran dana darurat per bulan: Rp325.000" in hasil
    assert "Uang bebas: Rp375.000" in hasil


def test_pemasukan_tidak_tetap_butuh_dana_darurat_6_bulan():
    hasil = alat.susun_anggaran.invoke({
        "pemasukan": 2_000_000, "biaya_bulanan": [1_000_000], "pemasukan_tetap": False,
    })
    assert "Rp6.000.000 (6 bulan biaya wajib)" in hasil


def test_punya_tanggungan_butuh_dana_darurat_6_bulan():
    hasil = alat.susun_anggaran.invoke({
        "pemasukan": 2_000_000, "biaya_bulanan": [1_000_000], "jumlah_tanggungan": 1,
    })
    assert "Rp6.000.000 (6 bulan biaya wajib)" in hasil


def test_dana_darurat_yang_sudah_terkumpul_mengurangi_setoran():
    hasil = alat.susun_anggaran.invoke({
        "pemasukan": 2_000_000, "biaya_bulanan": [1_000_000],
        "dana_darurat_terkumpul": 3_000_000,
    })
    assert "Setoran dana darurat per bulan: Rp0" in hasil
    assert "Uang bebas: Rp1.000.000" in hasil


def test_setoran_dana_darurat_tidak_melebihi_sisa_uang():
    hasil = alat.susun_anggaran.invoke({
        "pemasukan": 1_100_000, "biaya_bulanan": [1_000_000],
    })
    assert "Setoran dana darurat per bulan: Rp100.000" in hasil
    assert "Uang bebas: Rp0" in hasil
    assert "belum cukup" in hasil


def test_anggaran_defisit():
    hasil = alat.susun_anggaran.invoke({
        "pemasukan": 1_000_000, "biaya_bulanan": [1_200_000],
    })
    assert "DEFISIT" in hasil
    assert "Kekurangan per bulan: Rp200.000" in hasil


def test_cicilan_lebih_dari_30_persen_diberi_peringatan():
    data = {"pemasukan": 1_000_000, "biaya_bulanan": [400_000]}
    assert "PERINGATAN" in alat.susun_anggaran.invoke({**data, "cicilan": 310_000})
    assert "PERINGATAN" not in alat.susun_anggaran.invoke({**data, "cicilan": 300_000})


def test_anggaran_menolak_angka_tidak_masuk_akal():
    assert "tidak valid" in alat.susun_anggaran.invoke({"pemasukan": 0, "biaya_bulanan": [1]})
    assert "tidak valid" in alat.susun_anggaran.invoke({"pemasukan": 10, "biaya_bulanan": [-1]})


# ---------- Tabungan ----------

def test_setoran_dibulatkan_ke_atas_agar_target_tercapai():
    hasil = alat.hitung_setoran_tabungan.invoke({"target": 10_000_000, "bulan": 3})
    assert "Rp3.333.334" in hasil


def test_setoran_dikurangi_saldo_awal():
    hasil = alat.hitung_setoran_tabungan.invoke(
        {"target": 10_000_000, "bulan": 4, "saldo_awal": 1_000_000}
    )
    assert "Rp2.250.000" in hasil


def test_target_tabungan_sudah_tercapai():
    hasil = alat.hitung_setoran_tabungan.invoke(
        {"target": 1_000_000, "bulan": 4, "saldo_awal": 1_500_000}
    )
    assert "sudah tercapai" in hasil


def test_lama_menabung_dibulatkan_ke_atas():
    hasil = alat.hitung_lama_menabung.invoke(
        {"target": 10_000_000, "setoran_per_bulan": 3_000_000}
    )
    assert "4 bulan" in hasil


def test_tabungan_menolak_nol():
    assert "tidak valid" in alat.hitung_setoran_tabungan.invoke({"target": 1_000, "bulan": 0})
    assert "tidak valid" in alat.hitung_lama_menabung.invoke(
        {"target": 1_000, "setoran_per_bulan": 0}
    )


# ---------- Pinjaman ----------

def test_pinjol_harian_dalam_batas_ojk():
    hasil = alat.hitung_pinjol_harian.invoke(
        {"pokok": 1_000_000, "bunga_persen_per_hari": 0.3, "hari": 30}
    )
    assert "Total bunga: Rp90.000" in hasil
    assert "Total yang harus dibayar: Rp1.090.000" in hasil
    assert "MELEBIHI" not in hasil


def test_biaya_admin_ikut_dihitung_terhadap_batas_ojk():
    hasil = alat.hitung_pinjol_harian.invoke({
        "pokok": 1_000_000, "bunga_persen_per_hari": 0.3, "hari": 30, "biaya_admin": 50_000,
    })
    assert "Total yang harus dibayar: Rp1.140.000" in hasil
    assert "MELEBIHI" in hasil


def test_batas_ojk_lebih_rendah_untuk_tenor_di_atas_6_bulan():
    data = {"pokok": 1_000_000, "bunga_persen_per_hari": 0.25}
    assert "MELEBIHI" not in alat.hitung_pinjol_harian.invoke({**data, "hari": 180})
    assert "MELEBIHI" in alat.hitung_pinjol_harian.invoke({**data, "hari": 210})


def test_cicilan_bunga_flat():
    hasil = alat.hitung_cicilan_flat.invoke(
        {"pokok": 3_000_000, "bunga_persen_per_bulan": 2, "bulan": 6}
    )
    assert "Total bunga: Rp360.000" in hasil
    assert "Cicilan per bulan: Rp560.000" in hasil


def test_pinjaman_menolak_nilai_negatif():
    assert "tidak valid" in alat.hitung_pinjol_harian.invoke(
        {"pokok": -1, "bunga_persen_per_hari": 0.1, "hari": 30}
    )
    assert "tidak valid" in alat.hitung_cicilan_flat.invoke(
        {"pokok": 1, "bunga_persen_per_bulan": -2, "bulan": 6}
    )


# ---------- Cek pinjol ----------

def test_daftar_pinjol_berisi_94_penyelenggara():
    assert len(alat.baca_daftar_pinjol()) == 94


def test_pinjol_berizin_ditemukan_tanpa_peduli_huruf_besar_dan_spasi():
    assert "TERCATAT" in alat.cek_izin_pinjol.invoke({"nama": "kredit PINTAR"})
    assert "TERCATAT" in alat.cek_izin_pinjol.invoke({"nama": "Ada Kami"})


def test_pinjol_dicari_juga_dari_nama_perusahaan():
    assert "TERCATAT" in alat.cek_izin_pinjol.invoke({"nama": "PT Pembiayaan Digital Indonesia"})


def test_nama_mirip_tidak_dianggap_berizin():
    hasil = alat.cek_izin_pinjol.invoke({"nama": "Kredit Pintar Cepat"})
    assert "TIDAK DITEMUKAN" in hasil
    assert "157" in hasil


def test_nama_kosong_ditolak():
    assert "tidak valid" in alat.cek_izin_pinjol.invoke({"nama": "  "})


# ---------- Cari web ----------

def test_cari_web_tanpa_api_key_memberi_pesan(monkeypatch):
    monkeypatch.delenv("SERPAPI_API_KEY", raising=False)
    assert "tidak tersedia" in alat.cari_web_resmi.invoke({"kata_kunci": "BI rate"})


class ResponsPalsu:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


def test_cari_web_hanya_menampilkan_situs_resmi(monkeypatch):
    monkeypatch.setenv("SERPAPI_API_KEY", "palsu")
    data = {"organic_results": [
        {"title": "BI Rate", "link": "https://www.bi.go.id/id/rate", "snippet": "Suku bunga"},
        {"title": "Palsu", "link": "https://bi.go.id.penipu.com", "snippet": "Klik"},
    ]}
    monkeypatch.setattr(alat.requests, "get", lambda *a, **k: ResponsPalsu(data))
    hasil = alat.cari_web_resmi.invoke({"kata_kunci": "BI rate"})
    assert "## BI Rate" in hasil
    assert "\nhttps://www.bi.go.id/id/rate" in hasil
    assert "penipu" not in hasil


def test_cari_web_gagal_tidak_membuat_program_berhenti(monkeypatch):
    monkeypatch.setenv("SERPAPI_API_KEY", "rahasia123")

    def gagal(*args, **kwargs):
        raise alat.requests.ConnectionError("https://serpapi.com?api_key=rahasia123")

    monkeypatch.setattr(alat.requests, "get", gagal)
    hasil = alat.cari_web_resmi.invoke({"kata_kunci": "BI rate"})
    assert "gagal" in hasil
    assert "rahasia123" not in hasil


# ---------- Data terbaru ----------

def test_hasil_cek_pinjol_memakai_direktori_agustus_2026():
    assert "14 Agustus 2026" in alat.cek_izin_pinjol.invoke({"nama": "AdaKami"})


def test_pinjol_yang_berhenti_beroperasi_diberi_catatan():
    hasil = alat.cek_izin_pinjol.invoke({"nama": "Pinjam Modal"})
    assert "PERHATIAN" in hasil
    assert "menghentikan" in hasil
    assert "PERHATIAN" not in alat.cek_izin_pinjol.invoke({"nama": "AdaKami"})


def test_anggaran_mahasiswa_menampilkan_target_awal_1_bulan_dan_acuan():
    hasil = alat.susun_anggaran.invoke({"pemasukan": 2_000_000, "biaya_bulanan": [1_000_000]})
    assert "Target awal: Rp1.000.000 (1 bulan biaya wajib)" in hasil
    assert "Acuan:" in hasil


def test_peringatan_cicilan_menyebut_aturannya():
    hasil = alat.susun_anggaran.invoke(
        {"pemasukan": 1_000_000, "biaya_bulanan": [100_000], "cicilan": 400_000}
    )
    assert "SEOJK 19/SEOJK.06/2025" in hasil
