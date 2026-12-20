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
    "bandingkan_pinjaman": "Membandingkan pinjaman",
    "cek_izin_pinjol": "Memeriksa izin pinjol",
}

# Streamlit belum punya tombol salin, jadi dibuat dengan sedikit JavaScript.
tombol_salin = st.components.v2.component(
    "tombol_salin",
    html="""
        <button title="Salin jawaban" aria-label="Salin jawaban">
            <svg class="salin" viewBox="0 0 24 24" width="18" height="18" fill="currentColor">
                <path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/>
            </svg>
            <svg class="centang" viewBox="0 0 24 24" width="18" height="18" fill="currentColor" hidden>
                <path d="M9 16.17 4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/>
            </svg>
        </button>
    """,
    css="""
        button {
            display: flex; border: 0; background: none; cursor: pointer; padding: 0.4rem;
            border-radius: 0.5rem; color: var(--st-text-color); opacity: 0.65;
        }
        button:hover { background: var(--st-secondary-background-color); opacity: 1; }
        button:focus-visible { outline: 2px solid var(--st-primary-color); }
        svg[hidden] { display: none; }
    """,
    js="""
        export default function({ parentElement, data }) {
            const tombol = parentElement.querySelector("button");
            const salin = tombol.querySelector(".salin");
            const centang = tombol.querySelector(".centang");
            tombol.onclick = async () => {
                await navigator.clipboard.writeText(data);
                salin.hidden = true;
                centang.hidden = false;
                tombol.setAttribute("aria-label", "Tersalin");
                setTimeout(() => {
                    salin.hidden = false;
                    centang.hidden = true;
                    tombol.setAttribute("aria-label", "Salin jawaban");
                }, 1500);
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


def ringkasan_alat(alat_dipakai):
    """Satu baris ringkasan alat yang dipakai, misalnya "Menyusun anggaran"."""
    label = []
    for alat in alat_dipakai:
        nama = LABEL_ALAT.get(alat["nama"], alat["nama"])
        if nama not in label:
            label.append(nama)
    if len(label) <= 2:
        return " dan ".join(label)
    return f"{label[0]} dan {len(label) - 1} lainnya"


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
            with st.expander(ringkasan_alat(alat_dipakai), icon=":material/build:"):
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
            with st.popover(
                str(len(sumber)), icon=":material/link:", type="tertiary", help=f"{len(sumber)} sumber"
            ):
                for link, judul in sumber.items():
                    situs = urlparse(link).hostname.removeprefix("www.")
                    st.markdown(f"[{judul}]({link})  \n:small[:gray[{situs}]]")
        if model:
            st.caption(model)
