"""Tes kualitas knowledge base di folder data/. Tidak memakai internet atau API."""

import re
from urllib.parse import urlparse

import pytest

import dokumen

POTONGAN = dokumen.baca_dokumen()
TOPIK_BARU = [
    "Inflasi dan dampaknya ke tabungan", "Bunga majemuk", "Deposito dan bedanya dengan tabungan",
    "SLIK OJK dan riwayat kredit", "Akibat telat bayar pinjaman",
    "Strategi melunasi utang dan menghindari jeratan utang",
    "Penipuan digital: phishing, OTP, dan modus menyamar", "Keamanan saldo e-wallet dan penjaminan LPS",
    "Mengatur uang supaya cukup sampai akhir bulan", "Bantuan biaya kuliah: KIP Kuliah dan LPDP",
]
DOMAIN_RESMI = (
    "ojk.go.id", "bi.go.id", "lps.go.id", "kemdiktisaintek.go.id", "kemenkeu.go.id",
)
# Berita yang mengutip lembaga resmi. Boleh, tapi harus disebut sebagai kutipan di teks topiknya.
DOMAIN_KUTIPAN = ("finance.detik.com",)


def kata_isi(potongan):
    """Jumlah kata isi topik, tanpa judul, baris Sumber, dan tautan."""
    isi = [
        baris for baris in potongan.page_content.splitlines()
        if baris.strip() and not baris.startswith(("## ", "Sumber:", "https://"))
    ]
    return len(" ".join(isi).split())


def tautan(potongan):
    return re.findall(r"^https://\S+", potongan.page_content, flags=re.M)


def per_judul():
    return {p.metadata["topik"]: p for p in POTONGAN}


def test_ada_32_topik_dengan_judul_unik():
    judul = [p.metadata["topik"] for p in POTONGAN]
    assert len(judul) == len(set(judul))
    assert len(judul) >= 32


def test_sepuluh_topik_baru_ada_dan_panjangnya_60_sampai_150_kata():
    topik = per_judul()
    for judul in TOPIK_BARU:
        assert judul in topik, judul
        assert 60 <= kata_isi(topik[judul]) <= 150, (judul, kata_isi(topik[judul]))


def test_semua_topik_ringkas_dan_punya_sumber_dengan_tautan():
    for p in POTONGAN:
        judul = p.metadata["topik"]
        assert kata_isi(p) <= 150, (judul, kata_isi(p))
        assert "Sumber:" in p.page_content, judul
        assert tautan(p), judul


def test_tidak_ada_tautan_sikapi_lama_yang_sudah_mati():
    """Situs Sikapi Uangmu didesain ulang. Alamat FrontEnd/CMS/... lama menampilkan Not Found."""
    for p in POTONGAN:
        for link in tautan(p):
            assert "FrontEnd/CMS" not in link, (p.metadata["topik"], link)


def test_semua_tautan_dari_lembaga_resmi_atau_kutipan_yang_disebut():
    for p in POTONGAN:
        for link in tautan(p):
            host = urlparse(link).hostname
            if host.endswith(DOMAIN_RESMI):
                continue
            assert host.endswith(DOMAIN_KUTIPAN), (p.metadata["topik"], link)
            assert "mengutip" in p.page_content.lower() or "dikutip" in p.page_content.lower() \
                or "detikfinance" in p.page_content.lower(), (p.metadata["topik"], link)


def test_contoh_bunga_majemuk_dihitung_benar():
    majemuk = round(1_000_000 * 1.06 ** 3)
    sederhana = round(1_000_000 * (1 + 0.06 * 3))
    isi = per_judul()["Bunga majemuk"].page_content
    assert majemuk == 1_191_016 and sederhana == 1_180_000
    assert "Rp1.191.016" in isi and "Rp1.180.000" in isi


def test_angka_yang_bisa_berubah_ditulis_bersama_tanggalnya():
    topik = per_judul()
    assert "1 Desember 2026 sampai 31 Januari 2027" in topik["Tingkat Bunga Penjaminan LPS"].page_content
    assert "30 November 2026" in topik["Inflasi dan dampaknya ke tabungan"].page_content
    assert "27 Juli 2025" in topik["Berapa jumlah dana darurat yang ideal"].page_content


@pytest.mark.parametrize("judul, tidak_boleh", [
    ("Cara menyusun anggaran bulanan", "10% sosial"),   # contoh 10/20/30/40 belum punya sumber hidup
    ("Akibat telat bayar pinjaman", "pasti"),
])
def test_klaim_tanpa_sumber_tidak_ada(judul, tidak_boleh):
    assert tidak_boleh not in per_judul()[judul].page_content
