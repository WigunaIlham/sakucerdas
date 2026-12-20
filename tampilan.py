"""Potongan tampilan yang dipakai app.py: gaya, pesan, sumber, dan tombol aksi."""

import csv
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

import grafik

FOLDER = Path(__file__).parent
FILE_NILAI = FOLDER / "nilai_jawaban.csv"

# Nama alat yang ditampilkan ke pengguna
LABEL_ALAT = {
    "cari_dokumen": "Mencari di dokumen",
    "cari_web_resmi": "Mencari di situs resmi",
    "susun_anggaran": "Menyusun anggaran",
    "hitung_setoran_tabungan": "Menghitung setoran tabungan",
    "hitung_lama_menabung": "Menghitung lama menabung",
    "hitung_pinjol_harian": "Menghitung biaya pinjaman",
    "hitung_cicilan_flat": "Menghitung cicilan",
    "cek_izin_pinjol": "Memeriksa izin pinjol",
}

# Streamlit belum punya tombol salin, jadi dibuat dengan sedikit JavaScript.
tombol_salin = st.components.v2.component(
    "tombol_salin",
    html="<button title='Salin jawaban'>Salin</button>",
    css="""
        button {
            border: 0; background: none; cursor: pointer; padding: 0.35rem 0.6rem;
            border-radius: 0.5rem; font: 0.85rem var(--st-font); color: var(--st-text-color);
        }
        button:hover { background: var(--st-secondary-background-color); }
        button:focus-visible { outline: 2px solid var(--st-primary-color); }
    """,
    js="""
        export default function({ parentElement, data }) {
            const tombol = parentElement.querySelector("button");
            tombol.onclick = async () => {
                await navigator.clipboard.writeText(data);
                tombol.textContent = "Tersalin";
                setTimeout(() => { tombol.textContent = "Salin"; }, 1500);
            };
        }
    """,
)


def pasang_gaya():
    """Pasang CSS dari gaya.css."""
    st.html(f"<style>{(FOLDER / 'gaya.css').read_text(encoding='utf-8')}</style>")


def tampilkan_pertanyaan(teks, nomor):
    """Pesan pengguna: gelembung di kanan."""
    with st.container(key=f"user_{nomor}", horizontal_alignment="right"):
        st.text(teks, width="content")


def rapikan(teks):
    """Amankan tanda $ supaya tidak dibaca sebagai rumus matematika."""
    return teks.replace("$", r"\$")


def ambil_sumber(alat_dipakai):
    """Ambil link sumber dan judulnya dari hasil pencarian, tanpa link ganda."""
    sumber = {}
    for alat in alat_dipakai:
        if alat["nama"] not in ("cari_dokumen", "cari_web_resmi"):
            continue
        judul = ""
        for baris in alat["hasil"].splitlines():
            if baris.startswith("## "):
                judul = baris.removeprefix("## ")
            elif baris.startswith("https://"):
                sumber.setdefault(baris, judul)
    return sumber


def pecah_kesimpulan(teks):
    """Paragraf pertama adalah kesimpulan, sisanya penjelasan."""
    kesimpulan, _, penjelasan = teks.partition("\n\n")
    return kesimpulan, penjelasan


def tampilkan_jawaban(pesan, nomor):
    """Jawaban AI lengkap: proses, kesimpulan, grafik, lalu penjelasan."""
    alat_dipakai = pesan.response_metadata.get("alat", [])
    artifact = [alat.get("artifact") for alat in alat_dipakai]
    with st.container(key=f"ai_{nomor}"):
        if alat_dipakai:
            with st.expander(f"Memakai {len(alat_dipakai)} alat", icon=":material/build:"):
                for alat in alat_dipakai:
                    st.markdown(f"**{LABEL_ALAT.get(alat['nama'], alat['nama'])}**")
                    st.text(alat["hasil"])

        if not any(grafik.buat_grafik(a) for a in artifact):
            st.markdown(rapikan(pesan.text))
            return
        kesimpulan, penjelasan = pecah_kesimpulan(pesan.text)
        st.markdown(rapikan(kesimpulan))
        for a in artifact:
            grafik.tampilkan_grafik(a)
        if penjelasan:
            st.markdown(rapikan(penjelasan))


def simpan_nilai(nilai, model):
    """Catat suka atau tidak suka. Isi percakapan tidak ikut disimpan."""
    with open(FILE_NILAI, "a", newline="", encoding="utf-8") as file:
        waktu = datetime.now().isoformat(timespec="seconds")
        csv.writer(file).writerow([waktu, "suka" if nilai == 1 else "tidak suka", model])


def tampilkan_aksi(pesan, nomor, terakhir, saat_ulangi):
    """Baris tombol di bawah jawaban: salin, nilai, buat ulang, dan sumber."""
    model = pesan.response_metadata.get("model", "")
    with st.container(horizontal=True, vertical_alignment="center", key=f"aksi_{nomor}"):
        tombol_salin(data=pesan.text, key=f"salin_{nomor}", width="content")

        kunci_nilai = f"nilai_{nomor}"
        st.feedback(
            "thumbs",
            key=kunci_nilai,
            on_change=lambda: simpan_nilai(st.session_state[kunci_nilai], model),
        )
        if terakhir:
            st.button(
                "", key="ulangi", icon=":material/refresh:", help="Buat ulang jawaban",
                type="tertiary", on_click=saat_ulangi,
            )
        sumber = ambil_sumber(pesan.response_metadata.get("alat", []))
        if sumber:
            with st.popover(f"{len(sumber)} sumber", type="tertiary"):
                for link, judul in sumber.items():
                    situs = urlparse(link).hostname.removeprefix("www.")
                    st.markdown(f"[{judul}]({link})  \n:small[:gray[{situs}]]")
        if model:
            st.caption(model)
