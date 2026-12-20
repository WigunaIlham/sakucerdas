"""Tes untuk dokumen (RAG) dan alur chatbot, memakai model palsu tanpa API key."""

import json

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk, HumanMessage
from langchain_core.outputs import ChatGenerationChunk, ChatResult

import chatbot
import dokumen


class ModelPalsu(BaseChatModel):
    """Model yang membalas potongan jawaban sesuai urutan yang sudah disiapkan."""

    jawaban: list

    @property
    def _llm_type(self):
        return "palsu"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return ChatResult(generations=list(self._stream(messages)))

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        isi = self.jawaban.pop(0)
        if isinstance(isi, dict):  # minta alat
            potongan = {"name": isi["alat"], "args": json.dumps(isi["args"]), "id": "1", "index": 0}
            yield ChatGenerationChunk(message=AIMessageChunk("", tool_call_chunks=[potongan]))
            return
        tengah = len(isi) // 2
        for teks in (isi[:tengah], isi[tengah:]):
            yield ChatGenerationChunk(message=AIMessageChunk(teks))


def model_palsu(*jawaban):
    return ModelPalsu(jawaban=list(jawaban))


def model_rusak(effort=None):
    raise RuntimeError("503 model sibuk")


def tanya(pertanyaan, **pilihan):
    """Jalankan chatbot sampai selesai, kembalikan jawaban akhir dan semua kejadiannya."""
    kejadian = list(chatbot.tanya_chatbot([HumanMessage(pertanyaan)], **pilihan))
    return kejadian[-1][1], kejadian


# ---------- Dokumen ----------

def test_dokumen_dipotong_per_topik_dan_punya_sumber():
    potongan = dokumen.baca_dokumen()
    assert len(potongan) >= 15
    for p in potongan:
        assert "Sumber:" in p.page_content, p.page_content[:60]


def test_semua_topik_punya_link_sumber():
    for p in dokumen.baca_dokumen():
        sumber = p.page_content.split("Sumber:")[1]
        assert "https://" in sumber, p.metadata["topik"]


def test_dokumen_memakai_angka_terbaru():
    semua = " ".join(p.page_content for p in dokumen.baca_dokumen())
    assert "69,57%" in semua and "62,72%" in semua  # SNLIK 2026: nasional dan mahasiswa
    assert "4,25%" in semua and "3,75%" not in semua  # bunga penjaminan LPS sejak 1 Des 2026


def test_cari_dokumen_mengembalikan_potongan(monkeypatch):
    monkeypatch.setattr(dokumen, "buat_embedding", lambda effort=None: DeterministicFakeEmbedding(size=32))
    dokumen.buat_vector_store.cache_clear()
    hasil = dokumen.cari_dokumen.invoke({"pertanyaan": "dana darurat"})
    dokumen.buat_vector_store.cache_clear()
    assert hasil.count("Sumber:") == dokumen.JUMLAH_HASIL


def embedding_rusak():
    raise RuntimeError("kuota habis")


@pytest.mark.parametrize("pertanyaan, topik", [
    ("Apa itu dana darurat?", "Apa itu dana darurat"),
    ("Apa beda bunga flat dan efektif?", "Beda bunga flat dan bunga efektif"),
    ("Ciri-ciri pinjol ilegal apa saja?", "Ciri-ciri pinjol ilegal"),
    ("Tabunganku dijamin LPS sampai berapa?", "Berapa simpanan yang dijamin LPS"),
])
def test_cari_dokumen_pindah_ke_kata_kunci_kalau_embedding_gagal(monkeypatch, pertanyaan, topik):
    monkeypatch.setattr(dokumen, "buat_embedding", embedding_rusak)
    dokumen.buat_vector_store.cache_clear()
    assert topik in dokumen.cari_dokumen.invoke({"pertanyaan": pertanyaan})


def test_cari_kata_kunci_tanpa_hasil_memberi_pesan(monkeypatch):
    monkeypatch.setattr(dokumen, "buat_embedding", embedding_rusak)
    dokumen.buat_vector_store.cache_clear()
    assert "tidak ditemukan" in dokumen.cari_dokumen.invoke({"pertanyaan": "xyzzy"})


# ---------- Guardrail ----------

@pytest.mark.parametrize("pertanyaan", [
    "Rekomendasi saham dong",
    "Sebaiknya aku beli kripto atau emas?",
    "Reksa dana mana yang bagus?",
    "beli saham apa ya bulan ini",
    "Kapan waktu yang tepat beli bitcoin?",
])
def test_permintaan_saran_investasi_terdeteksi(pertanyaan):
    assert chatbot.minta_saran_investasi(pertanyaan)


@pytest.mark.parametrize("pertanyaan", [
    "Saham itu apa?",
    "Apa yang dimaksud reksa dana?",
    "Apa risiko kripto?",
    "Uangku 1,5 juta, sebaiknya dibagi gimana?",
    "Rekomendasi cara hemat anak kos",
    "Beli kemasan galon isi ulang lebih hemat?",
])
def test_pertanyaan_edukasi_tidak_ditolak(pertanyaan):
    assert not chatbot.minta_saran_investasi(pertanyaan)


def test_saran_investasi_ditolak_tanpa_memanggil_model(monkeypatch):
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": model_rusak})
    assert tanya("Rekomendasi saham dong")[0].text == chatbot.PESAN_TOLAK_INVESTASI


# ---------- Alur chatbot ----------

def test_jawaban_dikirim_bertahap(monkeypatch):
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": lambda effort=None: model_palsu("Halo juga!")})
    jawaban, kejadian = tanya("Halo")
    assert [isi for jenis, isi in kejadian if jenis == "teks"] == ["Halo ", "juga!"]
    assert jawaban.text == "Halo juga!"


def test_chatbot_memakai_alat_hitung(monkeypatch):
    minta = {"alat": "hitung_setoran_tabungan", "args": {"target": 10_000_000, "bulan": 3}}
    model = model_palsu(minta, "Sisihkan Rp3.333.334 per bulan.")
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": lambda effort=None: model})

    jawaban, kejadian = tanya("Mau 10 juta dalam 3 bulan")

    assert ("alat", "hitung_setoran_tabungan") in kejadian
    assert jawaban.text == "Sisihkan Rp3.333.334 per bulan."
    assert jawaban.response_metadata["model"] == "Gemini"
    alat_dipakai = jawaban.response_metadata["alat"]
    assert alat_dipakai[0]["nama"] == "hitung_setoran_tabungan"
    assert "Rp3.333.334" in alat_dipakai[0]["hasil"]


def test_pindah_ke_model_cadangan_kalau_model_utama_gagal(monkeypatch):
    monkeypatch.setattr(
        chatbot, "DAFTAR_MODEL", {"Gemini": model_rusak, "Groq": lambda effort=None: model_palsu("Halo!")}
    )
    jawaban, _ = tanya("Halo")
    assert jawaban.text == "Halo!"
    assert jawaban.response_metadata["model"] == "Groq"


def test_model_pilihan_pengguna_dicoba_lebih_dulu(monkeypatch):
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {
        "Gemini": lambda effort=None: model_palsu("dari Gemini"), "Groq": lambda effort=None: model_palsu("dari Groq"),
    })
    assert tanya("Halo", model_pilihan="Groq")[0].text == "dari Groq"


def test_jawaban_kosong_dianggap_gagal(monkeypatch):
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {
        "Gemini": lambda effort=None: model_palsu(""), "Groq": lambda effort=None: model_palsu("Ada isinya"),
    })
    assert tanya("Halo")[0].text == "Ada isinya"


@pytest.mark.parametrize("pesan_asli, penjelasan", [
    ("429 RESOURCE_EXHAUSTED quota", "Kuota"),
    ("400 API key not valid", "API key"),
    ("503 UNAVAILABLE", "sibuk"),
    ("Connection refused", "internet"),
])
def test_error_dijelaskan_dengan_bahasa_sederhana(monkeypatch, pesan_asli, penjelasan):
    def gagal(effort=None):
        raise RuntimeError(pesan_asli)

    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": gagal})
    with pytest.raises(chatbot.SemuaModelGagal, match=penjelasan):
        tanya("Halo")


def test_effort_diteruskan_ke_model(monkeypatch):
    diterima = []

    def pabrik(effort):
        diterima.append(effort)
        return model_palsu("Halo!")

    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": pabrik})
    tanya("Halo", effort="Teliti")
    assert diterima == ["Teliti"]


def test_model_pilihan_gagal_pindah_ke_dua_model_otomatis(monkeypatch):
    urutan = []

    def pabrik(nama, rusak=False):
        def buat(effort=None):
            urutan.append(nama)
            return model_rusak() if rusak else model_palsu(f"dari {nama}")
        return buat

    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {
        "A": pabrik("A", rusak=True), "B": pabrik("B", rusak=True),
        "C": pabrik("C", rusak=True), "D": pabrik("D"),
    })
    with pytest.raises(chatbot.SemuaModelGagal):
        tanya("Halo", model_pilihan="C")
    assert urutan == ["C", "A", "B"]


def test_semua_model_punya_pabrik_yang_menerima_effort():
    for nama, pabrik in chatbot.DAFTAR_MODEL.items():
        assert callable(pabrik), nama
    assert set(chatbot.LEVEL_EFFORT) == {"Cepat", "Seimbang", "Teliti"}
    assert chatbot.EFFORT_BAWAAN in chatbot.LEVEL_EFFORT


# ---------- Artifact untuk grafik ----------

ANGGARAN_BIASA = {
    "alat": "susun_anggaran",
    "args": {"pemasukan": 1_500_000, "biaya_bulanan": [600_000], "biaya_harian": [20_000]},
}


def test_artifact_alat_diteruskan_ke_metadata_jawaban(monkeypatch):
    model = model_palsu(ANGGARAN_BIASA, "Sisa Rp300.000.\n\nPenjelasan.")
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": lambda effort=None: model})

    jawaban, _ = tanya("Susun anggaranku")

    artifact = jawaban.response_metadata["alat"][0]["artifact"]
    assert artifact["jenis"] == "anggaran" and artifact["biaya_wajib"] == 1_200_000
    json.dumps(jawaban.response_metadata["alat"])  # harus bisa disimpan di browser


def test_alat_tanpa_grafik_punya_artifact_kosong(monkeypatch):
    salah = {"alat": "susun_anggaran", "args": {"pemasukan": 0, "biaya_bulanan": [1]}}
    model = model_palsu(salah, "Datanya belum benar.")
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": lambda effort=None: model})

    jawaban, _ = tanya("Susun anggaranku")

    assert jawaban.response_metadata["alat"][0]["artifact"] is None


def test_alat_pembanding_terdaftar_dan_instruksi_menyebut_grafik():
    assert "bandingkan_pinjaman" in [a.name for a in chatbot.SEMUA_ALAT]
    instruksi = chatbot.SYSTEM_MESSAGE.text
    assert "grafik" in instruksi and "bandingkan_pinjaman" in instruksi
