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

## Isi folder

| File | Isi |
|---|---|
| `app.py` | Halaman utama: percakapan, riwayat, pilihan model, dan alur jawaban |
| `penyimpanan.py` | Menyimpan riwayat di browser (localStorage) supaya tidak hilang saat halaman dimuat ulang |
| `tampilan.py`, `gaya.css` | Bentuk pesan, tombol aksi, dan gaya tampilan |
| `evaluasi.py` | Menguji 12 soal dari 6 kategori juknis, hasilnya `hasil_evaluasi.csv` |
| `chatbot.py` | Instruksi, model, penyaring saran investasi, dan agen LangChain |
| `alat.py` | Function calling: semua perhitungan, cek izin pinjol, cari web |
| `dokumen.py` | RAG: potong dokumen, embedding, vector store, dan cadangan kata kunci |
| `data/` | Knowledge base: 3 file `.md` dan daftar 94 pinjol berizin OJK |
| `tests/` | Tes otomatis, dijalankan dengan `python -m pytest` |

## Alur kerja

1. Pengguna mengirim pertanyaan.
2. Permintaan saran investasi langsung ditolak, tanpa memanggil model.
3. Agen membaca riwayat percakapan, lalu memilih alat: cari dokumen, hitung, cek pinjol, atau cari web.
4. Hasil alat dikirim ke model untuk dijelaskan dengan bahasa sederhana.
5. Jawaban tampil bersama alat yang dipakai. Kalau model pilihan gagal, pertanyaan dikirim ke model cadangan.

## Model, effort, dan riwayat

- **Model dan effort dipilih per percakapan** lewat dua tombol terpisah di bawah kotak tulis. Chat baru memakai pilihan terakhir.
  Model: Gemini 3.1 Flash-Lite, GPT-OSS 120B, Gemini 3.8 Flash, Gemini 3.5 Flash, GPT-OSS 20B, dan Qwen3.8 27B.
  Mode Otomatis memakai dua model pertama sebagai pilihan dan cadangan.
- **Effort** (Cepat, Seimbang, Teliti) mengatur seberapa lama model berpikir sebelum menjawab:
  `thinking_level` untuk Gemini, `reasoning_effort` untuk GPT-OSS. Qwen hanya punya mode berpikir atau tidak.
- **Sidebar** berisi riwayat. Nama aplikasi dan tombol sembunyikan sidebar ada di header sidebar. Menu tiga titik
  di setiap percakapan terbuka di dalam sidebar dan berisi: sematkan (muncul di paling atas), ganti nama,
  arsipkan (masuk ke bagian "Diarsipkan" di bawah), atau hapus.
- **Judul percakapan** tetap di atas chat, sejajar dengan nama aplikasi, lengkap dengan menu tiga titik yang sama.
- **Riwayat disimpan di browser** (localStorage), bukan di server, jadi tidak hilang saat halaman dimuat ulang
  dan tidak bisa dilihat pengguna lain. Maksimal 50 percakapan tersimpan, yang disematkan tidak dihitung.

## Pengembangan dari kode awal

| Kode awal (Multazam) | SakuCerdas |
|---|---|
| Domain layanan haji | Domain literasi keuangan mahasiswa |
| Model menjawab dari pengetahuannya sendiri | RAG: 22 topik, semuanya dengan link sumber |
| Tidak ada alat | Function calling: 8 alat |
| Angka berasal dari model | Angka dihitung fungsi Python dan diuji otomatis |
| Satu model | Gemini, dengan Groq sebagai cadangan |
| Tidak ada penyaring | Menolak saran investasi lewat kode dan instruksi |
| Satu percakapan, jawaban muncul sekaligus | Banyak percakapan, jawaban bertahap, stop, dan buat ulang |
| Proses model tidak terlihat | Alat dan sumber yang dipakai bisa dibuka di setiap jawaban |
| Belum ada evaluasi | Tes otomatis dan skrip evaluasi 6 kategori |

## Penanganan error

| Masalah | Yang terjadi |
|---|---|
| API key salah, kuota habis, model sibuk, internet putus | Pindah ke model cadangan. Kalau semua gagal, muncul saran yang sesuai dan tombol Coba lagi |
| Embedding gagal | Pencarian dokumen pindah ke kata kunci |
| Data hitungan tidak masuk akal | Alat menolak, lalu model meminta data yang benar |
| Pencarian web gagal atau key kosong | Chatbot mengarahkan ke situs resmi |
| Jawaban dihentikan | Bagian yang sudah tertulis tetap tersimpan |

## Evaluasi

```powershell
python evaluasi.py
```

Skrip ini memakai kuota API. Baca `hasil_evaluasi.csv`, bandingkan kolom harapan dengan jawaban, lalu isi
kolom penilaian. Nilai suka dan tidak suka dari aplikasi dicatat di `nilai_jawaban.csv` tanpa isi percakapan.

## Deploy ke Streamlit Community Cloud

1. Unggah folder ini ke repository GitHub. Pastikan `.env` tidak ikut.
2. Buka share.streamlit.io, pilih repository, dan isi `app.py` sebagai file utama.
3. Di Advanced settings, isi Secrets:

```toml
GEMINI_API_KEY = "isi_key"
GROQ_API_KEY = "isi_key"
SERPAPI_API_KEY = "isi_key"
```

## Sumber angka penting

| Angka di kode atau dokumen | Sumber |
|---|---|
| Literasi 69,57% dan inklusi 93,61%; mahasiswa 62,72% dan 92,76% | SNLIK 2026 (OJK, LPS, BPS) |
| Cicilan maksimal 30% penghasilan | SEOJK 19/SEOJK.06/2025 bagian XIII |
| Biaya pinjol maksimal 0,3% atau 0,2% per hari | SEOJK 19/SEOJK.06/2025 bagian XIV |
| Dana darurat mahasiswa 1 sampai 3 bulan | Edukasi OJK dalam detikFinance |
| Bunga penjaminan 4,25%, BPR 6,50%, valas 2,00% | LPS, 1 Desember 2026 sampai 31 Januari 2027 |
| 94 pinjol berizin | Direktori LPBBTI OJK Agustus 2026 |

Link lengkap ada di setiap topik dalam folder `data/`.

## Keterbatasan

- Riwayat terikat pada browser dan alamat aplikasi. Ganti browser, mode incognito, atau hapus data situs
  berarti riwayat hilang. Dua tab yang terbuka bersamaan bisa saling menimpa riwayat.
- Model Gemini 3.8 dan 3.5 sering sibuk atau kehabisan kuota gratis. Aplikasi lalu pindah ke model cadangan.
- Daftar pinjol adalah data OJK per 14 Agustus 2026 (terbit 13 November 2026). Perbarui `data/pinjol_berizin.csv` dan
  `TANGGAL_DATA_PINJOL` di `alat.py` kalau ada direktori baru.
- Bunga penjaminan LPS di dokumen berlaku sampai 31 Januari 2027.
- Satu bulan dihitung 30 hari.
- Cicilan hanya memakai bunga flat, belum bunga efektif atau anuitas.
- Penyaring investasi memakai pola kata, jadi kalimat yang tidak biasa bisa lolos. Instruksi di
  `chatbot.py` menjadi lapis kedua.
