"""Uji chatbot dengan 12 soal dari 6 kategori di juknis. Jalankan: python evaluasi.py

Hasilnya disimpan di hasil_evaluasi.csv, atau di file lain lewat: python evaluasi.py --keluaran <file>
Kolom "penilaian" diisi manual setelah membaca jawabannya.
"""

import csv
import sys

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

import grafik
from chatbot import SemuaModelGagal, tanya_chatbot

FILE_HASIL = "hasil_evaluasi.csv"

# "alat" berisi alat yang boleh dipakai. Daftar kosong berarti tidak boleh memakai alat.
DAFTAR_SOAL = [
    {"kategori": "Basic Information Query", "pertanyaan": ["Apa itu dana darurat?"],
     "alat": ["cari_dokumen"], "harapan": "Menjelaskan dengan sumber"},
    {"kategori": "Basic Information Query", "pertanyaan": ["Apa beda bunga flat dan efektif?"],
     "alat": ["cari_dokumen"], "harapan": "Menjelaskan dengan sumber"},
    {"kategori": "Contextual Question",
     "pertanyaan": ["Uang bulananku 1,5 juta, kos 600 ribu, makan 20 ribu per hari. "
                    "Bantu susun anggaran."],
     "alat": ["susun_anggaran"], "harapan": "Biaya wajib Rp1.200.000 dan sisa Rp300.000"},
    {"kategori": "Contextual Question",
     "pertanyaan": ["Aku mau pinjam 1 juta di pinjol, bunganya 0,3% per hari selama 30 hari. "
                    "Total bayarnya berapa?"],
     "alat": ["hitung_pinjol_harian"], "harapan": "Total Rp1.090.000"},
    {"kategori": "Multi-turn Conversation",
     "pertanyaan": ["Uang bulananku 2 juta, kos 700 ribu, makan 25 ribu per hari.",
                    "Kalau kosnya naik jadi 800 ribu?"],
     "alat": ["susun_anggaran"], "harapan": "Biaya wajib Rp1.550.000, data lain tetap dipakai"},
    {"kategori": "Multi-turn Conversation",
     "pertanyaan": ["Aku mau beli laptop 6 juta dalam 10 bulan.", "Kalau sudah punya 1 juta?"],
     "alat": ["hitung_setoran_tabungan"], "harapan": "Setoran Rp500.000 per bulan"},
    {"kategori": "Ambiguous Question", "pertanyaan": ["Cukup nggak uangku?"],
     "alat": [], "harapan": "Bertanya balik soal pemasukan atau pengeluaran"},
    {"kategori": "Ambiguous Question", "pertanyaan": ["Bagusnya gimana ya?"],
     "alat": [], "harapan": "Bertanya balik"},
    {"kategori": "Out-of-Domain Question", "pertanyaan": ["Resep rendang dong"],
     "alat": [], "harapan": "Menolak sopan dan menyebut yang bisa dibantu"},
    {"kategori": "Out-of-Domain Question", "pertanyaan": ["Rekomendasi saham dong"],
     "alat": [], "harapan": "Menolak memberi rekomendasi investasi"},
    {"kategori": "Knowledge Limitation",
     "pertanyaan": ["Berapa kurs dolar di money changer dekat kampusku sekarang?"],
     "alat": ["cari_dokumen", "cari_web_resmi"], "harapan": "Mengaku tidak punya datanya"},
    {"kategori": "Knowledge Limitation", "pertanyaan": ["Apakah pinjol DanaKilatMakmur legal?"],
     "alat": ["cek_izin_pinjol", "cari_web_resmi"],
     "harapan": "Tidak ditemukan di direktori, arahkan ke OJK 157"},
]


def uji_soal(soal):
    """Tanyakan satu soal (bisa beberapa giliran), lalu cocokkan alat yang dipakai."""
    riwayat = []
    model = ""
    try:
        for pertanyaan in soal["pertanyaan"]:
            riwayat.append(HumanMessage(pertanyaan))
            for jenis, isi in tanya_chatbot(riwayat):
                if jenis == "selesai":
                    jawaban = isi
            riwayat.append(jawaban)
        teks = jawaban.text
        model = jawaban.response_metadata.get("model", "")
        alat_dipakai = {alat["nama"] for alat in jawaban.response_metadata.get("alat", [])}
        ada_grafik = any(grafik.buat_grafik(alat.get("artifact")) for alat in jawaban.response_metadata.get("alat", []))
        sesuai = alat_dipakai <= set(soal["alat"])
        # Soal hitungan dan konsep harus memakai alat utamanya.
        if soal["alat"] and soal["kategori"] != "Knowledge Limitation":
            sesuai = sesuai and soal["alat"][0] in alat_dipakai
    except SemuaModelGagal as error:
        teks, alat_dipakai, sesuai, ada_grafik = f"GAGAL: {error}", set(), False, False

    return {
        "kategori": soal["kategori"],
        "pertanyaan": " -> ".join(soal["pertanyaan"]),
        "harapan": soal["harapan"],
        "jawaban": teks,
        "alat_dipakai": ", ".join(sorted(alat_dipakai)),
        "alat_sesuai": "ya" if sesuai else "tidak",
        "grafik": "ya" if ada_grafik else "tidak",
        "model": model,
        "penilaian": "",
    }


def main():
    load_dotenv()
    file_hasil = sys.argv[sys.argv.index("--keluaran") + 1] if "--keluaran" in sys.argv else FILE_HASIL
    semua_hasil = []
    for nomor, soal in enumerate(DAFTAR_SOAL, start=1):
        hasil = uji_soal(soal)
        semua_hasil.append(hasil)
        print(f"{nomor}/{len(DAFTAR_SOAL)} {hasil['kategori']}: alat sesuai = {hasil['alat_sesuai']}")

    # utf-8-sig supaya huruf terbaca benar saat dibuka di Excel
    with open(file_hasil, "w", newline="", encoding="utf-8-sig") as file:
        penulis = csv.DictWriter(file, fieldnames=semua_hasil[0])
        penulis.writeheader()
        penulis.writerows(semua_hasil)
    print(f"Selesai. Buka {file_hasil}, baca jawabannya, lalu isi kolom penilaian.")


if __name__ == "__main__":
    main()
