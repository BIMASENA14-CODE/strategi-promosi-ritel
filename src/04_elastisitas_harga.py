"""Langkah 4: seberapa peka pembeli terhadap harga di tiap kategori?

Elastisitas -2 artinya harga turun 1% diikuti kenaikan jumlah terjual sekitar 2%.
Tiap produk dibandingkan dengan dirinya sendiri di minggu lain, jadi perbedaan
antar produk dan antar minggu sudah diperhitungkan. Pemasangan display dan brosur
juga dimasukkan, karena biasanya muncul bersamaan dengan diskon.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from alat import ABU, BIRU, baca_sql, buka_database, plt, simpan_csv, simpan_gambar

PRODUK_MINIMAL = 8

database = buka_database()
harga = database.sql(baca_sql("05_harga_produk_mingguan.sql")).df()
database.close()

harga["log_jumlah"] = np.log(harga["jumlah"])
harga["log_harga"] = np.log(harga["harga"])
harga["log_display"] = np.log1p(harga["toko_dengan_display"])
harga["log_brosur"] = np.log1p(harga["toko_dengan_brosur"])
KOLOM = ["log_jumlah", "log_harga", "log_display", "log_brosur"]


def buang_rata_rata(data):
    """Kurangi rata-rata produk dan rata-rata minggu, diulang sampai stabil."""
    nilai = data[KOLOM].copy()
    for _ in range(30):
        nilai = nilai - nilai.groupby(data["product_id"]).transform("mean")
        nilai = nilai - nilai.groupby(data["minggu"]).transform("mean")
    return nilai


baris_hasil = []
for kategori, data in harga.groupby("kategori"):
    jumlah_produk = data["product_id"].nunique()
    if jumlah_produk < PRODUK_MINIMAL:
        continue
    nilai = buang_rata_rata(data)
    penjelas = ["log_harga"]
    for kolom in ["log_display", "log_brosur"]:
        if nilai[kolom].std() > 0.01:                # lewati kalau tidak pernah berubah
            penjelas.append(kolom)
    kelompok = data["product_id"].astype("category").cat.codes
    model = sm.OLS(nilai["log_jumlah"], nilai[penjelas]).fit(cov_type="cluster", cov_kwds={"groups": kelompok})
    penjualan = data["penjualan"].sum()
    baris_hasil.append({
        "kategori": kategori,
        "jumlah_produk": jumlah_produk,
        "penjualan": penjualan,
        "diskon_sekarang": 1 - penjualan / data["penjualan_harga_normal"].sum(),
        "elastisitas_awal": model.params["log_harga"],
        "galat_baku": model.bse["log_harga"],
        "efek_display": model.params.get("log_display", np.nan),
        "efek_brosur": model.params.get("log_brosur", np.nan),
    })
hasil = pd.DataFrame(baris_hasil)

# kategori yang datanya sedikit ditarik ke arah rata-rata, supaya angka ekstrem tidak menipu
bobot = 1 / hasil["galat_baku"] ** 2
rata_rata = np.average(hasil["elastisitas_awal"], weights=bobot)
ragam_antar_kategori = max(0.01, hasil["elastisitas_awal"].var() - (hasil["galat_baku"] ** 2).mean())
kepercayaan = ragam_antar_kategori / (ragam_antar_kategori + hasil["galat_baku"] ** 2)
hasil["elastisitas"] = kepercayaan * hasil["elastisitas_awal"] + (1 - kepercayaan) * rata_rata
hasil["galat_akhir"] = np.sqrt(kepercayaan) * hasil["galat_baku"]
hasil["batas_bawah"] = hasil["elastisitas"] - 1.96 * hasil["galat_akhir"]
hasil["batas_atas"] = hasil["elastisitas"] + 1.96 * hasil["galat_akhir"]
hasil["layak_dipakai"] = (hasil["elastisitas_awal"] + 1.96 * hasil["galat_baku"] < 0).astype(int)
hasil = hasil.sort_values("elastisitas")
print("Rata-rata elastisitas:", round(rata_rata, 2))
print(hasil[["kategori", "penjualan", "diskon_sekarang", "elastisitas_awal", "galat_baku", "elastisitas", "layak_dipakai"]].round(2).to_string(index=False))
simpan_csv(hasil, "elastisitas_kategori.csv")

terbesar = hasil[hasil["layak_dipakai"] == 1].nlargest(15, "penjualan").sort_values("elastisitas")
gambar, sumbu = plt.subplots(figsize=(9, 5.6))
posisi = range(len(terbesar))
sumbu.hlines(posisi, terbesar["batas_bawah"], terbesar["batas_atas"], color=ABU, lw=2)
sumbu.plot(terbesar["elastisitas"], posisi, "o", color=BIRU, ms=8)
sumbu.axvline(-1, color="black", lw=0.8, ls="--")
sumbu.set_yticks(posisi, terbesar["kategori"].str.title())
sumbu.invert_yaxis()
sumbu.set_xlabel("Elastisitas harga (makin ke kiri makin peka, garis abu = selang 95%)")
sumbu.set_title("Kepekaan harga pada 15 kategori terbesar")
simpan_gambar(gambar, "elastisitas_harga.png")
