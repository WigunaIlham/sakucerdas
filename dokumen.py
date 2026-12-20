"""RAG: mencari jawaban dari dokumen di folder data/.

Langkahnya:
1. Baca semua file .md, lalu potong per topik (setiap judul "## ").
2. Ubah setiap potongan menjadi angka (embedding) dan simpan di vector store.
   Hasilnya disimpan ke file .cache/, jadi embedding tidak dibuat ulang setiap aplikasi dinyalakan.
   File itu dibuat ulang kalau isi data/ berubah.
3. Saat ada pertanyaan, ambil potongan yang maknanya paling mirip. Kalau skornya di bawah batas,
   anggap dokumen tidak punya jawabannya.
4. Kalau embedding gagal (misalnya kuota habis), cari dengan kata kunci.
"""

import hashlib
import re
from functools import lru_cache
from pathlib import Path

from langchain_core.tools import tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter

FOLDER_DATA = Path(__file__).parent / "data"
FILE_VEKTOR = Path(__file__).parent / ".cache" / "vektor.json"
FILE_SIDIK = Path(__file__).parent / ".cache" / "vektor.sidik"
MODEL_EMBEDDING = "gemini-embedding-001"
JUMLAH_HASIL = 3

# Skor kemiripan (kosinus) terendah yang masih dianggap relevan. None berarti tidak ada batas.
# Dipilih dari data uji pada 20 Des 2026 (python uji_pencarian.py --skor dan uji_pencarian.py):
# - pertanyaan yang TIDAK ada jawabannya: skor teratas paling tinggi 0,6273
# - pertanyaan yang ada jawabannya: skor teratas paling rendah 0,6886 (bahasa gaul), dan 0,7507
#   untuk 10 pertanyaan kalibrasi yang formal
# Batas 0,658 ada di tengah 0,6273 dan 0,6886. Kalibrasi pertama (0,689) menolak satu pertanyaan
# yang benar, jadi digeser. Hitung ulang kalau isi data/ atau model embedding berubah.
AMBANG_SKOR = 0.658
AMBANG_SKOR_ASLI = AMBANG_SKOR  # salinan tetap untuk tes, karena tes mengosongkan AMBANG_SKOR


def baca_dokumen():
    """Baca semua file .md dan potong per topik."""
    pemotong = MarkdownHeaderTextSplitter([("##", "topik")], strip_headers=False)
    potongan = []
    for file in sorted(FOLDER_DATA.glob("*.md")):
        potongan.extend(pemotong.split_text(file.read_text(encoding="utf-8")))
    return potongan


def buat_embedding():
    return GoogleGenerativeAIEmbeddings(model=MODEL_EMBEDDING)


def sidik_data(embedding):
    """Sidik jari isi data/ dan jenis embedding. Berubah kalau salah satunya berubah."""
    isi = "".join(file.read_text(encoding="utf-8") for file in sorted(FOLDER_DATA.glob("*.md")))
    return hashlib.sha256(f"{type(embedding).__name__}|{MODEL_EMBEDDING}|{isi}".encode()).hexdigest()


def muat_dari_file(embedding, sidik):
    """Vector store dari file, atau None kalau file belum ada, sudah usang, atau rusak."""
    if not (FILE_VEKTOR.exists() and FILE_SIDIK.exists()):
        return None
    if FILE_SIDIK.read_text(encoding="utf-8") != sidik:
        return None
    try:
        return InMemoryVectorStore.load(str(FILE_VEKTOR), embedding)
    except Exception as error:  # file bisa terpotong atau rusak: buat ulang saja
        print(f"File vector store tidak terbaca, dibuat ulang: {type(error).__name__}")
        return None


@lru_cache  # cukup dibuat sekali selama aplikasi berjalan
def buat_vector_store():
    embedding = buat_embedding()
    sidik = sidik_data(embedding)
    vector_store = muat_dari_file(embedding, sidik)
    if vector_store is None:
        vector_store = InMemoryVectorStore(embedding)
        vector_store.add_documents(baca_dokumen())
        vector_store.dump(str(FILE_VEKTOR))
        FILE_SIDIK.write_text(sidik, encoding="utf-8")
    return vector_store


def cari_dengan_skor(pertanyaan, jumlah=JUMLAH_HASIL):
    """Potongan paling mirip beserta skornya, dari yang tertinggi."""
    return buat_vector_store().similarity_search_with_score(pertanyaan, k=jumlah)


def ambil_kata(teks):
    """Ambil kata penting dari teks: huruf kecil dan lebih dari 3 huruf."""
    return {kata for kata in re.findall(r"[a-z]+", teks.lower()) if len(kata) > 3}


def cari_kata_kunci(pertanyaan):
    """Cadangan: urutkan potongan dari jumlah kata yang sama. Kata di judul dihitung 3 kali."""
    dicari = ambil_kata(pertanyaan)
    hasil = []
    for potongan in baca_dokumen():
        nilai = len(dicari & ambil_kata(potongan.page_content))
        nilai += 2 * len(dicari & ambil_kata(potongan.metadata["topik"]))
        if nilai > 0:
            hasil.append((nilai, potongan))
    hasil.sort(key=lambda pasangan: pasangan[0], reverse=True)
    return [potongan for _, potongan in hasil[:JUMLAH_HASIL]]


@tool
def cari_dokumen(pertanyaan: str) -> str:
    """Cari penjelasan tentang anggaran, tabungan, dana darurat, utang, pinjol, LPS, inflasi, dan keamanan digital.

    Pakai alat ini untuk setiap pertanyaan konsep atau aturan keuangan.
    """
    try:
        hasil = cari_dengan_skor(pertanyaan)
        potongan = [p for p, skor in hasil if AMBANG_SKOR is None or skor >= AMBANG_SKOR]
    except Exception as error:
        print(f"Embedding gagal, pindah ke kata kunci: {type(error).__name__}")
        potongan = cari_kata_kunci(pertanyaan)
    if not potongan:
        return "Informasi tidak ditemukan di dokumen. Sampaikan ini, jangan mengarang."
    return "\n\n".join(p.page_content for p in potongan)
