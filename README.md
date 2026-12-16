# Promo Mana yang Benar-Benar Menaikkan Penjualan?

Analisis promosi sebuah jaringan supermarket: apakah kampanye kupon memang menambah belanja pelanggan, kategori mana yang peka harga, dan ke mana anggaran diskon sebaiknya dialihkan.

**Dashboard Tableau:** buka `dashboard/dashboard_promosi.twbx` dengan Tableau Public. Link online: menyusul

![Dampak kampanye](gambar/dampak_kampanye.png)

## Hasil singkat

1. **Penerima kampanye belanja $33,7 lebih banyak per minggu, tetapi hampir semuanya bukan karena kampanye.** Toko memang mengirim kampanye ke pelanggan yang sudah boros. Setelah dibandingkan dengan pelanggan yang mirip, selisihnya tinggal $2,4. Uji plasebo memberi angka yang hampir sama ($2,2), jadi dampaknya belum terbukti.
2. **Kepekaan harga tiap kategori jauh berbeda.** Susu dan minuman ringan paling peka di antara kategori besar (elastisitas sekitar -2). Daging sapi dan roti kurang peka (sekitar -0,7 sampai -0,8).
3. **Dengan anggaran diskon yang sama, penjualan 39 kategori yang dianalisis diperkirakan naik sekitar 1,6%** (selang 1,2% sampai 2,0%) kalau sebagian diskon dipindah ke kategori yang lebih peka harga.
4. **Kupon bisa dikirim ke lebih sedikit orang.** Mengirim ke 20% pelanggan dengan peluang tertinggi sudah menjangkau 60% penukar kupon.

Rekomendasi lengkapnya ada di [memo untuk direksi](dokumen/memo_direksi.md).

## Alur

```mermaid
flowchart LR
    A["1,47 juta transaksi"] --> B["Database dan cek kualitas"]
    B --> C["Segmen pelanggan"]
    B --> D["Dampak kampanye"]
    B --> E["Elastisitas harga"]
    B --> F["Prediksi kupon"]
    E --> G["Alokasi anggaran diskon"]
    C --> H["Dashboard Tableau dan memo"]
    D --> H
    F --> H
    G --> H
```

## Data

[The Complete Journey](https://cran.r-project.org/web/packages/completejourney/vignettes/completejourney.html) dari 84.51°, lisensi CC0. Isinya belanja 2.469 rumah tangga sepanjang 2017, lengkap dengan 27 kampanye, kupon, display toko, dan brosur. Data diambil otomatis lewat paket Python, jadi tidak perlu diunduh manual.

Hasil cek kualitas:
- Tidak ada baris transaksi dobel.
- 4.836 baris transaksi (0,3%) produknya tidak ada di tabel produk, jadi tidak ikut dianalisis.
- `COUPON/MISC ITEMS` dibuang karena isinya campuran bensin dan pos lain.
- Minggu pertama dan terakhir tidak penuh, jadi tidak dipakai untuk perbandingan mingguan.

## Cara kerjanya

**Dampak kampanye.** Pelanggan yang tidak menerima kampanye diberi bobot supaya riwayat belanja, kunjungan, dan diskonnya mirip dengan penerima (doubly robust). Perhitungan yang sama lalu diulang pada 6 minggu sebelum kampanye dimulai. Karena kampanyenya belum ada, hasilnya seharusnya nol. Ternyata tidak, dan itu tanda masih ada perbedaan yang tidak tertangkap data.

**Elastisitas harga.** Setiap produk dibandingkan dengan dirinya sendiri di minggu lain. Display dan brosur ikut diperhitungkan karena sering muncul bersama diskon.

![Elastisitas harga](gambar/elastisitas_harga.png)

**Prediksi kupon.** Model dilatih pada kampanye sebelum Oktober dan diuji pada kampanye sesudahnya. AUC-nya 0,81, sedangkan mengurutkan pelanggan menurut belanja saja hanya 0,59.

![Prediksi kupon](gambar/prediksi_kupon.png)

**Alokasi diskon.** Optimasi memilih apakah diskon tiap kategori ditambah 5%, tetap, atau dikurangi 5%, supaya penjualan paling tinggi tanpa melewati anggaran.

![Rencana diskon](gambar/rencana_diskon.png)

| Skenario | Anggaran diskon | Penjualan | Laba kotor* |
|---|---|---|---|
| Hemat | -5,1% | +1,3% | +4,4% |
| Anggaran tetap | 0,0% | +1,6% | +2,7% |
| Agresif | +5,8% | +1,8% | +0,4% |

Persentase dihitung terhadap 39 kategori yang dianalisis, bukan seluruh toko.

*Laba memakai asumsi margin 30% dan 30% tambahan penjualan cuma pindah dari produk lain. Hasil dengan asumsi lain ada di `hasil/tableau/uji_asumsi.csv`.

## Isi folder

```
sql/               semua query (DuckDB)
src/               kode Python, dijalankan berurutan dari 01 sampai 06
hasil/tableau/     file CSV untuk Tableau
dashboard/         dashboard Tableau
gambar/            grafik untuk README
dokumen/           memo direksi dan panduan dashboard
```

## Menjalankan

```bash
pip install -r requirements.txt
python src/jalankan_semua.py
```

Komputer perlu ruang kosong sekitar 1 GB dan RAM 8 GB, karena tabel promosi berisi hampir 21 juta baris.

## Keterbatasan

- Penerima kampanye tidak dipilih secara acak, jadi dampak kampanye hanya bisa diperkirakan. Cara memastikannya adalah uji acak, ukurannya sudah dihitung di memo.
- Data tidak memuat modal barang dan biaya kirim. Semua angka laba berasal dari asumsi.
- Pelanggan yang pindah ke toko pesaing tidak terlihat. Karena itu perubahan diskon dibatasi 5%.
- Elastisitas dihitung dari produk yang rutin terjual, bukan semua produk.
- Datanya satu jaringan toko di Amerika tahun 2017. Angkanya tidak bisa langsung dipakai untuk toko di Indonesia, tetapi caranya bisa.
