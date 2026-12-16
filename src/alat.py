"""Fungsi kecil yang dipakai di semua langkah."""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FOLDER_UTAMA = Path(__file__).resolve().parent.parent
FILE_DATABASE = FOLDER_UTAMA / "data" / "promosi.duckdb"
FOLDER_SQL = FOLDER_UTAMA / "sql"
FOLDER_TABLEAU = FOLDER_UTAMA / "hasil" / "tableau"
FOLDER_GAMBAR = FOLDER_UTAMA / "gambar"

BIRU = "#2f6690"
ORANYE = "#d97b29"
ABU = "#9aa5ad"

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlelocation": "left",
})


def buka_database():
    return duckdb.connect(str(FILE_DATABASE))


def baca_sql(nama_file):
    return (FOLDER_SQL / nama_file).read_text(encoding="utf-8")


def simpan_csv(tabel, nama_file):
    """Simpan tabel untuk dibaca Tableau."""
    FOLDER_TABLEAU.mkdir(parents=True, exist_ok=True)
    tabel.to_csv(FOLDER_TABLEAU / nama_file, index=False, float_format="%.6g")
    print("  tersimpan:", nama_file, "-", len(tabel), "baris")


def simpan_gambar(gambar, nama_file):
    FOLDER_GAMBAR.mkdir(parents=True, exist_ok=True)
    gambar.tight_layout()
    gambar.savefig(FOLDER_GAMBAR / nama_file, dpi=130)
    plt.close(gambar)
