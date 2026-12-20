"""SakuCerdas, chatbot keuangan mahasiswa. Jalankan: python -m streamlit run app.py"""

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage

import penyimpanan
import tampilan
from chatbot import DAFTAR_MODEL, EFFORT_BAWAAN, LEVEL_EFFORT, SemuaModelGagal, tanya_chatbot

load_dotenv()  # baca API key dari file .env

CONTOH_PERTANYAAN = {
    "Susun anggaranku": "Uang bulananku 1,5 juta, kos 600 ribu, makan 20 ribu per hari. "
                        "Bantu susun anggaran.",
    "Apa itu dana darurat?": "Apa itu dana darurat dan berapa jumlah idealnya untuk mahasiswa?",
    "Hitung biaya pinjol": "Pinjam 1 juta, bunga 0,3% per hari selama 30 hari. "
                           "Total bayarnya berapa?",
    "Cek izin pinjol": "Apakah AdaKami berizin OJK?",
}

MODEL_BAWAAN = "Otomatis"
KETERANGAN_MODEL = {
    "Otomatis": "Memakai model yang tersedia, dengan cadangan",
    "Gemini 3.1 Flash-Lite": "Cepat dan ringan",
    "GPT-OSS 120B (Groq)": "Model besar, jawaban rapi",
    "Gemini 3.8 Flash": "Lebih canggih, tapi sering sibuk",
    "Gemini 3.5 Flash": "Bisa lambat atau sibuk",
    "GPT-OSS 20B (Groq)": "Paling cepat",
    "Qwen3.8 27B (Groq)": "Alternatif lain di Groq",
}
KETERANGAN_EFFORT = {
    "Cepat": "Jawaban secepatnya",
    "Seimbang": "Berpikir sebentar sebelum menjawab",
    "Teliti": "Berpikir lebih lama untuk soal rumit",
}


# ---------- Data percakapan ----------

def chat_aktif():
    """Percakapan yang sedang dibuka."""
    return st.session_state["daftar_chat"][st.session_state["id_aktif"]]


def buat_chat():
    """Buka percakapan baru yang masih kosong."""
    st.session_state["id_terakhir"] = st.session_state.get("id_terakhir", 0) + 1
    tutup_menu()
    # Chat baru memakai model dan effort yang terakhir dipakai.
    sebelumnya = st.session_state["daftar_chat"].get(st.session_state.get("id_aktif"), {})
    st.session_state["daftar_chat"][st.session_state["id_terakhir"]] = {
        "judul": "", "pesan": [], "pin": False, "arsip": False,
        "model": sebelumnya.get("model", MODEL_BAWAAN),
        "effort": sebelumnya.get("effort", EFFORT_BAWAAN),
    }
    st.session_state["id_aktif"] = st.session_state["id_terakhir"]


def buka_chat(id_chat):
    st.session_state["id_aktif"] = id_chat
    tutup_menu()


def tutup_menu():
    st.session_state.pop("menu_chat", None)


def ganti_menu(id_chat):
    """Buka menu opsi sebuah percakapan di sidebar, atau tutup kalau sudah terbuka."""
    if st.session_state.get("menu_chat") == id_chat:
        tutup_menu()
    else:
        st.session_state["menu_chat"] = id_chat


def sematkan_chat(id_chat):
    chat = st.session_state["daftar_chat"][id_chat]
    chat["pin"] = not chat["pin"]
    tutup_menu()


def arsipkan_chat(id_chat):
    """Pindahkan percakapan ke arsip, atau keluarkan lagi dari arsip."""
    chat = st.session_state["daftar_chat"][id_chat]
    chat["arsip"] = not chat["arsip"]
    chat["pin"] = False
    tutup_menu()
    if chat["arsip"] and id_chat == st.session_state["id_aktif"]:
        buat_chat()


def mulai_ubah_nama(id_chat, tempat):
    """Ganti nama dilakukan di sidebar atau di judul percakapan, sesuai tempat menu dibuka."""
    st.session_state["ubah_nama"] = (tempat, id_chat)
    tutup_menu()


def simpan_nama(id_chat, tempat):
    nama = st.session_state[f"nama_{tempat}_{id_chat}"].strip()
    if nama:
        st.session_state["daftar_chat"][id_chat]["judul"] = nama[:60]
    st.session_state.pop("ubah_nama", None)


def batal_ubah_nama():
    st.session_state.pop("ubah_nama", None)


def ubah_pilihan(id_chat):
    """Simpan model dan effort yang dipilih untuk percakapan ini saja."""
    chat = st.session_state["daftar_chat"][id_chat]
    chat["model"] = st.session_state[f"model_{id_chat}"]
    chat["effort"] = st.session_state[f"effort_{id_chat}"]


def hapus_chat(id_chat):
    del st.session_state["daftar_chat"][id_chat]
    tutup_menu()
    if st.session_state.get("ubah_nama", (None, None))[1] == id_chat:
        batal_ubah_nama()
    if id_chat == st.session_state["id_aktif"]:
        buat_chat()


def tambah_pertanyaan(teks):
    """Simpan pertanyaan baru, lalu tandai bahwa pertanyaan itu perlu dijawab."""
    chat = chat_aktif()
    chat["judul"] = chat["judul"] or teks[:60]
    chat["pesan"].append(HumanMessage(teks))
    st.session_state["perlu_dijawab"] = True


def kirim_dari_kotak():
    tambah_pertanyaan(st.session_state["kotak_tulis"])
    st.session_state["dari_kotak"] = True


def ulangi():
    """Hapus jawaban terakhir (kalau ada), lalu jawab lagi."""
    pesan = chat_aktif()["pesan"]
    if isinstance(pesan[-1], AIMessage):
        pesan.pop()
    st.session_state["perlu_dijawab"] = True


# ---------- Bagian halaman ----------

def tombol_menu(label, ikon, kunci, aksi, args, tempat):
    # Menu yang sama dipakai di sidebar dan di judul percakapan, jadi kuncinya dibedakan.
    awalan = "" if tempat == "sidebar" else "h"
    st.button(
        label, key=f"{awalan}{kunci}_{args[0]}", icon=ikon, type="tertiary", width="stretch",
        on_click=aksi, args=args,
    )


def isi_menu(id_chat, chat, tempat):
    """Pilihan untuk satu percakapan: sematkan, ganti nama, arsipkan, hapus."""
    if not chat["arsip"]:
        tombol_menu(
            "Lepas sematan" if chat["pin"] else "Sematkan",
            ":material/keep_off:" if chat["pin"] else ":material/keep:",
            "pin", sematkan_chat, (id_chat,), tempat,
        )
    tombol_menu("Ganti nama", ":material/edit:", "nama", mulai_ubah_nama, (id_chat, tempat), tempat)
    tombol_menu(
        "Keluarkan dari arsip" if chat["arsip"] else "Arsipkan",
        ":material/unarchive:" if chat["arsip"] else ":material/archive:",
        "arsip", arsipkan_chat, (id_chat,), tempat,
    )
    tombol_menu("Hapus", ":material/delete:", "hapus", hapus_chat, (id_chat,), tempat)


def kolom_ubah_nama(id_chat, chat, tempat):
    """Kotak ganti nama dengan tombol simpan dan batal."""
    with st.form(f"form_nama_{tempat}_{id_chat}", border=False, clear_on_submit=False):
        with st.container(horizontal=tempat == "header", gap="xsmall", vertical_alignment="center"):
            st.text_input(
                "Nama percakapan", value=chat["judul"], max_chars=60,
                key=f"nama_{tempat}_{id_chat}", label_visibility="collapsed",
                width=280 if tempat == "header" else "stretch",
            )
            with st.container(horizontal=True, gap="xsmall"):
                st.form_submit_button(
                    "Simpan", icon=":material/check:", type="primary", on_click=simpan_nama,
                    args=(id_chat, tempat),
                )
                st.form_submit_button("Batal", type="tertiary", on_click=batal_ubah_nama)


def baris_riwayat(id_chat, chat):
    """Satu percakapan di sidebar. Menu opsinya terbuka di bawah barisnya, jadi tidak keluar sidebar."""
    if st.session_state.get("ubah_nama") == ("sidebar", id_chat):
        kolom_ubah_nama(id_chat, chat, "sidebar")
        return

    aktif = id_chat == st.session_state["id_aktif"]
    with st.container(key=f"item_{id_chat}"):
        with st.container(horizontal=True, wrap=False, gap="xxsmall"):
            st.button(
                chat["judul"], key=f"buka_{id_chat}", type="secondary" if aktif else "tertiary",
                width="stretch", on_click=buka_chat, args=(id_chat,),
            )
            st.button(
                "", key=f"menu_{id_chat}", icon=":material/more_horiz:", type="tertiary",
                help="Opsi", on_click=ganti_menu, args=(id_chat,),
            )
        # Panel ini melayang di atas riwayat di bawahnya (diatur di gaya.css), tidak mendorongnya.
        if st.session_state.get("menu_chat") == id_chat:
            with st.container(key=f"panel_{id_chat}"):
                isi_menu(id_chat, chat, "sidebar")


def tampilkan_sidebar():
    """Tombol chat baru dan riwayat. Disematkan di paling atas, arsip di paling bawah."""
    with st.sidebar:
        st.button(
            "Chat baru", key="chat_baru", icon=":material/edit_square:",
            type="tertiary", width="stretch", on_click=buat_chat,
        )

        # Yang terbaru di atas.
        riwayat = [(i, c) for i, c in reversed(st.session_state["daftar_chat"].items()) if c["pesan"]]
        for judul, disematkan in ((":material/push_pin: Disematkan", True), ("Riwayat", False)):
            kelompok = [(i, c) for i, c in riwayat if not c["arsip"] and c["pin"] == disematkan]
            if kelompok:
                st.caption(judul)
            for id_chat, chat in kelompok:
                baris_riwayat(id_chat, chat)

        arsip = [(i, c) for i, c in riwayat if c["arsip"]]
        if arsip:
            with st.expander(f"Diarsipkan ({len(arsip)})", icon=":material/archive:"):
                for id_chat, chat in arsip:
                    baris_riwayat(id_chat, chat)


def tampilkan_pilihan_model(chat):
    """Pilihan model dan effort, dua tombol terpisah di bawah kotak tulis. Per percakapan."""
    id_chat = st.session_state["id_aktif"]
    pilihan_model = [MODEL_BAWAAN, *DAFTAR_MODEL]
    if chat["model"] not in pilihan_model:  # model sudah tidak ada
        chat["model"] = MODEL_BAWAAN
    if chat["effort"] not in LEVEL_EFFORT:
        chat["effort"] = EFFORT_BAWAAN

    with st.container(horizontal=True, gap="xsmall", key="pilihan_model"):
        with st.popover(chat["model"], icon=":material/smart_toy:", type="tertiary", key="popover_model"):
            st.radio(
                "Model", pilihan_model, index=pilihan_model.index(chat["model"]),
                key=f"model_{id_chat}", on_change=ubah_pilihan, args=(id_chat,),
            )
            st.caption(KETERANGAN_MODEL.get(chat["model"], ""))
        with st.popover(chat["effort"], icon=":material/psychology:", type="tertiary", key="popover_effort"):
            st.radio(
                "Effort", list(LEVEL_EFFORT), index=list(LEVEL_EFFORT).index(chat["effort"]),
                key=f"effort_{id_chat}", on_change=ubah_pilihan, args=(id_chat,),
            )
            st.caption(KETERANGAN_EFFORT[chat["effort"]])


def tampilkan_judul_chat(chat):
    """Judul percakapan dan menu opsinya, tetap di atas halaman."""
    id_chat = st.session_state["id_aktif"]
    with st.container(
        key="judul_chat", horizontal=True, wrap=False, gap="xxsmall", vertical_alignment="center"
    ):
        if st.session_state.get("ubah_nama") == ("header", id_chat):
            kolom_ubah_nama(id_chat, chat, "header")
            return
        st.text(chat["judul"], width="content")
        # Kunci ikut berubah saat status percakapan berubah, supaya menu yang terbuka ikut tertutup.
        kunci = f"opsi_judul_{id_chat}_{int(chat['pin'])}{int(chat['arsip'])}"
        with st.popover("", icon=":material/more_horiz:", type="tertiary", key=kunci):
            isi_menu(id_chat, chat, "header")


def komposer(chat):
    """Kotak tulis dan pilihan model dalam satu wadah (bentuknya diatur di gaya.css)."""
    with st.container(key="komposer"):
        kotak_tulis()
        tampilkan_pilihan_model(chat)


def kotak_tulis():
    st.chat_input(
        "Tanya soal keuanganmu", key="kotak_tulis", submit_mode="stop", on_submit=kirim_dari_kotak
    )


def tampilkan_layar_awal():
    """Sapaan, kotak tulis di tengah, dan contoh pertanyaan."""
    with st.container(key="sapaan"):
        st.title("Mau atur keuangan apa hari ini?", anchor=False)
        komposer(chat_aktif())
        with st.container(horizontal=True, horizontal_alignment="center"):
            for nomor, (label, pertanyaan) in enumerate(CONTOH_PERTANYAAN.items()):
                st.button(
                    label, key=f"contoh_{nomor}", on_click=tambah_pertanyaan, args=(pertanyaan,)
                )


def tampilkan_percakapan(chat):
    """Semua pesan dalam percakapan, dengan kotak tulis di bawah."""
    for nomor, pesan in enumerate(chat["pesan"]):
        kunci = f"{st.session_state['id_aktif']}_{nomor}"
        if isinstance(pesan, HumanMessage):
            tampilan.tampilkan_pertanyaan(pesan.text, kunci)
        else:
            terakhir = nomor == len(chat["pesan"]) - 1
            tampilan.tampilkan_jawaban(pesan, kunci)
            tampilan.tampilkan_aksi(pesan, kunci, terakhir, ulangi)

    with st.bottom:
        komposer(chat)
        with st.container(key="catatan"):
            st.caption(
                "SakuCerdas bisa salah dan bukan penasihat keuangan. "
                "Jangan tulis PIN, password, atau nomor rekening."
            )


def jawab(chat):
    """Tampilkan jawaban kata demi kata sambil menyimpannya ke riwayat.

    Jawaban disimpan di setiap langkah, jadi tidak hilang kalau pengguna menekan stop.
    """
    riwayat = list(chat["pesan"])
    posisi = len(riwayat)  # tempat jawaban baru di dalam chat["pesan"]
    teks = ""

    with st.container(key="ai_sementara"):
        status = st.empty()
        wadah = st.empty()
        # Kotak tulis hanya punya tombol stop kalau pertanyaannya dikirim dari sana.
        if not st.session_state.pop("dari_kotak", False):
            st.button("Hentikan", key="hentikan", icon=":material/stop_circle:", type="tertiary")

    try:
        for jenis, isi in tanya_chatbot(riwayat, chat["model"], chat["effort"]):
            if jenis == "teks":
                teks += isi
                chat["pesan"][posisi:] = [AIMessage(teks)]
                status.empty()
                wadah.markdown(tampilan.rapikan(teks))
            elif jenis == "selesai":
                chat["pesan"][posisi:] = [isi]
            else:  # model baru mulai atau sedang memakai alat
                teks = ""
                wadah.empty()
                label = tampilan.LABEL_ALAT.get(isi, "Berpikir")
                status.markdown(f":shimmer[{label}...]")
    except SemuaModelGagal as error:
        chat["pesan"][posisi:] = []
        st.session_state["error"] = str(error)


# ---------- Alur utama ----------

st.set_page_config(page_title="SakuCerdas", page_icon=":material/savings:")
tampilan.pasang_gaya()

# Nama aplikasi ada di header sidebar, di samping tombol sembunyikan sidebar (diatur di gaya.css).

# Riwayat dibaca dari browser sekali per sesi, lalu disimpan lagi setiap halaman digambar.
sudah_dimuat = "daftar_chat" in st.session_state
dari_browser = penyimpanan.sinkronkan(
    penyimpanan.ke_teks(st.session_state["daftar_chat"]) if sudah_dimuat else None
)
if not sudah_dimuat:
    if dari_browser is None:
        st.stop()  # browser belum mengirim isinya
    st.session_state["daftar_chat"] = penyimpanan.dari_teks(dari_browser) if dari_browser else {}
    st.session_state["id_terakhir"] = max(st.session_state["daftar_chat"], default=0)
    buat_chat()

tampilkan_sidebar()
chat_sekarang = chat_aktif()

if chat_sekarang["pesan"]:
    tampilkan_judul_chat(chat_sekarang)

layar_awal = st.empty()
if not chat_sekarang["pesan"]:
    with layar_awal.container():
        tampilkan_layar_awal()
    st.stop()
layar_awal.empty()  # hapus sapaan begitu percakapan dimulai

tampilkan_percakapan(chat_sekarang)

if st.session_state.pop("perlu_dijawab", False):
    jawab(chat_sekarang)
    st.rerun()  # gambar ulang supaya tombol aksi muncul

if isinstance(chat_sekarang["pesan"][-1], HumanMessage):
    if "error" in st.session_state:
        st.error(st.session_state.pop("error"))
    else:
        st.info("Jawaban dihentikan.")
    st.button("Coba lagi", key="ulangi", icon=":material/refresh:", on_click=ulangi)
