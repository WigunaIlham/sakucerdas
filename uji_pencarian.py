"""Uji pencarian dokumen (RAG) dan pilih batas skor.

  python uji_pencarian.py          20 pertanyaan, berapa yang topiknya muncul di 3 hasil teratas
  python uji_pencarian.py --skor   skor 10 pertanyaan yang ada jawabannya dan 5 yang tidak, lalu usul batas

Keduanya memakai kuota embedding Gemini. Hasilnya disimpan di folder bukti/tahap3_kb/.
Pertanyaan untuk memilih batas skor sengaja berbeda dari 20 pertanyaan uji, supaya batas tidak
dipilih dari soal yang sama dengan yang dipakai untuk menilainya.
"""

import csv
import sys
from pathlib import Path

from dotenv import load_dotenv

import dokumen

FOLDER_BUKTI = Path(__file__).parent / "bukti" / "tahap3_kb"
JUMLAH_TERATAS = 3

# Setiap soal: pertanyaan bergaya mahasiswa dan topik yang seharusnya muncul (salah satu cukup).
UJI_PENCARIAN = [
    {"pertanyaan": "Duit bulanan gue sering abis di tengah bulan, caranya biar cukup gimana?",
     "topik": ["Mengatur uang supaya cukup sampai akhir bulan"]},
    {"pertanyaan": "Harga-harga naik terus, itu namanya apa sih?",
     "topik": ["Inflasi dan dampaknya ke tabungan"]},
    {"pertanyaan": "Bunga berbunga itu maksudnya gimana?",
     "topik": ["Bunga majemuk"]},
    {"pertanyaan": "Lebih enak nabung biasa atau deposito?",
     "topik": ["Deposito dan bedanya dengan tabungan"]},
    {"pertanyaan": "Gimana cara ngecek riwayat kredit aku?",
     "topik": ["SLIK OJK dan riwayat kredit"]},
    {"pertanyaan": "Kalau telat bayar paylater apa akibatnya?",
     "topik": ["Akibat telat bayar pinjaman", "Paylater adalah utang"]},
    {"pertanyaan": "Utangku numpuk, cara melunasinya gimana?",
     "topik": ["Strategi melunasi utang dan menghindari jeratan utang"]},
    {"pertanyaan": "Ada yang telepon minta kode OTP, itu penipuan bukan?",
     "topik": ["Penipuan digital: phishing, OTP, dan modus menyamar"]},
    {"pertanyaan": "Saldo GoPay aman nggak, dijamin LPS nggak?",
     "topik": ["Keamanan saldo e-wallet dan penjaminan LPS"]},
    {"pertanyaan": "Ada beasiswa buat mahasiswa yang kurang mampu?",
     "topik": ["Bantuan biaya kuliah: KIP Kuliah dan LPDP"]},
    {"pertanyaan": "Dana darurat sebaiknya disimpan di mana?",
     "topik": ["Di mana menyimpan dana darurat"]},
    {"pertanyaan": "Berapa batas bunga pinjol per hari?",
     "topik": ["Batas bunga dan biaya pinjol menurut OJK"]},
    {"pertanyaan": "Gimana cara tahu pinjol itu berizin atau ilegal?",
     "topik": ["Cara mengecek izin dan melaporkan pinjol", "Ciri-ciri pinjol ilegal"]},
    {"pertanyaan": "Uang di bank dijamin LPS sampai berapa?",
     "topik": ["Berapa simpanan yang dijamin LPS"]},
    {"pertanyaan": "Apa bedanya saham sama obligasi?",
     "topik": ["Beda saham, reksa dana, dan obligasi"]},
    {"pertanyaan": "Ciri-ciri investasi bodong apa aja?",
     "topik": ["Ciri investasi bodong"]},
    {"pertanyaan": "Debt collector nagih ke kontak darurat aku, boleh nggak?",
     "topik": ["Aturan penagihan dan kontak darurat"]},
    {"pertanyaan": "Cicilan maksimal berapa persen dari gaji?",
     "topik": ["Batas cicilan dibanding penghasilan"]},
    {"pertanyaan": "Apa bedanya bunga flat sama bunga efektif?",
     "topik": ["Beda bunga flat dan bunga efektif"]},
    {"pertanyaan": "Berapa tabungan darurat yang pas buat anak kos?",
     "topik": ["Berapa jumlah dana darurat yang ideal"]},
]

# Untuk memilih batas skor: pertanyaan yang ada jawabannya di dokumen ...
KALIBRASI_ADA = [
    {"pertanyaan": "Pinjol itu apa dan cara kerjanya bagaimana?", "topik": ["Apa itu pinjaman daring atau pinjol"]},
    {"pertanyaan": "Syarat supaya simpanan di bank dijamin LPS apa?", "topik": ["Syarat 3T supaya tabungan dijamin LPS"]},
    {"pertanyaan": "Bunga penjaminan LPS saat ini berapa persen?", "topik": ["Tingkat Bunga Penjaminan LPS"]},
    {"pertanyaan": "Bedanya kebutuhan sama keinginan itu apa?", "topik": ["Beda kebutuhan dan keinginan"]},
    {"pertanyaan": "Gimana caranya mulai nabung dari uang saku?", "topik": ["Cara mulai menabung"]},
    {"pertanyaan": "Paylater itu termasuk utang atau bukan?", "topik": ["Paylater adalah utang"]},
    {"pertanyaan": "Kenapa orang perlu punya dana darurat?", "topik": ["Apa itu dana darurat"]},
    {"pertanyaan": "Apa bedanya menabung dengan investasi?", "topik": ["Beda menabung dan investasi"]},
    {"pertanyaan": "Seberapa melek keuangan mahasiswa Indonesia tahun ini?",
     "topik": ["Literasi dan inklusi keuangan Indonesia dan mahasiswa 2026"]},
    {"pertanyaan": "Apa saja syarat boleh meminjam di pinjol berizin?", "topik": ["Syarat meminjam di pinjol berizin"]},
]
# ... dan yang tidak ada jawabannya.
KALIBRASI_TIDAK_ADA = [
    "Resep rendang yang enak gimana caranya?",
    "Berapa kurs dolar di money changer dekat kampus hari ini?",
    "Siapa juara Piala Dunia terakhir?",
    "Cara memperbaiki laptop yang mati total",
    "Harga bitcoin hari ini berapa?",
]


def jalankan_uji():
    """Jalankan 20 pertanyaan uji. `muncul` berarti topik harapan ada di 3 hasil teratas."""
    baris = []
    for soal in UJI_PENCARIAN:
        hasil = dokumen.cari_dengan_skor(soal["pertanyaan"], JUMLAH_TERATAS)
        tiga = [(p.metadata["topik"], float(skor)) for p, skor in hasil]
        baris.append({
            "pertanyaan": soal["pertanyaan"],
            "harapan": " / ".join(soal["topik"]),
            "tiga_teratas": tiga,
            "muncul": any(topik in soal["topik"] for topik, _ in tiga),
            # Soal yang benar tetap harus lolos batas skor, kalau tidak chatbot menjawab "tidak ditemukan".
            "lolos_batas": dokumen.AMBANG_SKOR is None or tiga[0][1] >= dokumen.AMBANG_SKOR,
        })
    return {
        "baris": baris,
        "muncul": sum(b["muncul"] for b in baris),
        "lolos_batas": sum(b["lolos_batas"] for b in baris),
        "total": len(baris),
    }


def skor_teratas(pertanyaan):
    """Skor potongan paling mirip untuk satu pertanyaan."""
    hasil = dokumen.cari_dengan_skor(pertanyaan, 1)
    return float(hasil[0][1])


def usul_ambang(skor_ada, skor_tidak_ada):
    """Batas di tengah antara skor terendah (ada jawaban) dan skor tertinggi (tidak ada jawaban).

    Kalau kedua kelompok tumpang tindih, tidak ada batas yang memisahkan keduanya dengan bersih.
    """
    terendah_ada, tertinggi_tidak = min(skor_ada), max(skor_tidak_ada)
    terpisah = terendah_ada > tertinggi_tidak
    return {
        "terpisah": terpisah,
        "terendah_ada": terendah_ada,
        "tertinggi_tidak_ada": tertinggi_tidak,
        "ambang": (terendah_ada + tertinggi_tidak) / 2 if terpisah else None,
    }


def jalankan_skor():
    ada = [(s["pertanyaan"], skor_teratas(s["pertanyaan"])) for s in KALIBRASI_ADA]
    tidak = [(p, skor_teratas(p)) for p in KALIBRASI_TIDAK_ADA]
    usul = usul_ambang([s for _, s in ada], [s for _, s in tidak])
    return {"ada": ada, "tidak_ada": tidak, "usul": usul}


def simpan_csv(nama_file, judul_kolom, baris):
    FOLDER_BUKTI.mkdir(parents=True, exist_ok=True)
    with open(FOLDER_BUKTI / nama_file, "w", newline="", encoding="utf-8-sig") as file:
        penulis = csv.writer(file)
        penulis.writerow(judul_kolom)
        penulis.writerows(baris)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv()

    if "--skor" in sys.argv:
        hasil = jalankan_skor()
        print("Skor teratas, pertanyaan yang ADA jawabannya:")
        for pertanyaan, skor in hasil["ada"]:
            print(f"  {skor:.4f}  {pertanyaan}")
        print("Skor teratas, pertanyaan yang TIDAK ada jawabannya:")
        for pertanyaan, skor in hasil["tidak_ada"]:
            print(f"  {skor:.4f}  {pertanyaan}")
        usul = hasil["usul"]
        print(f"\nTerendah (ada jawaban): {usul['terendah_ada']:.4f}")
        print(f"Tertinggi (tidak ada jawaban): {usul['tertinggi_tidak_ada']:.4f}")
        if usul["terpisah"]:
            print(f"Batas yang diusulkan: {usul['ambang']:.4f}  (isi AMBANG_SKOR di dokumen.py)")
        else:
            print("Skor kedua kelompok tumpang tindih: tidak ada batas yang memisahkan dengan bersih.")
        simpan_csv(
            "skor_kalibrasi.csv", ["kelompok", "pertanyaan", "skor_teratas"],
            [("ada", p, f"{s:.4f}") for p, s in hasil["ada"]]
            + [("tidak_ada", p, f"{s:.4f}") for p, s in hasil["tidak_ada"]],
        )
        return

    hasil = jalankan_uji()
    for baris in hasil["baris"]:
        tanda = "MUNCUL" if baris["muncul"] else "TIDAK "
        print(f"{tanda}  {baris['pertanyaan']}")
        for topik, skor in baris["tiga_teratas"]:
            print(f"          {skor:.4f}  {topik}")
    print(f"\nTopik harapan muncul di {JUMLAH_TERATAS} hasil teratas: {hasil['muncul']} dari {hasil['total']}")
    print(f"Skor teratas lolos batas {dokumen.AMBANG_SKOR}: {hasil['lolos_batas']} dari {hasil['total']}")
    simpan_csv(
        "hasil_uji_pencarian.csv",
        ["pertanyaan", "topik_harapan", "muncul_di_3_teratas", "lolos_batas_skor", "hasil_1", "hasil_2", "hasil_3"],
        [
            (b["pertanyaan"], b["harapan"], "ya" if b["muncul"] else "tidak",
             "ya" if b["lolos_batas"] else "tidak",
             *[f"{t} ({s:.4f})" for t, s in b["tiga_teratas"]])
            for b in hasil["baris"]
        ],
    )


if __name__ == "__main__":
    main()
