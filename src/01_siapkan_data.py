"""Langkah 1: masukkan data mentah ke database, gabungkan, lalu cek kualitasnya."""
from completejourney_py import get_data

from alat import FILE_DATABASE, baca_sql, buka_database, simpan_csv

FILE_DATABASE.parent.mkdir(exist_ok=True)
database = buka_database()

# 1. masukkan delapan tabel mentah
semua_tabel = get_data()
for nama_tabel, isi_tabel in semua_tabel.items():
    database.register("tabel_sementara", isi_tabel)
    database.execute(f"CREATE OR REPLACE TABLE {nama_tabel} AS SELECT * FROM tabel_sementara")
    database.unregister("tabel_sementara")
    print(f"  {nama_tabel}: {len(isi_tabel):,} baris")

# 2. buat tabel gabungan
database.execute(baca_sql("01_tabel_dasar.sql"))

# 3. cek kualitas data
hasil_cek = database.sql(baca_sql("02_cek_kualitas.sql")).df()
print(hasil_cek.to_string(index=False))

# 4. simpan ringkasan untuk Tableau
simpan_csv(hasil_cek, "cek_kualitas_data.csv")
simpan_csv(database.sql("SELECT * FROM ringkasan_kampanye").df(), "kampanye.csv")
simpan_csv(database.sql(baca_sql("04_kpi_mingguan.sql")).df(), "kpi_mingguan.csv")
database.close()
