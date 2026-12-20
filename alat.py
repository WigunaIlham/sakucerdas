"""Kumpulan alat (tool) yang bisa dipanggil chatbot.

Semua angka dihitung di file ini, bukan oleh model AI.
Setiap alat mengembalikan teks supaya mudah dibaca oleh model.
"""

import csv
import math
import os
from urllib.parse import urlparse

import requests
from langchain_core.tools import tool

HARI_PER_BULAN = 30

# Dana darurat (bulan biaya wajib). Patokan OJK untuk mahasiswa: 1 sampai 3 bulan.
# Sumber lengkap: data/anggaran_dan_tabungan.md
BULAN_DARURAT_AWAL = 1
BULAN_DARURAT_MAHASISWA = 3
BULAN_DARURAT_BERISIKO = 6  # pemasukan tidak tetap atau punya tanggungan

# Batas dari SEOJK 19/SEOJK.06/2025. Sumber lengkap: data/pinjaman.md
BATAS_CICILAN_PERSEN = 30
BATAS_BIAYA_TENOR_PENDEK = 0.3  # persen per hari, tenor sampai 6 bulan
BATAS_BIAYA_TENOR_PANJANG = 0.2  # persen per hari, tenor lebih dari 6 bulan

FILE_PINJOL = os.path.join(os.path.dirname(__file__), "data", "pinjol_berizin.csv")
TANGGAL_DATA_PINJOL = "14 Agustus 2026"  # direktori OJK yang terbit 13 November 2026

SITUS_RESMI = ["ojk.go.id", "lps.go.id", "bi.go.id", "kemenkeu.go.id"]


def rupiah(angka):
    """Ubah 1500000 menjadi Rp1.500.000."""
    return f"Rp{angka:,.0f}".replace(",", ".")


# ---------- Anggaran ----------

@tool
def susun_anggaran(
    pemasukan: int,
    biaya_bulanan: list[int],
    biaya_harian: list[int] = [],
    cicilan: int = 0,
    pemasukan_tetap: bool = True,
    jumlah_tanggungan: int = 0,
    dana_darurat_terkumpul: int = 0,
    bulan_dana_darurat: int = 12,
) -> str:
    """Susun anggaran bulanan sesuai kondisi pengguna. Semua uang dalam rupiah.

    Args:
        pemasukan: total pemasukan per bulan.
        biaya_bulanan: daftar biaya wajib per bulan, misalnya kos dan kuota.
        biaya_harian: daftar biaya wajib per hari, misalnya makan. Jangan dikalikan sendiri.
        cicilan: total cicilan utang per bulan.
        pemasukan_tetap: False kalau pemasukan berubah-ubah tiap bulan.
        jumlah_tanggungan: jumlah orang yang dibiayai pengguna.
        dana_darurat_terkumpul: dana darurat yang sudah dimiliki.
        bulan_dana_darurat: berapa bulan target untuk mengumpulkan dana darurat.
    """
    angka = [*biaya_bulanan, *biaya_harian, cicilan, jumlah_tanggungan, dana_darurat_terkumpul]
    if pemasukan <= 0 or bulan_dana_darurat <= 0 or min(angka) < 0:
        return "Data tidak valid: pemasukan harus lebih dari 0 dan biaya tidak boleh negatif."

    biaya_wajib = sum(biaya_bulanan) + sum(biaya_harian) * HARI_PER_BULAN + cicilan
    sisa = pemasukan - biaya_wajib

    hasil = [
        f"Pemasukan: {rupiah(pemasukan)}",
        f"Total biaya wajib: {rupiah(biaya_wajib)}",
    ]

    persen_cicilan = cicilan / pemasukan * 100
    if persen_cicilan > BATAS_CICILAN_PERSEN:
        hasil.append(
            f"PERINGATAN: cicilan {persen_cicilan:.1f}% dari pemasukan, "
            f"di atas batas {BATAS_CICILAN_PERSEN}% (SEOJK 19/SEOJK.06/2025)."
        )

    if sisa < 0:
        hasil.append("Status: DEFISIT, biaya wajib lebih besar dari pemasukan.")
        hasil.append(f"Kekurangan per bulan: {rupiah(-sisa)}")
        return "\n".join(hasil)

    if pemasukan_tetap and jumlah_tanggungan == 0:
        jumlah_bulan = BULAN_DARURAT_MAHASISWA
    else:
        jumlah_bulan = BULAN_DARURAT_BERISIKO

    target_darurat = jumlah_bulan * biaya_wajib
    kekurangan_darurat = max(target_darurat - dana_darurat_terkumpul, 0)
    setoran_ideal = math.ceil(kekurangan_darurat / bulan_dana_darurat)
    setoran = min(setoran_ideal, sisa)

    hasil.append(f"Sisa setelah biaya wajib: {rupiah(sisa)}")
    if jumlah_bulan == BULAN_DARURAT_MAHASISWA:
        target_awal = BULAN_DARURAT_AWAL * biaya_wajib
        hasil.append(f"Target awal: {rupiah(target_awal)} ({BULAN_DARURAT_AWAL} bulan biaya wajib)")
    hasil.append(f"Target dana darurat: {rupiah(target_darurat)} ({jumlah_bulan} bulan biaya wajib)")
    hasil.append(f"Setoran dana darurat per bulan: {rupiah(setoran)}")
    if setoran < setoran_ideal:
        hasil.append(
            f"Catatan: sisa uang belum cukup untuk setoran ideal {rupiah(setoran_ideal)} per bulan."
        )
    hasil.append(f"Uang bebas: {rupiah(sisa - setoran)}")
    hasil.append("Acuan: patokan dana darurat OJK (mahasiswa 1-3 bulan, berisiko minimal 6 bulan)")
    return "\n".join(hasil)


# ---------- Tabungan ----------

@tool
def hitung_setoran_tabungan(target: int, bulan: int, saldo_awal: int = 0) -> str:
    """Hitung setoran per bulan supaya target tabungan tercapai dalam sejumlah bulan."""
    if target <= 0 or bulan <= 0 or saldo_awal < 0:
        return "Data tidak valid: target dan bulan harus lebih dari 0."

    kekurangan = target - saldo_awal
    if kekurangan <= 0:
        return f"Target {rupiah(target)} sudah tercapai dengan saldo {rupiah(saldo_awal)}."

    setoran = math.ceil(kekurangan / bulan)
    return (
        f"Kekurangan: {rupiah(kekurangan)}\n"
        f"Setoran per bulan: {rupiah(setoran)} selama {bulan} bulan"
    )


@tool
def hitung_lama_menabung(target: int, setoran_per_bulan: int, saldo_awal: int = 0) -> str:
    """Hitung berapa bulan sampai target tabungan tercapai dengan setoran tertentu."""
    if target <= 0 or setoran_per_bulan <= 0 or saldo_awal < 0:
        return "Data tidak valid: target dan setoran harus lebih dari 0."

    kekurangan = max(target - saldo_awal, 0)
    bulan = math.ceil(kekurangan / setoran_per_bulan)
    return f"Kekurangan: {rupiah(kekurangan)}\nLama menabung: {bulan} bulan"


# ---------- Pinjaman ----------

@tool
def hitung_pinjol_harian(
    pokok: int, bunga_persen_per_hari: float, hari: int, biaya_admin: int = 0
) -> str:
    """Hitung total biaya pinjaman online berbunga harian dan bandingkan dengan batas OJK.

    Bunga ditulis dalam persen, misalnya 0.3 untuk 0,3% per hari.
    """
    if pokok <= 0 or hari <= 0 or bunga_persen_per_hari < 0 or biaya_admin < 0:
        return "Data tidak valid: pokok dan hari harus lebih dari 0, bunga tidak boleh negatif."

    bunga = round(pokok * bunga_persen_per_hari / 100 * hari)
    total_biaya = bunga + biaya_admin
    biaya_persen_per_hari = round(total_biaya / pokok / hari * 100, 3)

    if hari <= 6 * HARI_PER_BULAN:
        batas = BATAS_BIAYA_TENOR_PENDEK
    else:
        batas = BATAS_BIAYA_TENOR_PANJANG
    status = "MELEBIHI" if biaya_persen_per_hari > batas else "masih dalam"

    return (
        f"Pokok: {rupiah(pokok)}\n"
        f"Total bunga: {rupiah(bunga)}\n"
        f"Biaya admin: {rupiah(biaya_admin)}\n"
        f"Total yang harus dibayar: {rupiah(pokok + total_biaya)}\n"
        f"Bunga dan biaya per hari: {biaya_persen_per_hari}%, "
        f"{status} batas OJK {batas}% per hari untuk pinjaman konsumtif"
    )


@tool
def hitung_cicilan_flat(pokok: int, bunga_persen_per_bulan: float, bulan: int) -> str:
    """Hitung cicilan bulanan dengan bunga flat, misalnya paylater atau cicilan barang.

    Bunga ditulis dalam persen, misalnya 2 untuk 2% per bulan.
    """
    if pokok <= 0 or bulan <= 0 or bunga_persen_per_bulan < 0:
        return "Data tidak valid: pokok dan bulan harus lebih dari 0, bunga tidak boleh negatif."

    bunga = round(pokok * bunga_persen_per_bulan / 100 * bulan)
    total = pokok + bunga
    return (
        f"Pokok: {rupiah(pokok)}\n"
        f"Total bunga: {rupiah(bunga)}\n"
        f"Total yang harus dibayar: {rupiah(total)}\n"
        f"Cicilan per bulan: {rupiah(math.ceil(total / bulan))} selama {bulan} bulan"
    )


# ---------- Cek izin pinjol ----------

def baca_daftar_pinjol():
    """Baca daftar penyelenggara pinjaman daring berizin OJK."""
    with open(FILE_PINJOL, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def sederhanakan(nama):
    """Samakan penulisan nama: huruf kecil, hanya huruf dan angka."""
    return "".join(huruf for huruf in nama.lower() if huruf.isalnum())


@tool
def cek_izin_pinjol(nama: str) -> str:
    """Cek apakah sebuah aplikasi pinjaman online ada di daftar berizin OJK."""
    dicari = sederhanakan(nama)
    if not dicari:
        return "Data tidak valid: nama pinjol belum diisi."

    for pinjol in baca_daftar_pinjol():
        if dicari in (sederhanakan(pinjol["platform"]), sederhanakan(pinjol["perusahaan"])):
            hasil = (
                f"TERCATAT: {pinjol['platform']} ({pinjol['perusahaan']}) ada di direktori OJK "
                f"per {TANGGAL_DATA_PINJOL}. Pastikan nama perusahaan di aplikasi sama persis, "
                "dan cek status terbaru ke OJK 157."
            )
            if pinjol["catatan"]:
                hasil += f"\nPERHATIAN: {pinjol['catatan']}"
            return hasil
    return (
        f"TIDAK DITEMUKAN: '{nama}' tidak ada di direktori OJK per {TANGGAL_DATA_PINJOL}. "
        "Jangan pinjam dulu sebelum mengecek ke OJK lewat telepon 157 "
        "atau WhatsApp 081157157157."
    )


# ---------- Cari web ----------

def situs_resmi(link):
    """True kalau link berasal dari situs resmi pemerintah yang diizinkan."""
    alamat = urlparse(link).hostname or ""
    return any(alamat == situs or alamat.endswith("." + situs) for situs in SITUS_RESMI)


@tool
def cari_web_resmi(kata_kunci: str) -> str:
    """Cari informasi terbaru di situs resmi OJK, LPS, BI, dan Kemenkeu.

    Pakai hanya kalau cari_dokumen tidak punya jawabannya.
    Jangan masukkan data pribadi pengguna ke kata kunci.
    """
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        return "Pencarian web tidak tersedia karena SERPAPI_API_KEY belum diisi."

    filter_situs = " OR ".join(f"site:{situs}" for situs in SITUS_RESMI)
    parameter = {"q": f"{kata_kunci} ({filter_situs})", "hl": "id", "gl": "id", "api_key": api_key}
    try:
        respons = requests.get("https://serpapi.com/search.json", params=parameter, timeout=15)
        respons.raise_for_status()
        data = respons.json()
    except (requests.RequestException, ValueError):
        return "Pencarian web gagal. Sarankan pengguna membuka situs resminya langsung."

    hasil = []
    for item in data.get("organic_results", []):
        if situs_resmi(item["link"]):
            hasil.append(f"## {item['title']}\n{item.get('snippet', '')}\n{item['link']}")
    return "\n\n".join(hasil[:3]) or "Tidak ada hasil dari situs resmi."
