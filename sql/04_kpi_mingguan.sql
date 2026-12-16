-- Minggu 1 dan 53 tidak penuh, jadi tidak dipakai.
SELECT
    minggu,
    DATE '2016-12-26' + CAST((minggu - 1) * 7 AS INTEGER) AS tanggal_mulai,
    COALESCE(departemen, 'LAINNYA')  AS departemen,
    SUM(penjualan)                   AS penjualan,
    SUM(diskon_toko)                 AS diskon_toko,
    SUM(diskon_kupon)                AS diskon_kupon,
    SUM(jumlah)                      AS jumlah_barang
FROM transaksi_barang
WHERE minggu BETWEEN 2 AND 52
GROUP BY ALL
ORDER BY minggu, departemen;
