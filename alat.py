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


# ---------- Grafik ----------
# Alat mengembalikan dua hal: teks untuk model, dan artifact (dictionary angka) untuk grafik.
# Keduanya dibuat dari angka yang sama, jadi grafik tidak mungkin berbeda dari teks.
# Artifact None berarti tidak ada grafik: data tidak valid, atau tidak ada yang layak digambar.

MAKS_TITIK_GRAFIK = 120


def titik_per_langkah(lama, hitung_nilai):
    """Daftar [langkah, nilai] dari 0 sampai lama. Dijarangkan supaya tidak lebih dari ~120 titik."""
    lompat = math.ceil(lama / MAKS_TITIK_GRAFIK)
    langkah = sorted({*range(0, lama, lompat), lama})
    return [[n, hitung_nilai(n)] for n in langkah]


def persen(angka):
    """Ubah 9.0 menjadi 9,0%."""
    return f"{angka:.1f}%".replace(".", ",")


# ---------- Anggaran ----------

@tool(response_format="content_and_artifact")
def susun_anggaran(
    pemasukan: int,
    biaya_bulanan: list[int],
    biaya_harian: list[int] = [],
    cicilan: int = 0,
    pemasukan_tetap: bool = True,
    jumlah_tanggungan: int = 0,
    dana_darurat_terkumpul: int = 0,
    bulan_dana_darurat: int = 12,
) -> tuple[str, dict | None]:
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
        return "Data tidak valid: pemasukan harus lebih dari 0 dan biaya tidak boleh negatif.", None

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
        return "\n".join(hasil), None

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

    artifact = {
        "jenis": "anggaran",
        "pemasukan": pemasukan,
        "biaya_wajib": biaya_wajib,
        "setoran_darurat": setoran,
        "uang_bebas": sisa - setoran,
    }
    bagian = [artifact[k] for k in ("biaya_wajib", "setoran_darurat", "uang_bebas") if artifact[k] > 0]
    return "\n".join(hasil), artifact if len(bagian) >= 2 else None


# ---------- Tabungan ----------

def artifact_tabungan(target, saldo_awal, setoran, bulan):
    """Saldo dari bulan ke bulan sampai target. Tidak ada grafik kalau hanya satu bulan."""
    if bulan < 2:
        return None
    return {
        "jenis": "tabungan",
        "target": target,
        "saldo_awal": saldo_awal,
        "setoran": setoran,
        "bulan": bulan,
        "titik": titik_per_langkah(bulan, lambda n: saldo_awal + setoran * n),
    }


@tool(response_format="content_and_artifact")
def hitung_setoran_tabungan(target: int, bulan: int, saldo_awal: int = 0) -> tuple[str, dict | None]:
    """Hitung setoran per bulan supaya target tabungan tercapai dalam sejumlah bulan."""
    if target <= 0 or bulan <= 0 or saldo_awal < 0:
        return "Data tidak valid: target dan bulan harus lebih dari 0.", None

    kekurangan = target - saldo_awal
    if kekurangan <= 0:
        return f"Target {rupiah(target)} sudah tercapai dengan saldo {rupiah(saldo_awal)}.", None

    setoran = math.ceil(kekurangan / bulan)
    teks = (
        f"Kekurangan: {rupiah(kekurangan)}\n"
        f"Setoran per bulan: {rupiah(setoran)} selama {bulan} bulan"
    )
    return teks, artifact_tabungan(target, saldo_awal, setoran, bulan)


@tool(response_format="content_and_artifact")
def hitung_lama_menabung(
    target: int, setoran_per_bulan: int, saldo_awal: int = 0
) -> tuple[str, dict | None]:
    """Hitung berapa bulan sampai target tabungan tercapai dengan setoran tertentu."""
    if target <= 0 or setoran_per_bulan <= 0 or saldo_awal < 0:
        return "Data tidak valid: target dan setoran harus lebih dari 0.", None

    kekurangan = max(target - saldo_awal, 0)
    bulan = math.ceil(kekurangan / setoran_per_bulan)
    teks = f"Kekurangan: {rupiah(kekurangan)}\nLama menabung: {bulan} bulan"
    return teks, artifact_tabungan(target, saldo_awal, setoran_per_bulan, bulan)


# ---------- Pinjaman ----------

@tool(response_format="content_and_artifact")
def hitung_pinjol_harian(
    pokok: int, bunga_persen_per_hari: float, hari: int, biaya_admin: int = 0
) -> tuple[str, dict | None]:
    """Hitung total biaya pinjaman online berbunga harian dan bandingkan dengan batas OJK.

    Bunga ditulis dalam persen, misalnya 0.3 untuk 0,3% per hari.
    """
    if pokok <= 0 or hari <= 0 or bunga_persen_per_hari < 0 or biaya_admin < 0:
        return "Data tidak valid: pokok dan hari harus lebih dari 0, bunga tidak boleh negatif.", None

    bunga = round(pokok * bunga_persen_per_hari / 100 * hari)
    total_biaya = bunga + biaya_admin
    biaya_persen_per_hari = round(total_biaya / pokok / hari * 100, 3)

    if hari <= 6 * HARI_PER_BULAN:
        batas = BATAS_BIAYA_TENOR_PENDEK
    else:
        batas = BATAS_BIAYA_TENOR_PANJANG
    melebihi = biaya_persen_per_hari > batas
    status = "MELEBIHI" if melebihi else "masih dalam"

    teks = (
        f"Pokok: {rupiah(pokok)}\n"
        f"Total bunga: {rupiah(bunga)}\n"
        f"Biaya admin: {rupiah(biaya_admin)}\n"
        f"Total yang harus dibayar: {rupiah(pokok + total_biaya)}\n"
        f"Bunga dan biaya per hari: {biaya_persen_per_hari}%, "
        f"{status} batas OJK {batas}% per hari untuk pinjaman konsumtif"
    )
    if total_biaya == 0:
        return teks, None

    # Biaya admin dibayar di awal, bunga bertambah setiap hari.
    def utang_pada(hari_ke):
        return pokok + biaya_admin + round(pokok * bunga_persen_per_hari / 100 * hari_ke)

    artifact = {
        "jenis": "pinjol_harian",
        "pokok": pokok,
        "bunga": bunga,
        "biaya_admin": biaya_admin,
        "total_bayar": pokok + total_biaya,
        "hari": hari,
        "biaya_persen_per_hari": biaya_persen_per_hari,
        "batas_persen_per_hari": batas,
        "melebihi_batas": melebihi,
        "titik": titik_per_langkah(hari, utang_pada),
    }
    return teks, artifact


@tool(response_format="content_and_artifact")
def hitung_cicilan_flat(
    pokok: int, bunga_persen_per_bulan: float, bulan: int
) -> tuple[str, dict | None]:
    """Hitung cicilan bulanan dengan bunga flat, misalnya paylater atau cicilan barang.

    Bunga ditulis dalam persen, misalnya 2 untuk 2% per bulan.
    """
    if pokok <= 0 or bulan <= 0 or bunga_persen_per_bulan < 0:
        return "Data tidak valid: pokok dan bulan harus lebih dari 0, bunga tidak boleh negatif.", None

    bunga = round(pokok * bunga_persen_per_bulan / 100 * bulan)
    total = pokok + bunga
    cicilan = math.ceil(total / bulan)
    teks = (
        f"Pokok: {rupiah(pokok)}\n"
        f"Total bunga: {rupiah(bunga)}\n"
        f"Total yang harus dibayar: {rupiah(total)}\n"
        f"Cicilan per bulan: {rupiah(cicilan)} selama {bulan} bulan"
    )
    if bunga == 0:
        return teks, None

    bunga_dari_pokok = round(bunga / pokok * 100, 1)
    teks += f"\nBunga setara {persen(bunga_dari_pokok)} dari pokok"
    artifact = {
        "jenis": "cicilan_flat",
        "pokok": pokok,
        "bunga": bunga,
        "total_bayar": total,
        "cicilan_per_bulan": cicilan,
        "bulan": bulan,
        "bunga_persen_dari_pokok": bunga_dari_pokok,
    }
    return teks, artifact


# ---------- Bandingkan pinjaman ----------

def hitung_satu_pinjaman(nama, pokok, bunga_persen, satuan_bunga, lama, biaya_admin):
    """Biaya satu pinjaman berbunga flat. None kalau datanya tidak valid."""
    tidak_valid = pokok <= 0 or lama <= 0 or bunga_persen < 0 or biaya_admin < 0
    if tidak_valid or satuan_bunga not in ("hari", "bulan"):
        return None
    bunga = round(pokok * bunga_persen / 100 * lama)
    total_biaya = bunga + biaya_admin
    return {
        "nama": nama.strip() or "Pinjaman",
        "pokok": pokok,
        "bunga": bunga,
        "biaya_admin": biaya_admin,
        "total_biaya": total_biaya,
        "total_bayar": pokok + total_biaya,
        "biaya_persen_dari_pokok": round(total_biaya / pokok * 100, 1),
    }


@tool(response_format="content_and_artifact")
def bandingkan_pinjaman(
    nama_a: str, pokok_a: int, bunga_persen_a: float, satuan_bunga_a: str, lama_a: int,
    nama_b: str, pokok_b: int, bunga_persen_b: float, satuan_bunga_b: str, lama_b: int,
    biaya_admin_a: int = 0, biaya_admin_b: int = 0,
) -> tuple[str, dict | None]:
    """Bandingkan total biaya dua pinjaman dari angka yang diberikan pengguna.

    Alat ini hanya membandingkan angka, bukan menilai penyedianya.

    Args:
        nama_a: sebutan pinjaman pertama, misalnya "Pinjaman A".
        pokok_a: jumlah yang dipinjam.
        bunga_persen_a: bunga dalam persen, misalnya 0.3 untuk 0,3%.
        satuan_bunga_a: "hari" kalau bunga per hari, "bulan" kalau bunga per bulan.
        lama_a: lama pinjaman, dalam hari atau bulan sesuai satuan bunga.
        biaya_admin_a: biaya admin sekali bayar.
        (parameter berakhiran _b sama artinya, untuk pinjaman kedua)
    """
    a = hitung_satu_pinjaman(nama_a, pokok_a, bunga_persen_a, satuan_bunga_a, lama_a, biaya_admin_a)
    b = hitung_satu_pinjaman(nama_b, pokok_b, bunga_persen_b, satuan_bunga_b, lama_b, biaya_admin_b)
    if a is None or b is None:
        return (
            "Data tidak valid: pokok dan lama harus lebih dari 0, bunga dan biaya admin tidak boleh "
            "negatif, satuan bunga hanya 'hari' atau 'bulan'."
        ), None
    if a["nama"] == b["nama"]:
        a["nama"], b["nama"] = f"{a['nama']} 1", f"{b['nama']} 2"

    # Kalau pokoknya berbeda, total rupiah tidak adil dibandingkan, jadi dipakai biaya per pokok.
    per_pokok = a["pokok"] != b["pokok"]
    kunci = "biaya_persen_dari_pokok" if per_pokok else "total_biaya"
    if a[kunci] == b[kunci]:
        lebih_murah, selisih = "sama", 0
    else:
        murah = a if a[kunci] < b[kunci] else b
        lebih_murah, selisih = murah["nama"], abs(a["total_biaya"] - b["total_biaya"])

    teks = []
    for p in (a, b):
        teks.append(
            f"{p['nama']}: pokok {rupiah(p['pokok'])}, bunga {rupiah(p['bunga'])}, "
            f"biaya admin {rupiah(p['biaya_admin'])}, total biaya {rupiah(p['total_biaya'])}, "
            f"total bayar {rupiah(p['total_bayar'])}"
        )
    if per_pokok:
        teks.append(
            "Pokok berbeda, jadi dibandingkan dari biaya per pokok: "
            f"{a['nama']} {persen(a['biaya_persen_dari_pokok'])}, "
            f"{b['nama']} {persen(b['biaya_persen_dari_pokok'])}"
        )
    if lebih_murah == "sama":
        teks.append("Total biaya kedua pinjaman sama besar.")
    elif per_pokok:
        teks.append(f"Biaya per pokok lebih kecil: {lebih_murah}")
    else:
        teks.append(f"Total biaya lebih kecil: {lebih_murah}, selisih {rupiah(selisih)}")

    artifact = {
        "jenis": "bandingkan",
        "pinjaman": [a, b],
        "lebih_murah": lebih_murah,
        "selisih": None if per_pokok else selisih,
        "per_pokok": per_pokok,
    }
    return "\n".join(teks), artifact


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
