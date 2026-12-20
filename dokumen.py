"""RAG: mencari jawaban dari dokumen di folder data/.

Langkahnya:
1. Baca semua file .md, lalu potong per topik (setiap judul "## ").
2. Ubah setiap potongan menjadi angka (embedding) dan simpan di vector store.
3. Saat ada pertanyaan, ambil potongan yang maknanya paling mirip.
4. Kalau embedding gagal (misalnya kuota habis), cari dengan kata kunci.
"""

import re
from functools import lru_cache
from pathlib import Path

from langchain_core.tools import tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter

FOLDER_DATA = Path(__file__).parent / "data"
MODEL_EMBEDDING = "gemini-embedding-001"
JUMLAH_HASIL = 3


def baca_dokumen():
    """Baca semua file .md dan potong per topik."""
    pemotong = MarkdownHeaderTextSplitter([("##", "topik")], strip_headers=False)
    potongan = []
    for file in sorted(FOLDER_DATA.glob("*.md")):
        potongan.extend(pemotong.split_text(file.read_text(encoding="utf-8")))
    return potongan


def buat_embedding():
    return GoogleGenerativeAIEmbeddings(model=MODEL_EMBEDDING)


@lru_cache  # cukup dibuat sekali selama aplikasi berjalan
def buat_vector_store():
    vector_store = InMemoryVectorStore(buat_embedding())
    vector_store.add_documents(baca_dokumen())
    return vector_store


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
    """Cari penjelasan tentang anggaran, tabungan, dana darurat, utang, pinjol, dan LPS.

    Pakai alat ini untuk setiap pertanyaan konsep atau aturan keuangan.
    """
    try:
        potongan = buat_vector_store().similarity_search(pertanyaan, k=JUMLAH_HASIL)
    except Exception as error:
        print(f"Embedding gagal, pindah ke kata kunci: {type(error).__name__}")
        potongan = cari_kata_kunci(pertanyaan)
    if not potongan:
        return "Informasi tidak ditemukan di dokumen. Sampaikan ini, jangan mengarang."
    return "\n\n".join(p.page_content for p in potongan)
