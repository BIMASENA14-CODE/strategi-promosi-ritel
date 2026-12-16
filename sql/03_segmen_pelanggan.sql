-- Skor RFM sampai akhir minggu ke-52. Skor 4 = terbaik, 1 = terendah.
WITH dasar AS (
    SELECT
        household_id,
        52 - MAX(minggu)          AS minggu_sejak_belanja,
        COUNT(DISTINCT basket_id) AS kunjungan,
        SUM(penjualan)            AS penjualan,
        SUM(diskon_toko)          AS diskon_toko
    FROM transaksi_barang
    WHERE minggu BETWEEN 2 AND 52
    GROUP BY household_id
),
skor AS (
    SELECT *,
        NTILE(4) OVER (ORDER BY kunjungan, household_id) AS skor_frekuensi,
        NTILE(4) OVER (ORDER BY penjualan, household_id) AS skor_belanja
    FROM dasar
),
kampanye AS (
    SELECT household_id, COUNT(*) AS kampanye_diterima FROM campaigns GROUP BY household_id
),
kupon AS (
    SELECT household_id, COUNT(*) AS kupon_ditukar FROM coupon_redemptions GROUP BY household_id
)
SELECT
    s.*,
    CASE
        WHEN minggu_sejak_belanja >= 8                        THEN 'Sudah lama tidak datang'
        WHEN skor_frekuensi = 4 AND skor_belanja = 4          THEN 'Pelanggan utama'
        WHEN skor_belanja >= 3                                THEN 'Belanja besar'
        WHEN skor_frekuensi >= 3                              THEN 'Sering datang, belanja kecil'
        ELSE 'Pelanggan ringan'
    END                                 AS segmen,
    COALESCE(k.kampanye_diterima, 0)    AS kampanye_diterima,
    COALESCE(c.kupon_ditukar, 0)        AS kupon_ditukar,
    d.age                               AS usia,
    d.income                            AS pendapatan,
    d.household_size                    AS ukuran_keluarga
FROM skor s
LEFT JOIN kampanye k USING (household_id)
LEFT JOIN kupon c USING (household_id)
LEFT JOIN demographics d USING (household_id);
