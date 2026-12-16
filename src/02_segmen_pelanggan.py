"""Langkah 2: kelompokkan pelanggan dan lihat siapa yang selama ini dikirimi kampanye."""
from alat import ABU, BIRU, baca_sql, buka_database, plt, simpan_csv, simpan_gambar

database = buka_database()
pelanggan = database.sql(baca_sql("03_segmen_pelanggan.sql")).df()
database.close()

# ringkasan per segmen
pelanggan["menerima_kampanye"] = (pelanggan["kampanye_diterima"] > 0).astype(int)
pelanggan["pernah_tukar_kupon"] = (pelanggan["kupon_ditukar"] > 0).astype(int)
segmen = pelanggan.groupby("segmen").agg(
    jumlah_pelanggan=("household_id", "count"),
    total_penjualan=("penjualan", "sum"),
    rata_belanja=("penjualan", "mean"),
    rata_kunjungan=("kunjungan", "mean"),
    persen_menerima_kampanye=("menerima_kampanye", "mean"),
    persen_tukar_kupon=("pernah_tukar_kupon", "mean"),
).reset_index()
segmen["persen_penjualan"] = segmen["total_penjualan"] / segmen["total_penjualan"].sum()
segmen["persen_pelanggan"] = segmen["jumlah_pelanggan"] / segmen["jumlah_pelanggan"].sum()
segmen = segmen.sort_values("total_penjualan", ascending=False)
print(segmen.round(3).to_string(index=False))

# belanja menurut jumlah kampanye yang diterima: ini perbandingan mentah, BUKAN dampak kampanye
pelanggan["kelompok_kampanye"] = pelanggan["kampanye_diterima"].clip(upper=8)
per_kampanye = pelanggan.groupby("kelompok_kampanye")["penjualan"].agg(["count", "mean"]).reset_index()
per_kampanye.columns = ["kampanye_diterima", "jumlah_pelanggan", "rata_belanja"]
print(per_kampanye.round(1).to_string(index=False))

simpan_csv(pelanggan, "pelanggan.csv")
simpan_csv(segmen, "segmen.csv")

gambar, sumbu = plt.subplots(figsize=(9, 4.2))
posisi = list(range(len(segmen)))
posisi_atas = [p - 0.2 for p in posisi]
posisi_bawah = [p + 0.2 for p in posisi]
batang_1 = sumbu.barh(posisi_atas, segmen["persen_pelanggan"] * 100, 0.38, color=ABU, label="% pelanggan")
batang_2 = sumbu.barh(posisi_bawah, segmen["persen_penjualan"] * 100, 0.38, color=BIRU, label="% penjualan")
sumbu.bar_label(batang_1, fmt="%.0f%%", padding=3)
sumbu.bar_label(batang_2, fmt="%.0f%%", padding=3)
sumbu.set_yticks(posisi, segmen["segmen"])
sumbu.invert_yaxis()
sumbu.set_xlabel("Persen")
sumbu.set_title("Porsi pelanggan dan penjualan per segmen")
sumbu.legend(frameon=False)
simpan_gambar(gambar, "segmen_pelanggan.png")
