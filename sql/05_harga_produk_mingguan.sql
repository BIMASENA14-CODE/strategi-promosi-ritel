-- Harga dan jumlah terjual per produk per minggu, hanya produk yang rutin terjual.
WITH mingguan AS (
    SELECT product_id, kategori, minggu,
           SUM(jumlah)                    AS jumlah,
           SUM(penjualan)                 AS penjualan,
           SUM(penjualan + diskon_toko)   AS penjualan_harga_normal
    FROM transaksi_barang
    WHERE jumlah > 0 AND penjualan > 0
      AND minggu BETWEEN 2 AND 52
      AND kategori IS NOT NULL
      AND departemen <> 'FUEL'
    GROUP BY product_id, kategori, minggu
),
produk_rutin AS (
    SELECT product_id FROM mingguan
    GROUP BY product_id
    HAVING COUNT(*) >= 45 AND SUM(jumlah) >= 200
),
promosi AS (
    SELECT product_id, week AS minggu,
           COUNT(*) FILTER (WHERE display_location <> '0') AS toko_dengan_display,
           COUNT(*) FILTER (WHERE mailer_location  <> '0') AS toko_dengan_brosur
    FROM promotions
    GROUP BY product_id, week
)
SELECT m.*,
       m.penjualan / m.jumlah                  AS harga,
       COALESCE(p.toko_dengan_display, 0)      AS toko_dengan_display,
       COALESCE(p.toko_dengan_brosur, 0)       AS toko_dengan_brosur
FROM mingguan m
JOIN produk_rutin USING (product_id)
LEFT JOIN promosi p USING (product_id, minggu);
