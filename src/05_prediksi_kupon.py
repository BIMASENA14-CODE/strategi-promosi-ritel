"""Langkah 5: siapa yang kemungkinan akan menukar kupon?

Model dilatih dengan kampanye lama dan diuji pada kampanye yang lebih baru,
seperti pemakaian sebenarnya. Pemilihan model memakai data latih saja.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from alat import ABU, BIRU, baca_sql, buka_database, plt, simpan_csv, simpan_gambar

MINGGU_PEMISAH = 40
FITUR_RIWAYAT = ["belanja_mingguan", "kunjungan_mingguan", "diskon_mingguan",
                 "belanja_produk_kupon", "kupon_pernah_ditukar", "kampanye_sebelumnya"]
FITUR = FITUR_RIWAYAT + ["lama_minggu", "tipe_a", "tipe_c"]

database = buka_database()
data = database.sql(baca_sql("06_fitur_kupon.sql")).df()
database.close()

# nilai yang rentangnya sangat lebar dibuat lebih rapat
for kolom in FITUR_RIWAYAT:
    data[kolom] = np.log1p(data[kolom].clip(lower=0))

latih = data[data["minggu_mulai"] < MINGGU_PEMISAH]
uji = data[data["minggu_mulai"] >= MINGGU_PEMISAH].copy()
print(f"Latih: {len(latih):,} kiriman, {latih['tukar_kupon'].mean():.1%} menukar")
print(f"Uji  : {len(uji):,} kiriman, {uji['tukar_kupon'].mean():.1%} menukar")

daftar_model = {
    "Regresi logistik": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    "Gradient boosting": HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=120,
                                                        min_samples_leaf=40, random_state=0),
}
baris_nilai = []
for nama_model, model in daftar_model.items():
    # rumah tangga yang sama tidak boleh ada di bagian latih dan validasi sekaligus
    nilai_cv = cross_val_score(model, latih[FITUR], latih["tukar_kupon"], groups=latih["household_id"],
                               cv=GroupKFold(5), scoring="roc_auc").mean()
    model.fit(latih[FITUR], latih["tukar_kupon"])
    peluang = model.predict_proba(uji[FITUR])[:, 1]
    baris_nilai.append({"model": nama_model, "auc_validasi": nilai_cv,
                        "auc_uji": roc_auc_score(uji["tukar_kupon"], peluang),
                        "average_precision_uji": average_precision_score(uji["tukar_kupon"], peluang)})
# pembanding sederhana: urutkan menurut belanja saja
baris_nilai.append({"model": "Urut belanja saja",
                    "auc_validasi": roc_auc_score(latih["tukar_kupon"], latih["belanja_mingguan"]),
                    "auc_uji": roc_auc_score(uji["tukar_kupon"], uji["belanja_mingguan"]),
                    "average_precision_uji": average_precision_score(uji["tukar_kupon"], uji["belanja_mingguan"])})
nilai_model = pd.DataFrame(baris_nilai)
print(nilai_model.round(3).to_string(index=False))

terbaik = nilai_model.iloc[:2].sort_values("auc_validasi", ascending=False).iloc[0]["model"]
print("Model terpilih:", terbaik)
uji["peluang_tukar"] = daftar_model[terbaik].predict_proba(uji[FITUR])[:, 1]


def hitung_tangkapan(kolom_urutan):
    """Kalau kupon hanya dikirim ke x% teratas, berapa persen penukar yang ikut terjangkau?"""
    urut = uji.sort_values(kolom_urutan, ascending=False)["tukar_kupon"].values
    hasil = []
    for persen in range(0, 101, 5):
        batas = int(round(len(urut) * persen / 100))
        hasil.append(urut[:batas].sum() / urut.sum())
    return hasil


tangkapan = pd.DataFrame({
    "persen_dikirimi": range(0, 101, 5),
    "tangkapan_model": hitung_tangkapan("peluang_tukar"),
    "tangkapan_urut_belanja": hitung_tangkapan("belanja_mingguan"),
})
print(tangkapan[tangkapan["persen_dikirimi"].isin([10, 20, 30, 50])].round(3).to_string(index=False))

# bentuk memanjang supaya mudah dibuat grafik garis di Tableau
daftar_cara = [("tangkapan_model", "Pakai model"), ("tangkapan_urut_belanja", "Urut belanja saja")]
bagian_grafik = []
for nama_kolom, nama_cara in daftar_cara:
    bagian = tangkapan[["persen_dikirimi"]].copy()
    bagian["persen_dikirimi"] = bagian["persen_dikirimi"] / 100
    bagian["cara"] = nama_cara
    bagian["penukar_terjangkau"] = tangkapan[nama_kolom]
    bagian_grafik.append(bagian)
simpan_csv(pd.concat(bagian_grafik), "grafik_tangkapan.csv")

simpan_csv(nilai_model, "nilai_model_kupon.csv")
simpan_csv(tangkapan, "tangkapan_model_kupon.csv")
simpan_csv(uji[["household_id", "campaign_id", "tipe", "peluang_tukar", "tukar_kupon"]], "prediksi_kupon.csv")

gambar, sumbu = plt.subplots(figsize=(7.5, 4.8))
sumbu.plot(tangkapan["persen_dikirimi"], tangkapan["tangkapan_model"] * 100, color=BIRU, lw=2.5, label=terbaik)
sumbu.plot(tangkapan["persen_dikirimi"], tangkapan["tangkapan_urut_belanja"] * 100, color="#d97b29", lw=2, label="Urut belanja saja")
sumbu.plot([0, 100], [0, 100], color=ABU, ls="--", label="Kirim acak")
sumbu.set_xlabel("Pelanggan yang dikirimi kupon (%)")
sumbu.set_ylabel("Penukar kupon yang terjangkau (%)")
sumbu.set_title("Menjangkau penukar kupon dengan kiriman lebih sedikit")
sumbu.legend(frameon=False)
simpan_gambar(gambar, "prediksi_kupon.png")
