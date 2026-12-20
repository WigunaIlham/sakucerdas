"""Riwayat percakapan disimpan di browser (localStorage), bukan di server.

Dengan begitu riwayat tidak hilang saat halaman dimuat ulang, dan percakapan satu pengguna
tidak bisa dilihat pengguna lain di aplikasi yang sama.
"""

import json

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, messages_from_dict, messages_to_dict

BATAS_CHAT = 50  # percakapan paling lama yang tidak disematkan dibuang kalau lebih dari ini

# Jembatan ke localStorage. Kalau `simpan` kosong, komponen membaca isi browser dan
# mengirimnya ke Python. Kalau `simpan` berisi teks, komponen menuliskannya ke browser.
_komponen = st.components.v2.component(
    "penyimpanan_riwayat",
    js="""
        export default function({ data, setStateValue }) {
            const kunci = "sakucerdas_riwayat";
            try {
                if (data.simpan === null) {
                    setStateValue("isi", localStorage.getItem(kunci) || "");
                } else {
                    localStorage.setItem(kunci, data.simpan);
                }
            } catch (error) {
                // Browser memblokir penyimpanan: aplikasi tetap jalan tanpa riwayat tersimpan.
                if (data.simpan === null) setStateValue("isi", "");
            }
        }
    """,
)


def sinkronkan(simpan):
    """Pasang jembatan ke browser.

    Mengembalikan isi localStorage ("" kalau kosong), atau None selama browser belum menjawab.
    """
    hasil = _komponen(key="penyimpanan", data={"simpan": simpan}, on_isi_change=lambda: None)
    return hasil.isi


def ke_teks(daftar_chat):
    """Ubah semua percakapan yang ada isinya menjadi teks JSON."""
    chat = [
        {
            "id": id_chat,
            "judul": isi["judul"],
            "pin": isi["pin"],
            "arsip": isi["arsip"],
            "model": isi["model"],
            "effort": isi["effort"],
            "pesan": messages_to_dict(isi["pesan"]),
        }
        for id_chat, isi in daftar_chat.items()
        if isi["pesan"]
    ]
    # Yang disematkan selalu disimpan. Sisanya dibatasi, yang terbaru dipertahankan.
    sisa = BATAS_CHAT
    tersimpan = []
    for item in reversed(chat):
        if item["pin"]:
            tersimpan.append(item)
        elif sisa > 0:
            tersimpan.append(item)
            sisa -= 1
    return json.dumps({"versi": 1, "chat": tersimpan[::-1]}, default=str)


def dari_teks(teks):
    """Baca teks JSON dari browser menjadi {id: percakapan}. Isi yang rusak diabaikan."""
    try:
        daftar = json.loads(teks)["chat"]
    except Exception as error:  # isi localStorage bisa diubah atau rusak
        print(f"Riwayat di browser tidak terbaca: {type(error).__name__}")
        return {}

    hasil = {}
    for item in daftar:
        try:
            pesan = [
                p for p in messages_from_dict(item["pesan"])
                if isinstance(p, (HumanMessage, AIMessage))
            ]
            if pesan:
                hasil[int(item["id"])] = {
                    "judul": str(item["judul"]),
                    "pin": bool(item["pin"]),
                    "arsip": bool(item.get("arsip", False)),
                    "model": str(item["model"]),
                    "effort": str(item["effort"]),
                    "pesan": pesan,
                }
        except Exception as error:
            print(f"Satu percakapan dilewati: {type(error).__name__}")
    return hasil
