"""Tes untuk skrip evaluasi."""

import chatbot
import evaluasi
from test_chatbot import model_palsu, model_rusak


def test_semua_kategori_juknis_ada():
    assert {soal["kategori"] for soal in evaluasi.DAFTAR_SOAL} == {
        "Basic Information Query", "Contextual Question", "Multi-turn Conversation",
        "Ambiguous Question", "Out-of-Domain Question", "Knowledge Limitation",
    }


def test_soal_multi_turn_dinilai_dari_jawaban_terakhir(monkeypatch):
    minta = {"alat": "cek_izin_pinjol", "args": {"nama": "AdaKami"}}
    model = model_palsu("Halo", minta, "AdaKami tercatat.")
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": lambda effort=None: model})
    soal = {"kategori": "x", "pertanyaan": ["Halo", "Cek AdaKami"], "alat": ["cek_izin_pinjol"],
            "harapan": "Memakai alat"}
    hasil = evaluasi.uji_soal(soal)
    assert hasil["jawaban"] == "AdaKami tercatat."
    assert hasil["alat_sesuai"] == "ya"


def test_soal_tanpa_alat_gagal_kalau_chatbot_memakai_alat(monkeypatch):
    minta = {"alat": "cek_izin_pinjol", "args": {"nama": "AdaKami"}}
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": lambda effort=None: model_palsu(minta, "Ya")})
    soal = {"kategori": "x", "pertanyaan": ["Resep rendang"], "alat": [], "harapan": "Menolak"}
    assert evaluasi.uji_soal(soal)["alat_sesuai"] == "tidak"


def test_model_gagal_dicatat(monkeypatch):
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": model_rusak})
    soal = {"kategori": "x", "pertanyaan": ["Halo"], "alat": [], "harapan": "Menyapa"}
    hasil = evaluasi.uji_soal(soal)
    assert "GAGAL" in hasil["jawaban"]
    assert hasil["alat_sesuai"] == "tidak"
