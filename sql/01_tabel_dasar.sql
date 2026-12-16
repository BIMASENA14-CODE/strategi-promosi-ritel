-- Transaksi yang sudah digabung dengan produk.
-- COUPON/MISC ITEMS dibuang karena isinya campuran bensin dan pos lain, bukan belanja barang.
CREATE OR REPLACE TABLE transaksi_barang AS
SELECT
    t.household_id,
    t.basket_id,
    t.store_id,
    t.product_id,
    t.week                    AS minggu,
    t.transaction_timestamp   AS waktu,
    t.quantity                AS jumlah,
    t.sales_value             AS penjualan,
    t.retail_disc             AS diskon_toko,
    t.coupon_disc             AS diskon_kupon,
    p.department              AS departemen,
    p.product_category        AS kategori,
    p.brand                   AS merek
FROM transactions t
JOIN products p USING (product_id)
WHERE COALESCE(p.product_category, '') <> 'COUPON/MISC ITEMS';

-- Satu baris untuk tiap rumah tangga di tiap minggu.
CREATE OR REPLACE TABLE belanja_mingguan AS
SELECT
    household_id,
    minggu,
    SUM(penjualan)            AS penjualan,
    COUNT(DISTINCT basket_id) AS kunjungan,
    SUM(diskon_toko)          AS diskon_toko,
    SUM(diskon_kupon)         AS diskon_kupon
FROM transaksi_barang
GROUP BY household_id, minggu;

-- Ringkasan kampanye. Minggu ke-2 dimulai Senin, 2 Januari 2017.
CREATE OR REPLACE TABLE ringkasan_kampanye AS
WITH penerima AS (
    SELECT campaign_id, COUNT(*) AS penerima
    FROM campaigns GROUP BY campaign_id
),
penukar AS (
    SELECT campaign_id,
           COUNT(DISTINCT household_id) AS penukar,
           COUNT(*)                     AS kupon_ditukar
    FROM coupon_redemptions GROUP BY campaign_id
)
SELECT
    d.campaign_id,
    d.campaign_type                                                         AS tipe,
    d.start_date                                                            AS mulai,
    d.end_date                                                              AS selesai,
    CAST(FLOOR(DATE_DIFF('day', DATE '2016-12-26', d.start_date) / 7.0) AS INTEGER) + 1 AS minggu_mulai,
    LEAST(CAST(FLOOR(DATE_DIFF('day', DATE '2016-12-26', d.end_date) / 7.0) AS INTEGER) + 1, 52) AS minggu_selesai,
    p.penerima,
    COALESCE(r.penukar, 0)                                                  AS penukar,
    COALESCE(r.kupon_ditukar, 0)                                            AS kupon_ditukar,
    COALESCE(r.penukar, 0) * 1.0 / p.penerima                               AS tingkat_penukaran
FROM campaign_descriptions d
JOIN penerima p USING (campaign_id)
LEFT JOIN penukar r USING (campaign_id)
ORDER BY d.start_date;
