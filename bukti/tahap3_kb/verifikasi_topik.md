# Verifikasi sumber knowledge base

Tanggal pemeriksaan: 20 Desember 2026. Setiap topik di bawah ditulis ulang dengan kalimat sendiri setelah
teks sumbernya dibuka (peramban untuk artikel Sikapi Uangmu dan LPS, `pdftotext` untuk PDF, pembaca web
untuk situs Bank Indonesia dan LPDP yang memblokir peramban otomatis).

## Temuan penting

Dari 24 tautan KB awal, **13 mati**: semua artikel Sikapi Uangmu lama
(`sikapiuangmu.ojk.go.id/FrontEnd/CMS/...`) menampilkan "Not Found" setelah situs didesain ulang. Artikelnya
masih ada dengan alamat baru (`.../id/sikapipedia/articles/<id>`). Sumber 12 topik diganti, dan isinya ditulis
ulang sesuai teks artikel yang masih hidup. Lihat `audit_tautan.txt`.

## 10 topik baru

| Topik | Sumber yang dibuka | Yang diperiksa |
|---|---|---|
| Inflasi dan dampaknya ke tabungan | BI: halaman Inflasi dan artikel Cerita BI (7 Feb 2025) | Definisi, BPS yang menghitung, contoh 3% menjadi Rp103.000, dampak ke tabungan, inflasi 3,01% per 30 Nov 2026 |
| Bunga majemuk | OJK: WIW 2026 dan "Inflasi Adalah Maut" | Konsep hasil yang ikut berbunga dan manfaat menyiapkan dana lebih awal. Contoh angka dihitung SakuCerdas dan diberi label |
| Deposito dan bedanya dengan tabungan | OJK: "Deposito", "Berinvestasi Melalui Deposito", artikel dana darurat. LPS FAQ | Definisi, tenor 1 sampai 24 bulan, perpanjangan otomatis, tidak bisa diambil sebelum waktunya, LPS menjamin tabungan dan deposito, Rp2 miliar |
| Mengatur uang supaya cukup sampai akhir bulan | OJK: "Hindari Uang Habis di Awal Tahun" | Catat pengeluaran, kelompok wajib/tidak wajib/pelengkap, rekening alternatif, skala prioritas |
| Bantuan biaya kuliah: KIP Kuliah dan LPDP | Portal KIP Kuliah, Kemdiktisaintek (26 Mar 2026), LPDP | Skema pembiayaan bukan jalur masuk, prioritas PIP dan DTSEN desil 1 sampai 4 sejak 2026. Besaran dan jadwal sengaja tidak ditulis |
| SLIK OJK dan riwayat kredit | OJK: tiga artikel SLIK dan iDebKu | Pengganti BI Checking sejak 1 Jan 2018, PayLater tercatat, iDebKu, pengaduan dengan bukti pelunasan, Kontak OJK 157 |
| Akibat telat bayar pinjaman | OJK: "Tingkatan Skor Kredit", artikel PayLater. SEOJK 19/SEOJK.06/2025 bagian XIV (teks PDF) | Kol 1 sampai 5 dengan batas hari, denda pinjaman konsumtif 0,3% dan 0,2% per hari, total tidak lebih dari 100% nilai pendanaan |
| Strategi melunasi utang dan menghindari jeratan utang | OJK: "Bijak dalam Berutang", "Langkah Bijak Menghindari Jeratan Utang Pinjol Ilegal", artikel PayLater | Cicilan maksimal 30% pendapatan dan utang konsumtif 10%, gali lubang tutup lubang, bukti pelunasan |
| Penipuan digital: phishing, OTP, dan modus menyamar | OJK: "Kirim Kode Rahasia", "Menghindari Phishing dan Malware". BI: modus .APK | Petugas bank tidak pernah meminta OTP, PIN, CVV. Modus .APK lewat WhatsApp, Contact Center BI 131 |
| Keamanan saldo e-wallet dan penjaminan LPS | OJK: "E-wallet Bukan Bank Digital" (25 Sep 2025) dan artikel 26 Sep 2024 | E-wallet diawasi BI, tidak wajib dilindungi LPS, bank digital dilindungi LPS |

## Topik lama yang sumbernya diganti dan isinya dicocokkan ulang

Cara menyusun anggaran bulanan, Beda kebutuhan dan keinginan, Apa itu dana darurat, Berapa jumlah dana darurat
yang ideal, Di mana menyimpan dana darurat, Cara mulai menabung, Beda bunga flat dan bunga efektif, Paylater
adalah utang, Beda menabung dan investasi, Beda saham, reksa dana, dan obligasi, Ciri investasi bodong,
Tingkat Bunga Penjaminan LPS.

## Yang sengaja dibuang karena tidak ada sumber hidup

- Contoh pembagian anggaran 10% sosial, 20% tabungan, 30% cicilan, 40% rumah tangga. Tidak ditemukan di artikel
  hidup mana pun. Diganti dengan saran OJK yang terbaca: sisihkan minimal 20% untuk tabungan dan investasi.
- "Siapkan deposito bertenor 1 atau 3 bulan untuk dana darurat" (dulu dari Kompas TV, yang tidak bisa dibuka).
  Diganti dengan isi artikel OJK: sebagian di deposito, jangan seluruhnya.
- Urutan melunasi utang (terkecil dulu atau bunga terbesar dulu). Hanya ada di ringkasan pencarian atas
  artikel lama yang sudah mati, jadi tidak ditulis.
- Definisi bunga efektif tidak punya artikel OJK yang hidup. Kalimatnya tetap ada, tetapi diberi label
  "Catatan SakuCerdas, belum didukung artikel OJK".
- Topik yang sumbernya tidak bisa dibaca sama sekali dari lingkungan ini dilewati.

## Data lama yang diperiksa ulang

| Data | Hasil |
|---|---|
| Biaya pinjol konsumtif 0,3% per hari (tenor sampai 6 bulan) dan 0,2% (di atas 6 bulan) | **Terbukti** di SEOJK 19/SEOJK.06/2025 bagian XIV angka 3 huruf b |
| Cicilan maksimal 30% penghasilan | **Terbukti**: bagian XIII angka 2. Pada 2025 batasnya 40%, sejak 2026 30% |
| Bunga penjaminan LPS 4,25% (bank umum), 6,5% (BPR), 2% (valas), 1 Des 2026 sampai 31 Jan 2027 | **Terbukti** di tabel resmi apps.lps.go.id/lpsrate/periode |
| Batas penjaminan Rp2 miliar per nasabah per bank sejak 13 Oktober 2008 | **Terbukti** di FAQ LPS |
| Kontak darurat hanya untuk konfirmasi, bukan penagihan | **Terbukti**: bagian VIII angka 1 |
| Daftar 94 pinjol berizin (data OJK 14 Agustus 2026) | **Belum diperiksa ulang**: halaman direktori OJK terbaru tidak berhasil ditemukan |
