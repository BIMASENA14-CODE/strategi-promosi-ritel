"""Langkah 6: dengan anggaran diskon yang terbatas, kategori mana yang didahulukan?

Tujuannya menaikkan penjualan setinggi mungkin TANPA melewati anggaran diskon.
Laba sengaja tidak dijadikan tujuan. Kalau laba yang dikejar, model akan menyuruh
menaikkan hampir semua harga, karena data ini tidak mencatat pelanggan yang
pindah ke toko pesaing.

Margin dan porsi pindah adalah ASUMSI. Ganti kalau ada data perusahaan.
"""
import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

from alat import ABU, BIRU, ORANYE, FOLDER_TABLEAU, plt, simpan_csv, simpan_gambar

MARGIN = 0.30            # margin kotor rata-rata
PORSI_PINDAH = 0.30      # bagian tambahan penjualan yang cuma pindah dari produk lain di kategori sama
PILIHAN = np.array([-0.05, 0.0, 0.05])     # diskon dikurangi, tetap, atau ditambah (5% dari harga sekarang)
SKENARIO = {"Hemat": 0.95, "Anggaran tetap": 1.00, "Agresif": 1.10}   # dibanding anggaran diskon sekarang

kategori = pd.read_csv(FOLDER_TABLEAU / "elastisitas_kategori.csv")
kategori = kategori[kategori["layak_dipakai"] == 1].reset_index(drop=True)
penjualan = kategori["penjualan"].values
diskon_sekarang = kategori["diskon_sekarang"].values
total_penjualan = penjualan.sum()
laba_sekarang = total_penjualan * MARGIN

# harga normal kalau harga yang dibayar sekarang dianggap 1
harga_normal = 1 / (1 - diskon_sekarang)
anggaran_sekarang = ((harga_normal - 1) * penjualan).sum()


def hitung_dampak(elastisitas, potongan, porsi_pindah, porsi_pemasok=0.0, margin=MARGIN):
    """Perubahan penjualan dan laba kotor, sebagai bagian dari penjualan sekarang."""
    tambahan_jumlah = (1 - potongan) ** elastisitas - 1
    pindah = porsi_pindah * tambahan_jumlah
    ubah_penjualan = (1 + tambahan_jumlah) * (1 - potongan) - 1 - pindah
    margin_baru = margin - potongan * (1 - porsi_pemasok)
    ubah_laba = (1 + tambahan_jumlah) * margin_baru - margin - pindah * margin
    return ubah_penjualan, ubah_laba


def hitung_biaya_diskon(elastisitas, potongan):
    """Nilai diskon setelah perubahan, sebagai bagian dari penjualan sekarang."""
    return (1 - potongan) ** elastisitas * (harga_normal - (1 - potongan))


def cari_rencana(batas_anggaran, porsi_pindah):
    """Pilih satu tindakan untuk tiap kategori."""
    jumlah_kategori = len(kategori)
    jumlah_pilihan = len(PILIHAN)
    nilai_penjualan = np.zeros((jumlah_kategori, jumlah_pilihan))
    biaya = np.zeros((jumlah_kategori, jumlah_pilihan))
    boleh = np.ones((jumlah_kategori, jumlah_pilihan))
    for j, potongan in enumerate(PILIHAN):
        nilai_penjualan[:, j] = hitung_dampak(kategori["elastisitas"].values, potongan, porsi_pindah)[0] * penjualan
        biaya[:, j] = hitung_biaya_diskon(kategori["elastisitas"].values, potongan) * penjualan
        if potongan < 0:
            boleh[:, j] = diskon_sekarang >= -potongan     # tidak bisa mengurangi diskon yang tidak ada

    satu_pilihan = np.zeros((jumlah_kategori, jumlah_kategori * jumlah_pilihan))
    for i in range(jumlah_kategori):
        satu_pilihan[i, i * jumlah_pilihan:(i + 1) * jumlah_pilihan] = 1
    hasil = milp(
        c=-nilai_penjualan.ravel(),
        integrality=np.ones(jumlah_kategori * jumlah_pilihan),
        bounds=Bounds(0, boleh.ravel()),
        constraints=[
            LinearConstraint(satu_pilihan, 1, 1),
            LinearConstraint(biaya.ravel()[None, :], 0, batas_anggaran * anggaran_sekarang),
        ],
    )
    assert hasil.success, "Tidak ada rencana yang cukup dengan anggaran ini"
    return PILIHAN[hasil.x.reshape(jumlah_kategori, jumlah_pilihan).argmax(axis=1)]


acak = np.random.default_rng(2017)
baris_skenario = []
baris_rencana = []
for nama, batas in SKENARIO.items():
    potongan = cari_rencana(batas, PORSI_PINDAH)
    ubah_penjualan, ubah_laba = hitung_dampak(kategori["elastisitas"].values, potongan, PORSI_PINDAH)
    biaya = hitung_biaya_diskon(kategori["elastisitas"].values, potongan)

    # ulangi dengan elastisitas yang digeser acak sesuai ketidakpastiannya
    penjualan_acak = []
    for _ in range(2000):
        elastisitas_acak = acak.normal(kategori["elastisitas"], kategori["galat_akhir"])
        nilai, _ = hitung_dampak(elastisitas_acak, potongan, PORSI_PINDAH)
        penjualan_acak.append((nilai * penjualan).sum() / total_penjualan)
    baris_skenario.append({
        "skenario": nama,
        "ubah_anggaran": (biaya * penjualan).sum() / anggaran_sekarang - 1,
        "ubah_penjualan": (ubah_penjualan * penjualan).sum() / total_penjualan,
        "penjualan_bawah": np.percentile(penjualan_acak, 2.5),
        "penjualan_atas": np.percentile(penjualan_acak, 97.5),
        "ubah_laba": (ubah_laba * penjualan).sum() / laba_sekarang,
        "kategori_ditambah": int((potongan > 0).sum()),
        "kategori_dikurangi": int((potongan < 0).sum()),
        "kategori_tetap": int((potongan == 0).sum()),
    })
    for i in range(len(kategori)):
        baris_rencana.append({
            "skenario": nama, "kategori": kategori.loc[i, "kategori"],
            "penjualan_sekarang": penjualan[i], "diskon_sekarang": diskon_sekarang[i],
            "elastisitas": kategori.loc[i, "elastisitas"], "ubah_diskon": potongan[i],
            "ubah_penjualan": ubah_penjualan[i] * penjualan[i], "ubah_laba": ubah_laba[i] * penjualan[i],
        })
skenario = pd.DataFrame(baris_skenario)
rencana = pd.DataFrame(baris_rencana)
print(f"Dianalisis: {len(kategori)} kategori, penjualan ${total_penjualan:,.0f}, diskon ${anggaran_sekarang:,.0f}")
print(skenario.round(4).to_string(index=False))

# apakah hasilnya tetap sama kalau asumsinya lain?
baris_uji = []
for porsi_pindah in [0.0, 0.15, 0.30, 0.50]:
    for margin in [0.20, 0.30, 0.40]:
        potongan = cari_rencana(1.0, porsi_pindah)
        ubah_penjualan, ubah_laba = hitung_dampak(kategori["elastisitas"].values, potongan, porsi_pindah, margin=margin)
        baris_uji.append({
            "porsi_pindah": porsi_pindah, "margin": margin,
            "ubah_penjualan": (ubah_penjualan * penjualan).sum() / total_penjualan,
            "ubah_laba": (ubah_laba * penjualan).sum() / (total_penjualan * margin),
        })
uji_asumsi = pd.DataFrame(baris_uji)
print(uji_asumsi.round(4).to_string(index=False))

# berapa persen dari diskon 10% yang harus ditanggung pemasok supaya laba toko tidak turun
daftar_porsi = np.arange(0, 1.0001, 0.01)
porsi_minimal = []
for elastisitas in kategori["elastisitas"]:
    _, laba = hitung_dampak(elastisitas, 0.10, PORSI_PINDAH, daftar_porsi)
    porsi_minimal.append(daftar_porsi[laba >= 0][0])
pemasok = kategori[["kategori", "penjualan", "elastisitas"]].copy()
pemasok["porsi_pemasok_minimal"] = porsi_minimal

# nama yang enak dibaca dan urutan dari kategori terbesar, dipakai di dashboard
for tabel, kolom_penjualan in [(rencana, "penjualan_sekarang"), (pemasok, "penjualan")]:
    tabel["nama_kategori"] = tabel["kategori"].str.title()
    tabel["urutan_penjualan"] = tabel[kolom_penjualan].rank(ascending=False, method="dense").astype(int)

simpan_csv(skenario, "skenario.csv")
simpan_csv(rencana, "rencana_diskon.csv")
simpan_csv(uji_asumsi, "uji_asumsi.csv")
simpan_csv(pemasok, "porsi_pemasok.csv")

utama = rencana[rencana["skenario"] == "Anggaran tetap"].sort_values("elastisitas")
print(utama[["kategori", "penjualan_sekarang", "elastisitas", "ubah_diskon"]].round(2).to_string(index=False))
gambar, sumbu = plt.subplots(figsize=(9, 5.2))
for nilai, warna, nama in [(0.05, BIRU, "Diskon ditambah"), (0.0, ABU, "Tetap"), (-0.05, ORANYE, "Diskon dikurangi")]:
    bagian = utama[utama["ubah_diskon"] == nilai]
    sumbu.scatter(bagian["elastisitas"], bagian["diskon_sekarang"] * 100, s=bagian["penjualan_sekarang"] / 120,
                  color=warna, alpha=0.75, label=nama, edgecolor="white")
for _, baris in utama.nlargest(7, "penjualan_sekarang").iterrows():
    sumbu.annotate(baris["kategori"].title(), (baris["elastisitas"], baris["diskon_sekarang"] * 100),
                   ha="center", va="center", fontsize=8.5)
sumbu.set_xlabel("Elastisitas harga (makin ke kiri makin peka)")
sumbu.set_ylim(2, 48)
sumbu.set_ylabel("Diskon sekarang (%)")
sumbu.set_title("Anggaran tetap: diskon dipindah ke kategori yang peka harga\n(ukuran lingkaran = penjualan)")
penanda = sumbu.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3)
for titik in penanda.legend_handles:
    titik.set_sizes([80])
simpan_gambar(gambar, "rencana_diskon.png")
