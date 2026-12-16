# Panduan Membuat Dashboard Tableau

Dashboard yang sudah jadi ada di `dashboard/dashboard_promosi.twbx`. Panduan ini dipakai kalau ingin membuat ulang atau mengubahnya sendiri.

Semua file ada di `hasil/tableau/`. Tiap file sudah siap pakai dan tidak perlu digabung.

## Sebelum mulai

1. Buka Tableau Public, pilih **Connect > Text file**, lalu buka file CSV-nya.
2. Cek angka desimalnya. File memakai titik (`0.25`). Kalau terbaca salah karena laptop memakai format Indonesia, klik panah di nama file > **Text File Properties** > **Locale: English (United States)**.
3. Untuk file berikutnya pakai **Data > New Data Source**, supaya tiap file berdiri sendiri.

Kolom yang berisi pecahan (misalnya `ubah_penjualan` = 0.016) diubah lewat **Format > Percentage**.

## Dashboard 1: Ringkasan untuk direksi

| Grafik | File | Cara |
|---|---|---|
| 3 kartu angka: penjualan, laba, anggaran | `skenario.csv` | tarik `ubah_penjualan`, `ubah_laba`, `ubah_anggaran` ke Text, filter `skenario` |
| Tren penjualan mingguan | `kpi_mingguan.csv` | `tanggal_mulai` di Columns (pilih Week), `penjualan` di Rows |
| Penjualan per departemen | `kpi_mingguan.csv` | bar chart, urutkan dari terbesar |

Filter `skenario` tampilkan sebagai pilihan tunggal (Single Value List).

## Dashboard 2: Pelanggan

| Grafik | File | Cara |
|---|---|---|
| Porsi pelanggan dan penjualan | `segmen.csv` | bar berdampingan `persen_pelanggan` dan `persen_penjualan` |
| Sebaran pelanggan | `pelanggan.csv` | scatter `kunjungan` dan `penjualan`, warna `segmen`, Detail `household_id` |
| Kampanye dan belanja | `pelanggan.csv` | `kampanye_diterima` di Columns, rata-rata `penjualan` di Rows |

Pada grafik ketiga beri catatan: "Ini bukan dampak kampanye. Toko memang memilih pelanggan yang sudah boros."

## Dashboard 3: Dampak kampanye

| Grafik | File | Cara |
|---|---|---|
| Selisih mentah, dampak, plasebo | `dampak_per_tipe.csv` | bar `nilai` per `ukuran`, filter `tipe` = Semua |
| Dampak tiap kampanye | `dampak_per_kampanye.csv` | titik `dampak`, garis dari `batas_bawah` ke `batas_atas` |
| Ukuran uji acak | `ukuran_uji_acak.csv` | bar chart |

Cara membuat garis selang: buat calculated field `Lebar Selang` = `[batas_atas] - [batas_bawah]`. Pakai mark **Gantt Bar** dengan `batas_bawah` di Columns dan `Lebar Selang` di Size. Lalu tambahkan `dampak` sebagai dual axis dengan mark **Circle**, dan samakan sumbunya (Synchronize Axis).

Calculated field untuk warna:

```
IF [batas_bawah] > 0 THEN "Naik"
ELSEIF [batas_atas] < 0 THEN "Turun"
ELSE "Belum terbukti"
END
```

## Dashboard 4: Harga dan anggaran diskon

| Grafik | File | Cara |
|---|---|---|
| Peta kategori | `rencana_diskon.csv` | scatter `elastisitas` dan `diskon_sekarang`, ukuran `penjualan_sekarang`, warna `Tindakan` |
| Daftar tindakan | `rencana_diskon.csv` | tabel kategori dengan `ubah_diskon` dan `ubah_penjualan` |
| Porsi pemasok | `porsi_pemasok.csv` | bar `porsi_pemasok_minimal` per kategori |

Calculated field `Tindakan`:

```
IF [ubah_diskon] > 0 THEN "Tambah diskon"
ELSEIF [ubah_diskon] < 0 THEN "Kurangi diskon"
ELSE "Tetap"
END
```

`rencana_diskon.csv` berisi tiga skenario sekaligus, jadi filter `skenario` **wajib** dipasang. Kalau tidak, angkanya terhitung tiga kali.

## Tampilan

- Ukuran: Fixed size, 1200 x 800.
- Warna: biru `#2F6690` untuk yang utama, oranye `#D97B29` untuk pembanding atau peringatan, abu `#9AA5AD` untuk sisanya.
- Judul grafik berisi kesimpulan, bukan nama grafik. Contoh: "Susu dan minuman ringan paling peka harga".

## Setelah selesai

1. **File > Save to Tableau Public**, lalu salin link-nya.
2. Ganti tulisan "menyusul" di README dengan link itu.
3. Simpan tangkapan layarnya ke folder `gambar/`.
