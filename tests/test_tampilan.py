"""Tes bagian tampilan yang bisa diperiksa tanpa membuka browser."""

import re
import tomllib
from pathlib import Path

import chatbot
import tampilan

FOLDER = Path(__file__).parent.parent
TEMA = tomllib.loads((FOLDER / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
CSS = (FOLDER / "gaya.css").read_text(encoding="utf-8")


def terang_relatif(warna):
    """Kecerahan relatif sebuah warna #RRGGBB, rumus WCAG."""
    saluran = [int(warna[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4 for s in saluran]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontras(a, b):
    terang, gelap = sorted((terang_relatif(a), terang_relatif(b)), reverse=True)
    return (terang + 0.05) / (gelap + 0.05)


# ---------- Ringkasan alat ----------

def alat(*nama):
    return [{"nama": n, "hasil": "", "artifact": None} for n in nama]


def test_ringkasan_satu_alat_memakai_label_alat():
    assert tampilan.ringkasan_alat(alat("susun_anggaran")) == "Menyusun anggaran"


def test_ringkasan_dua_alat_berbeda_digabung():
    ringkasan = tampilan.ringkasan_alat(alat("cari_dokumen", "hitung_cicilan_flat"))
    assert ringkasan == "Mencari di dokumen dan Menghitung cicilan"


def test_ringkasan_alat_yang_sama_tidak_diulang_dan_banyak_alat_diringkas():
    assert tampilan.ringkasan_alat(alat("cari_dokumen", "cari_dokumen")) == "Mencari di dokumen"
    tiga = alat("cari_dokumen", "susun_anggaran", "cek_izin_pinjol")
    assert tampilan.ringkasan_alat(tiga) == "Mencari di dokumen dan 2 lainnya"


def test_setiap_alat_chatbot_punya_label_untuk_pengguna():
    for tool in chatbot.SEMUA_ALAT:
        assert tool.name in tampilan.LABEL_ALAT, tool.name


# ---------- Tema ----------

def test_tema_terang_dan_gelap_lengkap_dan_satu_warna_aksen():
    for nama in ("light", "dark"):
        tema = TEMA[nama]
        for kunci in ("primaryColor", "backgroundColor", "secondaryBackgroundColor", "textColor"):
            assert re.fullmatch(r"#[0-9A-Fa-f]{6}", tema[kunci]), (nama, kunci)
        assert "sidebar" in tema


def test_teks_dan_aksen_terbaca_di_kedua_mode():
    for nama in ("light", "dark"):
        tema = TEMA[nama]
        assert kontras(tema["textColor"], tema["backgroundColor"]) >= 7, nama  # AAA
        assert kontras(tema["primaryColor"], tema["backgroundColor"]) >= 4.5, nama  # AA


def test_warna_css_sama_dengan_latar_tema():
    """Header dan kotak melayang memakai warna latar yang sama dengan config.toml."""
    terang = re.search(r":root\s*\{[^}]*--latar:\s*(#\w+)", CSS).group(1)
    gelap = re.search(r"prefers-color-scheme: dark\)\s*\{\s*:root\s*\{[^}]*--latar:\s*(#\w+)", CSS).group(1)
    assert terang.lower() == TEMA["light"]["backgroundColor"].lower()
    assert gelap.lower() == TEMA["dark"]["backgroundColor"].lower()


def test_font_sapaan_serif_dan_bukan_font_claude():
    assert re.search(r"\.st-key-sapaan h1\s*\{[^}]*font-family:[^;]*serif", CSS)
    semua = (CSS + str(TEMA)).lower()
    assert "tiempos" not in semua and "styrene" not in semua and "copernicus" not in semua
