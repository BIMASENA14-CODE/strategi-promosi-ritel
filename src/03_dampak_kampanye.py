"""Langkah 3: apakah kampanye benar-benar menaikkan belanja?

Penerima kampanye memang sudah boros dari awal, jadi membandingkan rata-rata
secara langsung akan menyesatkan. Di sini pelanggan yang tidak menerima kampanye
diberi bobot supaya riwayat belanjanya mirip dengan penerima (doubly robust).

Uji plasebo: perhitungan yang sama diulang pada 6 minggu SEBELUM kampanye dimulai.
Karena kampanyenya belum ada, hasilnya seharusnya nol. Kalau tidak nol, berarti
metodenya masih menyisakan bias.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.preprocessing import StandardScaler

from alat import ABU, BIRU, ORANYE, buka_database, plt, simpan_csv, simpan_gambar

JUMLAH_BOOTSTRAP = 300
MINGGU_PLASEBO = 6
PENERIMA_MINIMAL = 100

database = buka_database()
belanja = database.sql("SELECT * FROM belanja_mingguan").df()
kampanye = database.sql("SELECT * FROM ringkasan_kampanye").df().set_index("campaign_id")
daftar_kirim = database.sql("SELECT * FROM campaigns").df()
semua_rumah = database.sql("SELECT DISTINCT household_id FROM transactions ORDER BY 1").df()["household_id"].values
database.close()


def buat_matriks(nama_kolom):
    """Baris = rumah tangga, kolom = minggu 1 sampai 53. Minggu tanpa belanja diisi 0."""
    tabel = belanja.pivot(index="household_id", columns="minggu", values=nama_kolom)
    tabel = tabel.reindex(index=semua_rumah, columns=range(1, 54)).fillna(0)
    return tabel.values


matriks_belanja = buat_matriks("penjualan")
matriks_kunjungan = buat_matriks("kunjungan")
matriks_diskon = buat_matriks("diskon_toko")
matriks_kupon = buat_matriks("diskon_kupon")

penerima = {}
for nomor_kampanye, kelompok in daftar_kirim.groupby("campaign_id"):
    penerima[nomor_kampanye] = np.isin(semua_rumah, kelompok["household_id"])


def rata_minggu(matriks, minggu_awal, minggu_akhir):
    """Rata-rata per minggu. Minggu 1 tidak dipakai karena hanya berisi satu hari."""
    minggu_awal = max(2, minggu_awal)
    return matriks[:, minggu_awal - 1:minggu_akhir].mean(axis=1)


def siapkan_kampanye(nomor_kampanye, plasebo):
    """Kumpulkan hasil, status penerima, dan riwayat belanja untuk satu kampanye."""
    minggu_mulai = int(kampanye.loc[nomor_kampanye, "minggu_mulai"])
    minggu_selesai = int(kampanye.loc[nomor_kampanye, "minggu_selesai"])
    if plasebo:
        minggu_selesai = minggu_mulai - 1
        minggu_mulai = minggu_mulai - MINGGU_PLASEBO

    kampanye_sebelumnya = np.zeros(len(semua_rumah))
    kampanye_masih_aktif = np.zeros(len(semua_rumah))
    for nomor_lain in penerima:
        if kampanye.loc[nomor_lain, "minggu_mulai"] < minggu_mulai:
            kampanye_sebelumnya += penerima[nomor_lain]
            if kampanye.loc[nomor_lain, "minggu_selesai"] >= minggu_mulai:
                kampanye_masih_aktif += penerima[nomor_lain]

    belanja_1_4 = rata_minggu(matriks_belanja, minggu_mulai - 4, minggu_mulai - 1)
    belanja_5_8 = rata_minggu(matriks_belanja, minggu_mulai - 8, minggu_mulai - 5)
    belanja_9_16 = rata_minggu(matriks_belanja, minggu_mulai - 16, minggu_mulai - 9)
    riwayat = np.column_stack([
        belanja_1_4, belanja_5_8, belanja_9_16,
        np.log1p(belanja_1_4), np.log1p(belanja_5_8), np.log1p(belanja_9_16),
        rata_minggu(matriks_kunjungan, minggu_mulai - 8, minggu_mulai - 1),
        rata_minggu(matriks_diskon, minggu_mulai - 8, minggu_mulai - 1),
        rata_minggu(matriks_kupon, minggu_mulai - 8, minggu_mulai - 1),
        rata_minggu((matriks_belanja > 0).astype(float), minggu_mulai - 4, minggu_mulai - 1),
        kampanye_sebelumnya, kampanye_masih_aktif,
    ])
    return {
        "hasil": rata_minggu(matriks_belanja, minggu_mulai, minggu_selesai),
        "sebelum": rata_minggu(matriks_belanja, minggu_mulai - 8, minggu_mulai - 1),
        "penerima": penerima[nomor_kampanye],
        "riwayat": riwayat,
        "lama_minggu": minggu_selesai - minggu_mulai + 1,
    }


def hitung_dampak(data, baris):
    """Dampak per minggu pada penerima (ATT) dengan cara doubly robust."""
    baris = baris[data["sebelum"][baris] > 0]          # hanya pelanggan yang masih aktif
    riwayat = StandardScaler().fit_transform(data["riwayat"][baris])
    hasil = data["hasil"][baris]
    dapat = data["penerima"][baris]

    # peluang menerima kampanye dilihat dari riwayat belanja
    model_peluang = LogisticRegression(max_iter=500).fit(riwayat, dapat)
    peluang = model_peluang.predict_proba(riwayat)[:, 1].clip(0, 0.95)
    bobot = peluang / (1 - peluang)

    # belanja yang diperkirakan seandainya tidak menerima kampanye
    model_hasil = LinearRegression().fit(riwayat[~dapat], hasil[~dapat])
    sisa = hasil - model_hasil.predict(riwayat)
    return sisa[dapat].mean() - np.average(sisa[~dapat], weights=bobot[~dapat])


# kampanye yang cukup besar, punya data 16 minggu ke belakang, dan selesai sebelum akhir tahun
dipakai = kampanye[
    (kampanye["penerima"] >= PENERIMA_MINIMAL)
    & (kampanye["minggu_mulai"] >= 18)
    & (kampanye["minggu_mulai"] <= 49)
]
print("Kampanye yang dianalisis:", list(dipakai.index))

data_asli = {}
data_plasebo = {}
for nomor in dipakai.index:
    data_asli[nomor] = siapkan_kampanye(nomor, plasebo=False)
    data_plasebo[nomor] = siapkan_kampanye(nomor, plasebo=True)

semua_baris = np.arange(len(semua_rumah))
acak = np.random.default_rng(2017)
daftar_sampel = [semua_baris]                            # sampel pertama = data asli
for _ in range(JUMLAH_BOOTSTRAP):
    daftar_sampel.append(acak.integers(0, len(semua_rumah), len(semua_rumah)))

# kolom = kampanye, baris = sampel; rumah tangga yang sama diambil untuk semua kampanye
dampak_asli = np.zeros((len(daftar_sampel), len(dipakai)))
dampak_plasebo = np.zeros((len(daftar_sampel), len(dipakai)))
for urutan_sampel, baris in enumerate(daftar_sampel):
    for urutan_kampanye, nomor in enumerate(dipakai.index):
        dampak_asli[urutan_sampel, urutan_kampanye] = hitung_dampak(data_asli[nomor], baris)
        dampak_plasebo[urutan_sampel, urutan_kampanye] = hitung_dampak(data_plasebo[nomor], baris)


def ringkas(nilai_sampel):
    return nilai_sampel[0], np.percentile(nilai_sampel[1:], 2.5), np.percentile(nilai_sampel[1:], 97.5)


baris_kampanye = []
for urutan, nomor in enumerate(dipakai.index):
    data = data_asli[nomor]
    aktif = data["sebelum"] > 0
    dapat = data["penerima"]
    selisih_mentah = data["hasil"][aktif & dapat].mean() - data["hasil"][aktif & ~dapat].mean()
    asli = ringkas(dampak_asli[:, urutan])
    plasebo = ringkas(dampak_plasebo[:, urutan])
    baris_kampanye.append({
        "campaign_id": nomor, "tipe": dipakai.loc[nomor, "tipe"],
        "penerima_aktif": int((aktif & dapat).sum()), "lama_minggu": data["lama_minggu"],
        "belanja_sebelum": data["sebelum"][aktif & dapat].mean(),
        "selisih_mentah": selisih_mentah,
        "dampak": asli[0], "batas_bawah": asli[1], "batas_atas": asli[2],
        "plasebo": plasebo[0], "plasebo_bawah": plasebo[1], "plasebo_atas": plasebo[2],
    })
per_kampanye = pd.DataFrame(baris_kampanye)
print(per_kampanye.round(2).to_string(index=False))

# gabungan per tipe, diberi bobot jumlah penerima
baris_tipe = []
for tipe in ["Type A", "Type B", "Type C", "Semua"]:
    pilih = np.ones(len(dipakai), dtype=bool) if tipe == "Semua" else (per_kampanye["tipe"] == tipe).values
    bobot = per_kampanye.loc[pilih, "penerima_aktif"].values
    asli = dampak_asli[:, pilih] @ bobot / bobot.sum()
    plasebo = dampak_plasebo[:, pilih] @ bobot / bobot.sum()
    mentah = np.average(per_kampanye.loc[pilih, "selisih_mentah"], weights=bobot)
    for ukuran, nilai in [("Dampak terukur", asli), ("Plasebo", plasebo), ("Dampak dikurangi plasebo", asli - plasebo)]:
        tengah, bawah, atas = ringkas(nilai)
        baris_tipe.append({"tipe": tipe, "ukuran": ukuran, "nilai": tengah, "batas_bawah": bawah, "batas_atas": atas})
    baris_tipe.append({"tipe": tipe, "ukuran": "Selisih mentah", "nilai": mentah, "batas_bawah": np.nan, "batas_atas": np.nan})
per_tipe = pd.DataFrame(baris_tipe)
print(per_tipe.round(2).to_string(index=False))

simpan_csv(per_kampanye, "dampak_per_kampanye.csv")
simpan_csv(per_tipe, "dampak_per_tipe.csv")

gambar, sumbu = plt.subplots(figsize=(9, 4.4))
urutan_ukuran = ["Selisih mentah", "Dampak terukur", "Plasebo", "Dampak dikurangi plasebo"]
warna_ukuran = [ABU, BIRU, ORANYE, "#1b3a4b"]
semua = per_tipe[per_tipe["tipe"] == "Semua"].set_index("ukuran").loc[urutan_ukuran]
for urutan, ukuran in enumerate(urutan_ukuran):
    nilai = semua.loc[ukuran]
    sumbu.barh(urutan, nilai["nilai"], color=warna_ukuran[urutan], height=0.6)
    ujung = nilai["nilai"]
    if not np.isnan(nilai["batas_bawah"]):
        sumbu.plot([nilai["batas_bawah"], nilai["batas_atas"]], [urutan, urutan], color="black", lw=1.6)
        ujung = max(nilai["batas_atas"], nilai["nilai"])
    sumbu.text(ujung + 0.5, urutan, f"${nilai['nilai']:.1f}", va="center")
sumbu.axvline(0, color="black", lw=0.8)
sumbu.set_yticks(range(4), urutan_ukuran)
sumbu.invert_yaxis()
sumbu.set_xlabel("Dolar per rumah tangga per minggu (garis hitam = selang 95%)")
sumbu.set_title("Selisih belanja penerima kampanye hampir habis setelah disetarakan")
simpan_gambar(gambar, "dampak_kampanye.png")

# berapa besar uji acak yang dibutuhkan supaya dampaknya bisa dipastikan
# simpangan baku dihitung setelah riwayat belanja diperhitungkan (contoh: kampanye 18)
data = data_asli[18]
aktif = (data["sebelum"] > 0) & data["penerima"]
model = LinearRegression().fit(data["riwayat"][aktif], data["hasil"][aktif])
simpangan_baku = np.std(data["hasil"][aktif] - model.predict(data["riwayat"][aktif]))
baris_uji = []
for dampak_dicari in [1, 2, 3, 4, 5]:
    per_kelompok = 2 * ((1.96 + 0.84) * simpangan_baku / dampak_dicari) ** 2
    baris_uji.append({"dampak_dicari": dampak_dicari, "pelanggan_per_kelompok": int(np.ceil(per_kelompok))})
ukuran_uji = pd.DataFrame(baris_uji)
print("Simpangan baku:", round(simpangan_baku, 1))
print(ukuran_uji.to_string(index=False))
simpan_csv(ukuran_uji, "ukuran_uji_acak.csv")
