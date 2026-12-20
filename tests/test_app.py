"""Tes tampilan Streamlit dengan model palsu."""

import pytest
from streamlit.testing.v1 import AppTest

import chatbot
import penyimpanan
import tampilan
from test_chatbot import model_palsu, model_rusak


class BrowserPalsu:
    """Pengganti localStorage: mencatat teks yang disimpan dan menyediakan isi awal."""

    def __init__(self, isi=""):
        self.isi = isi

    def sinkronkan(self, simpan):
        if simpan is not None:
            self.isi = simpan
        return self.isi


@pytest.fixture(autouse=True)
def browser(monkeypatch, tmp_path):
    monkeypatch.setattr(tampilan, "FILE_NILAI", tmp_path / "nilai.csv")
    palsu = BrowserPalsu()
    monkeypatch.setattr(penyimpanan, "sinkronkan", palsu.sinkronkan)
    return palsu


def buka_aplikasi(monkeypatch, *jawaban):
    model = model_palsu(*jawaban)
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": lambda effort=None: model})
    return AppTest.from_file("../app.py", default_timeout=30).run()


def kirim(app, teks):
    app.chat_input[0].set_value(teks).run()
    assert not app.exception


def semua_teks(app):
    return [t.value for t in app.text] + [m.value for m in app.markdown]


def test_percakapan_dua_giliran_tersimpan(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Jawaban satu", "Jawaban dua")
    kirim(app, "Pertanyaan satu")
    kirim(app, "Pertanyaan dua")
    teks = semua_teks(app)
    for isi in ("Pertanyaan satu", "Jawaban satu", "Pertanyaan dua", "Jawaban dua"):
        assert isi in teks


def test_percakapan_baru_lalu_kembali_ke_yang_lama(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Jawaban lama")
    kirim(app, "Pertanyaan lama")
    app.button(key="chat_baru").click().run()
    assert "Jawaban lama" not in semua_teks(app)
    app.button(key="buka_1").click().run()
    assert "Jawaban lama" in semua_teks(app)


def test_hapus_percakapan(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Jawaban")
    kirim(app, "Pertanyaan")
    klik_menu(app, 1, "hapus")
    assert "Jawaban" not in semua_teks(app)
    assert "buka_1" not in [b.key for b in app.button]


def test_tombol_contoh_mengirim_pertanyaan(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Dana darurat adalah...")
    app.button(key="contoh_0").click().run()
    assert "Dana darurat adalah..." in semua_teks(app)


def test_buat_ulang_mengganti_jawaban_terakhir(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Versi A", "Versi B")
    kirim(app, "Halo")
    app.button(key="ulangi").click().run()
    teks = semua_teks(app)
    assert "Versi B" in teks and "Versi A" not in teks


def test_error_tampil_ramah_dan_bisa_dicoba_lagi(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Sudah pulih")
    model_pulih = chatbot.DAFTAR_MODEL
    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": model_rusak})
    kirim(app, "Halo")
    assert "sibuk" in app.error[0].value

    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", model_pulih)
    app.button(key="ulangi").click().run()
    assert "Sudah pulih" in semua_teks(app)
    assert not app.error


def test_link_sumber_diambil_dari_hasil_alat():
    alat = [
        {"nama": "cari_dokumen", "hasil": "## Topik A\nisi\nSumber: OJK\nhttps://ojk.go.id/a\n\n"
                                          "## Topik B\nisi\nSumber: OJK\nhttps://ojk.go.id/a"},
        {"nama": "susun_anggaran", "hasil": "https://bukan-sumber.com"},
    ]
    assert tampilan.ambil_sumber(alat) == {"https://ojk.go.id/a": "Topik A"}


def test_nilai_disimpan_tanpa_isi_percakapan():
    tampilan.simpan_nilai(1, "Gemini")
    isi = tampilan.FILE_NILAI.read_text()
    assert "suka,Gemini" in isi


def klik_menu(app, id_chat, aksi):
    """Buka menu tiga titik sebuah percakapan di sidebar, lalu pilih satu aksi."""
    app.button(key=f"menu_{id_chat}").click().run()
    app.button(key=f"{aksi}_{id_chat}").click().run()
    assert not app.exception


def urutan_riwayat(app):
    return [b.key for b in app.button if b.key.startswith("buka_")]


def test_sematkan_memindahkan_percakapan_ke_paling_atas(monkeypatch):
    app = buka_aplikasi(monkeypatch, "J1", "J2", "J3")
    for pertanyaan in ("Satu", "Dua", "Tiga"):
        kirim(app, pertanyaan)
        app.button(key="chat_baru").click().run()
    assert urutan_riwayat(app) == ["buka_3", "buka_2", "buka_1"]

    klik_menu(app, 1, "pin")
    assert urutan_riwayat(app) == ["buka_1", "buka_3", "buka_2"]

    klik_menu(app, 1, "pin")  # lepas sematan
    assert urutan_riwayat(app) == ["buka_3", "buka_2", "buka_1"]


def test_model_dan_effort_dipilih_per_percakapan(monkeypatch):
    app = buka_aplikasi(monkeypatch, "J1", "J2")
    app.radio(key="model_1").set_value("Gemini").run()
    app.radio(key="effort_1").set_value("Teliti").run()
    kirim(app, "Satu")

    app.button(key="chat_baru").click().run()  # chat baru mewarisi pilihan terakhir
    assert app.radio(key="model_2").value == "Gemini"
    app.radio(key="effort_2").set_value("Cepat").run()
    kirim(app, "Dua")

    app.button(key="buka_1").click().run()
    assert app.radio(key="effort_1").value == "Teliti"
    app.button(key="buka_2").click().run()
    assert app.radio(key="effort_2").value == "Cepat"


def test_pilihan_model_dan_effort_dipakai_saat_menjawab(monkeypatch):
    diterima = []
    model = model_palsu("Halo!")

    def pabrik(effort=None):
        diterima.append(effort)
        return model

    monkeypatch.setattr(chatbot, "DAFTAR_MODEL", {"Gemini": pabrik})
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.radio(key="effort_1").set_value("Teliti").run()
    kirim(app, "Halo")
    assert diterima == ["Teliti"]


def test_riwayat_kembali_setelah_halaman_dimuat_ulang(monkeypatch, browser):
    app = buka_aplikasi(monkeypatch, "Jawaban lama")
    kirim(app, "Pertanyaan lama")
    klik_menu(app, 1, "pin")
    assert browser.isi

    # Halaman dimuat ulang: sesi baru, tapi isi browser sama.
    baru = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not baru.exception
    assert "buka_1" in urutan_riwayat(baru)
    baru.button(key="buka_1").click().run()
    teks = semua_teks(baru)
    assert "Pertanyaan lama" in teks and "Jawaban lama" in teks
    assert baru.session_state["daftar_chat"][1]["pin"] is True
    assert ":material/push_pin: Disematkan" in [c.value for c in baru.sidebar.caption]


def test_riwayat_rusak_di_browser_tidak_membuat_aplikasi_error(browser):
    browser.isi = "{bukan json"
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    assert urutan_riwayat(app) == []


def test_penyimpanan_bolak_balik_dan_batas():
    from langchain_core.messages import AIMessage, HumanMessage
    daftar = {
        i: {"judul": f"c{i}", "pin": i == 1, "arsip": False, "model": "Otomatis", "effort": "Cepat",
            "pesan": [HumanMessage("q"), AIMessage("a", response_metadata={"alat": [{"nama": "x", "hasil": "y"}]})]}
        for i in range(1, penyimpanan.BATAS_CHAT + 6)
    }
    daftar[999] = {"judul": "", "pin": False, "arsip": False, "model": "Otomatis", "effort": "Cepat", "pesan": []}
    pulih = penyimpanan.dari_teks(penyimpanan.ke_teks(daftar))
    assert 999 not in pulih                              # percakapan kosong tidak disimpan
    assert 1 in pulih and pulih[1]["pin"]                # yang disematkan selalu aman
    assert len(pulih) == penyimpanan.BATAS_CHAT + 1      # sisanya dibatasi
    assert pulih[1]["pesan"][1].response_metadata["alat"][0]["hasil"] == "y"
    assert max(pulih) == penyimpanan.BATAS_CHAT + 5      # yang terbaru dipertahankan


def test_ganti_nama_percakapan(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Jawaban")
    kirim(app, "Pertanyaan panjang yang judulnya akan diganti")
    app.button(key="menu_1").click().run()
    app.button(key="nama_1").click().run()
    app.text_input(key="nama_sidebar_1").set_value("  Anggaran kos  ")  # isi form baru terkirim saat Simpan
    app.button[[b.label for b in app.button].index("Simpan")].click().run()
    assert not app.exception
    assert [b.label for b in app.button if b.key == "buka_1"] == ["Anggaran kos"]
    assert "nama_sidebar_1" not in [t.key for t in app.text_input]  # kembali ke tampilan biasa


def test_ganti_nama_kosong_tidak_mengubah_judul(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Jawaban")
    kirim(app, "Judul asli")
    app.button(key="menu_1").click().run()
    app.button(key="nama_1").click().run()
    app.text_input(key="nama_sidebar_1").set_value("   ")
    app.button[[b.label for b in app.button].index("Simpan")].click().run()
    assert [b.label for b in app.button if b.key == "buka_1"] == ["Judul asli"]


def test_arsipkan_dan_keluarkan_dari_arsip(monkeypatch, browser):
    app = buka_aplikasi(monkeypatch, "Jawaban")
    kirim(app, "Pertanyaan")
    klik_menu(app, 1, "pin")
    klik_menu(app, 1, "arsip")
    # Masuk arsip: lepas sematan, dan chat aktif pindah ke chat kosong yang baru.
    assert "Jawaban" not in semua_teks(app)
    assert [e.label for e in app.sidebar.expander] == ["Diarsipkan (1)"]

    # Arsip ikut tersimpan di browser.
    baru = AppTest.from_file("../app.py", default_timeout=30).run()
    assert [e.label for e in baru.sidebar.expander] == ["Diarsipkan (1)"]
    klik_menu(baru, 1, "arsip")
    assert not baru.sidebar.expander
    assert urutan_riwayat(baru) == ["buka_1"]


def test_riwayat_lama_tanpa_kunci_arsip_tetap_terbaca():
    from langchain_core.messages import HumanMessage, messages_to_dict
    lama = {"versi": 1, "chat": [{
        "id": 1, "judul": "Lama", "pin": False, "model": "Otomatis", "effort": "Cepat",
        "pesan": messages_to_dict([HumanMessage("q")]),
    }]}
    import json
    assert penyimpanan.dari_teks(json.dumps(lama))[1]["arsip"] is False


def test_menu_sidebar_hanya_satu_yang_terbuka(monkeypatch):
    app = buka_aplikasi(monkeypatch, "J1", "J2")
    kirim(app, "Satu")
    app.button(key="chat_baru").click().run()
    kirim(app, "Dua")

    app.button(key="menu_1").click().run()
    assert "pin_1" in [b.key for b in app.button]
    app.button(key="menu_2").click().run()
    kunci = [b.key for b in app.button]
    assert "pin_2" in kunci and "pin_1" not in kunci

    app.button(key="menu_2").click().run()  # klik lagi menutup
    assert "pin_2" not in [b.key for b in app.button]


def test_judul_percakapan_tampil_di_atas_chat(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Jawaban")
    assert "hpin_1" not in [b.key for b in app.button]  # chat kosong belum punya judul
    kirim(app, "Pertanyaan yang jadi judul")
    assert "Pertanyaan yang jadi judul" in [t.value for t in app.text]
    assert {"hpin_1", "hnama_1", "harsip_1", "hhapus_1"} <= {b.key for b in app.button}


def test_menu_judul_bisa_sematkan_arsip_dan_hapus(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Jawaban")
    kirim(app, "Pertanyaan")
    app.button(key="hpin_1").click().run()
    assert app.session_state["daftar_chat"][1]["pin"] is True

    app.button(key="harsip_1").click().run()
    assert app.session_state["daftar_chat"][1]["arsip"] is True
    assert app.session_state["daftar_chat"][1]["pin"] is False

    app.button(key="buka_1").click().run()  # arsip dibuka lagi dari sidebar
    app.button(key="hhapus_1").click().run()
    assert 1 not in app.session_state["daftar_chat"]
    assert not app.exception


def test_ganti_nama_dari_judul_tidak_menampilkan_form_ganda(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Jawaban")
    kirim(app, "Judul lama")
    app.button(key="hnama_1").click().run()
    kunci = [t.key for t in app.text_input]
    assert kunci == ["nama_header_1"]  # form hanya muncul di judul, bukan di sidebar

    app.text_input(key="nama_header_1").set_value("Judul baru")
    app.button[[b.label for b in app.button].index("Simpan")].click().run()
    assert app.session_state["daftar_chat"][1]["judul"] == "Judul baru"
    assert [b.label for b in app.button if b.key == "buka_1"] == ["Judul baru"]


# ---------- Grafik ----------

ANGGARAN = {
    "alat": "susun_anggaran",
    "args": {"pemasukan": 1_500_000, "biaya_bulanan": [600_000], "biaya_harian": [20_000]},
}


def urutan_elemen(blok):
    """Jenis elemen di halaman utama berurutan, dari atas ke bawah."""
    hasil = []
    for anak in blok:
        hasil.append(anak.type)
        if hasattr(anak, "children"):
            hasil.extend(urutan_elemen(anak.children.values()))
    return hasil


def tanya_anggaran(monkeypatch):
    app = buka_aplikasi(monkeypatch, ANGGARAN, "Sisa Rp300.000 setiap bulan.\n\nPenjelasannya begini.")
    kirim(app, "Susun anggaranku")
    return app


def test_grafik_tampil_di_antara_kesimpulan_dan_penjelasan(monkeypatch):
    app = tanya_anggaran(monkeypatch)
    assert len(app.get("vega_lite_chart")) == 1
    teks = semua_teks(app)
    assert "Sisa Rp300.000 setiap bulan." in teks and "Penjelasannya begini." in teks
    # Urutan: kesimpulan, judul grafik, grafik, penjelasan.
    kesimpulan = teks.index("Sisa Rp300.000 setiap bulan.")
    judul = teks.index("**Sisa Rp300.000 seluruhnya untuk dana darurat**")
    penjelasan = teks.index("Penjelasannya begini.")
    assert kesimpulan < judul < penjelasan
    jenis = urutan_elemen(app.main)
    assert jenis.index("vega_lite_chart") > jenis.index("markdown")


def test_grafik_tetap_ada_saat_halaman_digambar_ulang_dan_dimuat_ulang(monkeypatch):
    app = tanya_anggaran(monkeypatch)
    app.button(key="chat_baru").click().run()
    app.button(key="buka_1").click().run()  # gambar ulang
    assert len(app.get("vega_lite_chart")) == 1

    baru = AppTest.from_file("../app.py", default_timeout=30).run()  # halaman dimuat ulang
    baru.button(key="buka_1").click().run()
    assert not baru.exception
    assert len(baru.get("vega_lite_chart")) == 1


def test_tidak_ada_grafik_untuk_pertanyaan_konsep_atau_data_tidak_valid(monkeypatch):
    app = buka_aplikasi(monkeypatch, "Dana darurat adalah simpanan.\n\nIni penjelasannya.")
    kirim(app, "Apa itu dana darurat?")
    assert len(app.get("vega_lite_chart")) == 0

    salah = {"alat": "susun_anggaran", "args": {"pemasukan": 0, "biaya_bulanan": [1]}}
    app = buka_aplikasi(monkeypatch, salah, "Datanya belum benar.")
    kirim(app, "Susun anggaranku")
    assert len(app.get("vega_lite_chart")) == 0
    assert "Datanya belum benar." in semua_teks(app)
