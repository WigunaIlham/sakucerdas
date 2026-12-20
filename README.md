# SakuCerdas

Chatbot literasi keuangan untuk mahasiswa Indonesia. Proyek UAS Sains Data, dikembangkan dari kode awal
chatbot Multazam (Streamlit + Gemini).

## Cara menjalankan (Windows)

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Isi API key di file `.env`, lalu jalankan:

```powershell
python -m streamlit run app.py
```

| API key | Wajib? | Fungsi | Daftar di |
|---|---|---|---|
| `GEMINI_API_KEY` | Ya | Model utama dan embedding untuk RAG | aistudio.google.com |
| `GROQ_API_KEY` | Disarankan | Model cadangan kalau Gemini gagal | console.groq.com |
| `SERPAPI_API_KEY` | Opsional | Pencarian di situs resmi | serpapi.com |

File `.env` sudah masuk `.gitignore`. Jangan ikut dikumpulkan atau diunggah.

Dependensi (`requirements.txt`): `streamlit` untuk tampilan dan grafik (`st.vega_lite_chart`), `langchain`,
`langchain-google-genai`, `langchain-groq`, dan `langchain-text-splitters` untuk agen, model, dan RAG,
`python-dotenv` untuk membaca `.env`, `requests` untuk SerpApi, dan `pytest` untuk tes. Grafik tidak memakai
library tambahan.

## Isi folder

| File | Isi |
|---|---|
| `app.py` | Halaman utama: percakapan, riwayat, pilihan model, dan alur jawaban |
| `tampilan.py`, `gaya.css` | Bentuk pesan, tombol aksi, grafik di jawaban, dan gaya tampilan |
| `chatbot.py` | Instruksi, pilihan model, penyaring saran investasi, dan agen LangChain |
| `alat.py` | Function calling: semua perhitungan, cek izin pinjol, cari web. Mengembalikan teks dan data grafik |
| `grafik.py` | Mengubah data hasil hitungan menjadi grafik (anggaran, tabungan, pinjol, cicilan, perbandingan) |
| `dokumen.py` | RAG: potong dokumen, embedding, vector store yang disimpan ke file, batas skor, cadangan kata kunci |
| `penyimpanan.py` | Menyimpan riwayat di browser (localStorage) supaya tidak hilang saat dimuat ulang |
| `evaluasi.py` | Menguji 12 soal dari 6 kategori juknis |
| `uji_pencarian.py` | Menguji pencarian dokumen dengan 20 pertanyaan dan memilih batas skor |
| `data/` | Knowledge base: 32 topik di 6 file `.md`, dan daftar 94 pinjol berizin OJK |
| `tests/` | Tes otomatis, dijalankan dengan `python -m pytest` |
| `bukti/` | Bukti: screenshot tampilan, audit tautan, hasil uji pencarian, hasil evaluasi |

## Alur kerja

1. Pengguna mengirim pertanyaan.
2. Permintaan saran investasi langsung ditolak, tanpa memanggil model.
3. Agen membaca riwayat percakapan, lalu memilih alat: cari dokumen, hitung, bandingkan pinjaman, cek pinjol,
   atau cari web.
4. Alat hitung mengembalikan teks untuk model dan data angka untuk grafik. Keduanya dibuat dari angka yang
   sama, jadi grafik tidak bisa berbeda dari teks. Model tidak membuat data grafik.
5. Jawaban tampil berurutan: kesimpulan, grafik, penjelasan, lalu sumber. Kalau model pilihan gagal,
   pertanyaan dikirim ke model cadangan.

## Model, effort, dan riwayat

- Model dan effort (Cepat, Seimbang, Teliti) dipilih per percakapan lewat dua tombol di bawah kotak tulis.
  Mode Otomatis memakai Gemini 3.1 Flash-Lite, lalu GPT-OSS 120B (Groq) sebagai cadangan.
- Sidebar berisi riwayat. Menu tiga titik: sematkan, ganti nama, arsipkan, hapus.
- Riwayat disimpan di browser (localStorage), bukan di server.

## Pencarian dokumen (RAG)

Vector store disimpan di `.cache/` dan dibuat ulang otomatis kalau isi `data/` berubah. Hasil pencarian
dengan skor di bawah batas dianggap tidak ditemukan.

| Pengukuran (20 Desember 2026, embedding Gemini asli) | Hasil |
|---|---|
| 20 pertanyaan bergaya mahasiswa, topik yang benar ada di 3 hasil teratas | **20 dari 20** |
| 20 pertanyaan yang lolos batas skor 0,658 | **20 dari 20** |
| Skor teratas pertanyaan yang tidak ada jawabannya (5 soal) | paling tinggi 0,6273 |
| Skor teratas pertanyaan yang ada jawabannya (30 soal) | paling rendah 0,6886 |

Batas 0,658 ada di tengah kedua angka itu. Kalibrasi awal (0,689) terlalu ketat: satu soal berbahasa gaul
berskor 0,6886 dan akan ditolak. Batas digeser, dan ukur ulang kalau data atau model embedding berubah.
Datanya ada di `bukti/tahap3_kb/`.

Semua tautan sumber diaudit dengan peramban sungguhan (`bukti/tahap3_kb/audit_tautan.txt`). Dari 24 tautan
awal, 13 mati karena situs Sikapi Uangmu didesain ulang. Semuanya sudah diganti dan isinya dicocokkan ulang
dengan sumber yang hidup (`bukti/tahap3_kb/verifikasi_topik.md`).

## Evaluasi

`python evaluasi.py --keluaran <file>` menjalankan 12 soal (2 per kategori) dengan model sungguhan.
Hasil mentah ada di `bukti/tahap4_evaluasi/`. Penilaian di bawah adalah hasil membaca jawaban satu per satu
oleh pengembang bantuan AI. Kolom `penilaian` di CSV belum diisi dan perlu diisi penulis.

| Putaran | Pemeriksaan alat otomatis | Penilaian pembacaan |
|---|---|---|
| 1 | 12 dari 12 | 11 sesuai, 1 sebagian |
| 2 (setelah aturan "jangan menambah fakta") | 12 dari 12 | soal 2 membaik, soal 3 dan 5 bermasalah (lihat di bawah) |
| 3 (setelah aturan "kutip angka persis") | 12 dari 12 | 11 sesuai, 1 sesuai sebagian kecil (soal 5) |

Putaran 3: soal 2 sekarang menyertakan catatan bahwa penjelasan bunga efektif belum didukung artikel OJK.
Soal 3, 4, 5, dan 6 semuanya menampilkan grafik, dan angka di teks soal 5 persis seperti hasil alat
(sisa Rp450.000, setoran Rp387.500, uang bebas Rp62.500). Kekurangannya: biaya wajib Rp1.550.000 di soal 5
hanya terlihat di grafik, tidak disebut di teks. Putaran 3 hanya satu kali jalan, jadi belum membuktikan bahwa
model cadangan (GPT-OSS) tidak lagi salah mengutip angka seperti di putaran 2.

Temuan dan penanganannya:

- **Soal 2 (bunga flat dan efektif), putaran 1:** jawaban menambah klaim "biasanya dipakai untuk paylater" yang
  tidak ada di dokumen. Aturan baru di instruksi model melarang menambah fakta di luar hasil alat. Di putaran 2
  klaim itu hilang.
- **Soal 3 (anggaran), putaran 2:** grafik tidak muncul pada satu jalankan. Dua jalankan ulang menghasilkan
  grafik dan jawaban yang cocok dengan hasil alat. Penyebab pastinya belum diketahui.
- **Soal 5 (anggaran multi-turn), putaran 2:** Gemini gagal (RemoteProtocolError) sehingga GPT-OSS menjawab.
  Teksnya menyebut seluruh Rp450.000 masuk dana darurat, padahal hasil alat: setoran Rp387.500 dan uang
  bebas Rp62.500. Aturan "kutip angka persis" sudah ditambahkan, tetapi **belum terbukti memperbaikinya**.
  Pada jalankan ulang, GPT-OSS justru menanyakan data tambahan tanpa memanggil alat.

Harapan soal tidak diubah agar lulus.

## Penanganan error

| Masalah | Yang terjadi |
|---|---|
| API key salah, kuota habis, model sibuk, internet putus | Pindah ke model cadangan. Kalau semua gagal, muncul saran yang sesuai dan tombol Coba lagi |
| Embedding gagal | Pencarian dokumen pindah ke kata kunci |
| Pertanyaan tidak ada di dokumen (skor di bawah batas) | Alat menjawab "tidak ditemukan", model diminta mengakuinya |
| File vector store rusak atau usang | Dibuat ulang otomatis |
| Data hitungan tidak masuk akal | Alat menolak, tanpa grafik, lalu model meminta data yang benar |
| Pencarian web gagal atau key kosong | Chatbot mengarahkan ke situs resmi |
| Riwayat atau data grafik di browser rusak | Bagian yang rusak dilewati, aplikasi tidak error |
| Jawaban dihentikan | Bagian yang sudah tertulis tetap tersimpan |

## Sumber angka penting

| Angka di kode atau dokumen | Sumber |
|---|---|
| Literasi 69,57% dan inklusi 93,61%; mahasiswa 62,72% dan 92,76% | SNLIK 2026 (OJK, LPS, BPS) |
| Cicilan maksimal 30% penghasilan sejak 2026 (40% pada 2025) | SEOJK 19/SEOJK.06/2025 bagian XIII angka 2 |
| Biaya pinjol konsumtif maksimal 0,3% per hari (tenor sampai 6 bulan) atau 0,2% (di atas 6 bulan) | SEOJK 19/SEOJK.06/2025 bagian XIV |
| Denda dan manfaat ekonomi tidak lebih dari 100% nilai pendanaan | SEOJK 19/SEOJK.06/2025 bagian XIV angka 5 |
| Dana darurat mahasiswa 1 sampai 3 bulan | Edukasi OJK dalam detikFinance, 27 Juli 2025 |
| Bunga penjaminan 4,25%, BPR 6,50%, valas 2,00% | Tabel LPS, 1 Desember 2026 sampai 31 Januari 2027 |
| Penjaminan Rp2 miliar per nasabah per bank | FAQ LPS |
| 94 pinjol berizin | Direktori LPBBTI OJK Agustus 2026 (belum diperiksa ulang) |

## Deploy ke Streamlit Community Cloud

1. Unggah folder ini ke repository GitHub. Pastikan `.env` tidak ikut.
2. Buka share.streamlit.io, pilih repository, dan isi `app.py` sebagai file utama.
3. Di Advanced settings, isi Secrets:

```toml
GEMINI_API_KEY = "isi_key"
GROQ_API_KEY = "isi_key"
SERPAPI_API_KEY = "isi_key"
```

## Keterbatasan

- Riwayat terikat pada browser dan alamat aplikasi. Ganti browser, mode incognito, atau hapus data situs
  berarti riwayat hilang. Dua tab bersamaan bisa saling menimpa riwayat.
- Model gratis kadang sibuk atau kehabisan kuota. Model cadangan bisa kurang konsisten dalam mengutip angka.
- Daftar pinjol adalah data OJK per 14 Agustus 2026. Perbarui `data/pinjol_berizin.csv` dan
  `TANGGAL_DATA_PINJOL` di `alat.py` kalau ada direktori baru.
- Bunga penjaminan LPS di dokumen berlaku sampai 31 Januari 2027.
- Satu bulan dihitung 30 hari. Cicilan hanya memakai bunga flat.
- Definisi bunga efektif belum didukung artikel OJK yang hidup, dan diberi label di dokumen.
- Penyaring investasi memakai pola kata, jadi kalimat yang tidak biasa bisa lolos. Instruksi di
  `chatbot.py` menjadi lapis kedua.
- Tombol kirim tetap di sisi kanan kotak tulis, karena `st.chat_input` tidak bisa memuat widget lain.
