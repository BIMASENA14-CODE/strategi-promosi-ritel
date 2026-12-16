# Memo: Anggaran Promosi Tahun Depan

**Untuk:** Direksi, Tim Perencanaan, Tim Komersial, Tim Marketing
**Dari:** Bima Sena

## Keputusan yang diminta

1. Pindahkan sebagian diskon ke kategori yang peka harga, **tanpa menambah anggaran**.
2. Jalankan **uji acak** pada kampanye besar berikutnya sebelum anggaran kampanye ditambah.
3. Kirim kupon berdasarkan **peluang ditukar**, bukan besarnya belanja pelanggan.

## Kenapa

**Kampanye terlihat berhasil, tetapi buktinya belum ada.** Penerima kampanye belanja $33,7 lebih banyak per minggu dibanding yang lain. Masalahnya, mereka memang sudah boros sebelum dikirimi. Setelah dibandingkan dengan pelanggan yang mirip, selisihnya $2,4 per minggu. Angka yang hampir sama, $2,2, juga muncul pada minggu-minggu sebelum kampanye dimulai. Jadi kenaikan yang benar-benar berasal dari kampanye bisa saja nol.

**Diskon belum ditempatkan di kategori yang tepat.** Daging sapi didiskon sekitar 19%, padahal pembelinya tidak terlalu peka harga. Susu dan minuman ringan jauh lebih peka.

| Arah | Contoh kategori |
|---|---|
| Diskon ditambah 5% | susu, minuman ringan, jus dingin, pizza beku, telur |
| Diskon dikurangi 5% | daging sapi, roti, ayam, keju, tomat |

## Pilihan anggaran

| Skenario | Anggaran diskon | Perkiraan penjualan | Perkiraan laba kotor |
|---|---|---|---|
| Hemat | turun 5,1% | naik 1,3% | naik 4,4% |
| **Anggaran tetap (disarankan)** | **sama** | **naik 1,6%** | **naik 2,7%** |
| Agresif | naik 5,8% | naik 1,8% | naik 0,4% |

Persentase ini untuk produk rutin di 39 kategori yang dianalisis (penjualan $837 ribu setahun), bukan seluruh toko.

Menambah anggaran hampir tidak menambah hasil. Skenario Hemat layak dipilih kalau target tahun depan adalah laba, bukan penjualan.

Angka laba memakai asumsi margin 30%. Tim Keuangan perlu menggantinya dengan margin asli tiap kategori sebelum rencana ini dijalankan.

## Negosiasi dengan pemasok

Diskon tambahan 10% akan menurunkan laba toko kalau ditanggung sendiri. Supaya laba tidak turun, pemasok perlu menanggung sekitar 59% biaya diskon untuk susu, 60% untuk minuman ringan, dan 85% untuk daging sapi. Daftar lengkapnya ada di `hasil/tableau/porsi_pemasok.csv`.

## Cara memastikan dampak kampanye

Bagi calon penerima kampanye besar secara acak: sebagian dikirimi, sebagian tidak.

| Kenaikan yang ingin dipastikan | Pelanggan per kelompok |
|---|---|
| $2 per minggu | 2.087 |
| $3 per minggu | 928 |
| $4 per minggu | 522 |

Kampanye besar selama ini menjangkau sekitar 1.100 rumah tangga. Kalau dibagi dua, uji itu baru bisa memastikan kenaikan sekitar $4 per minggu. Untuk kenaikan yang lebih kecil, pesertanya harus ditambah.

## Risiko

- Pelanggan bisa pindah ke toko lain kalau diskon dikurangi. Mulai dari beberapa toko dulu dan pantau jumlah kunjungannya.
- Perhitungan ini memakai data 2017 dari satu jaringan toko.
