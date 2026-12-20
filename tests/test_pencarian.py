"""Tes penyimpanan vector store, batas skor, dan logika uji pencarian. Memakai embedding palsu."""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

import dokumen
import uji_pencarian


class EmbeddingPenghitung(DeterministicFakeEmbedding):
    """Embedding palsu yang mencatat berapa kali dokumen dan pertanyaan diubah menjadi angka."""

    jumlah_dokumen: int = 0
    jumlah_pertanyaan: int = 0

    def embed_documents(self, texts):
        self.jumlah_dokumen += len(texts)
        return super().embed_documents(texts)

    def embed_query(self, text):
        self.jumlah_pertanyaan += 1
        return super().embed_query(text)


@pytest.fixture
def embedding(monkeypatch):
    objek = EmbeddingPenghitung(size=32)
    monkeypatch.setattr(dokumen, "buat_embedding", lambda: objek)
    return objek


# ---------- Vector store disimpan ke file ----------

def test_vector_store_dibuat_sekali_lalu_dimuat_dari_file(embedding):
    dokumen.buat_vector_store()
    pertama = embedding.jumlah_dokumen
    assert pertama == len(dokumen.baca_dokumen())
    assert dokumen.FILE_VEKTOR.exists() and dokumen.FILE_SIDIK.exists()

    dokumen.buat_vector_store.cache_clear()  # seolah aplikasi dinyalakan ulang
    dokumen.buat_vector_store()
    assert embedding.jumlah_dokumen == pertama  # tidak ada embedding dokumen baru


def test_hasil_pencarian_sama_sebelum_dan_sesudah_dimuat_dari_file(embedding):
    sebelum = dokumen.cari_dengan_skor("dana darurat", 3)
    dokumen.buat_vector_store.cache_clear()
    sesudah = dokumen.cari_dengan_skor("dana darurat", 3)
    assert [(p.metadata["topik"], round(s, 6)) for p, s in sebelum] == \
           [(p.metadata["topik"], round(s, 6)) for p, s in sesudah]


def test_vector_store_dibuat_ulang_kalau_isi_data_berubah(embedding, monkeypatch, tmp_path):
    salinan = tmp_path / "data"
    salinan.mkdir()
    for file in dokumen.FOLDER_DATA.glob("*.md"):
        (salinan / file.name).write_text(file.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(dokumen, "FOLDER_DATA", salinan)

    dokumen.buat_vector_store()
    pertama = embedding.jumlah_dokumen

    dokumen.buat_vector_store.cache_clear()
    dokumen.buat_vector_store()
    assert embedding.jumlah_dokumen == pertama  # isi sama: dimuat dari file

    file = next(salinan.glob("*.md"))
    file.write_text(file.read_text(encoding="utf-8") + "\n\n## Topik baru\n\nIsi baru.\n\nSumber: uji\nhttps://contoh.go.id\n",
                    encoding="utf-8")
    dokumen.buat_vector_store.cache_clear()
    dokumen.buat_vector_store()
    assert embedding.jumlah_dokumen > pertama  # isi berubah: dibuat ulang


def test_file_cache_rusak_tidak_membuat_aplikasi_error(embedding):
    dokumen.buat_vector_store()
    dokumen.FILE_VEKTOR.write_text("{bukan json", encoding="utf-8")
    dokumen.buat_vector_store.cache_clear()
    assert dokumen.cari_dengan_skor("dana darurat", 3)  # dibuat ulang diam-diam


def test_cache_dari_embedding_lain_tidak_dipakai(embedding, monkeypatch):
    dokumen.buat_vector_store()
    dokumen.buat_vector_store.cache_clear()

    class EmbeddingLain(DeterministicFakeEmbedding):
        pass

    monkeypatch.setattr(dokumen, "buat_embedding", lambda: EmbeddingLain(size=32))
    dokumen.buat_vector_store()
    assert dokumen.FILE_SIDIK.read_text(encoding="utf-8") != ""  # dibuat ulang, bukan dimuat


# ---------- Batas skor ----------

def test_skor_dikembalikan_berurutan_dari_yang_paling_mirip(embedding):
    hasil = dokumen.cari_dengan_skor("dana darurat", 5)
    skor = [s for _, s in hasil]
    assert len(hasil) == 5 and skor == sorted(skor, reverse=True)


def test_di_bawah_batas_skor_hasilnya_tidak_ditemukan(embedding, monkeypatch):
    monkeypatch.setattr(dokumen, "AMBANG_SKOR", 2.0)  # skor kosinus tidak mungkin 2
    assert "tidak ditemukan" in dokumen.cari_dokumen.invoke({"pertanyaan": "dana darurat"})


def test_hanya_potongan_di_atas_batas_yang_dikembalikan(embedding, monkeypatch):
    semua = dokumen.cari_dengan_skor("dana darurat", 5)
    batas = (semua[1][1] + semua[2][1]) / 2  # dua teratas di atas batas, sisanya di bawah
    monkeypatch.setattr(dokumen, "AMBANG_SKOR", batas)
    hasil = dokumen.cari_dokumen.invoke({"pertanyaan": "dana darurat"})
    assert hasil.count("Sumber:") == 2


def test_tanpa_batas_skor_perilaku_lama_tetap(embedding, monkeypatch):
    monkeypatch.setattr(dokumen, "AMBANG_SKOR", None)
    hasil = dokumen.cari_dokumen.invoke({"pertanyaan": "dana darurat"})
    assert hasil.count("Sumber:") == dokumen.JUMLAH_HASIL


# ---------- Daftar uji pencarian ----------

def test_semua_topik_harapan_ada_di_knowledge_base():
    judul = {p.metadata["topik"] for p in dokumen.baca_dokumen()}
    for soal in uji_pencarian.UJI_PENCARIAN + uji_pencarian.KALIBRASI_ADA:
        assert soal["topik"], soal["pertanyaan"]
        for topik in soal["topik"]:
            assert topik in judul, (soal["pertanyaan"], topik)


def test_jumlah_pertanyaan_sesuai_rencana():
    assert len(uji_pencarian.UJI_PENCARIAN) == 20
    assert len(uji_pencarian.KALIBRASI_ADA) == 10
    assert len(uji_pencarian.KALIBRASI_TIDAK_ADA) == 5
    semua = [s["pertanyaan"] for s in uji_pencarian.UJI_PENCARIAN + uji_pencarian.KALIBRASI_ADA]
    semua += uji_pencarian.KALIBRASI_TIDAK_ADA
    assert len(semua) == len(set(semua))  # pertanyaan kalibrasi tidak sama dengan pertanyaan uji


def test_uji_pencarian_menghitung_berapa_yang_muncul_di_tiga_teratas(embedding):
    hasil = uji_pencarian.jalankan_uji()
    assert len(hasil["baris"]) == 20
    assert hasil["muncul"] == sum(1 for b in hasil["baris"] if b["muncul"])
    assert 0 <= hasil["lolos_batas"] <= 20
    for baris in hasil["baris"]:
        assert len(baris["tiga_teratas"]) == 3
        assert all(isinstance(skor, float) for _, skor in baris["tiga_teratas"])


def test_usul_ambang_di_antara_skor_terendah_ada_dan_tertinggi_tidak_ada():
    usul = uji_pencarian.usul_ambang(skor_ada=[0.71, 0.66, 0.80], skor_tidak_ada=[0.52, 0.58])
    assert usul["terpisah"] is True
    assert usul["ambang"] == pytest.approx((0.66 + 0.58) / 2)


def test_usul_ambang_melaporkan_kalau_skor_tumpang_tindih():
    usul = uji_pencarian.usul_ambang(skor_ada=[0.60, 0.55], skor_tidak_ada=[0.58, 0.40])
    assert usul["terpisah"] is False
    assert usul["ambang"] is None


def test_soal_dengan_skor_di_bawah_batas_dilaporkan(embedding, monkeypatch):
    monkeypatch.setattr(dokumen, "AMBANG_SKOR", 2.0)
    assert uji_pencarian.jalankan_uji()["lolos_batas"] == 0
    monkeypatch.setattr(dokumen, "AMBANG_SKOR", None)
    assert uji_pencarian.jalankan_uji()["lolos_batas"] == 20


def test_batas_skor_di_dokumen_berada_di_antara_dua_kelompok_yang_diukur():
    """Angka hasil pengukuran 20 Des 2026. Kalau batas diubah, ukur ulang dulu."""
    skor_tertinggi_tidak_ada, skor_terendah_ada = 0.6273, 0.6886
    assert skor_tertinggi_tidak_ada < dokumen.AMBANG_SKOR_ASLI < skor_terendah_ada
