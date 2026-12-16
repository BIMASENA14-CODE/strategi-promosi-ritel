-- Satu baris = satu rumah tangga yang dikirimi satu kampanye.
-- Semua fitur hanya memakai data SEBELUM kampanye dimulai.
WITH kiriman AS (
    SELECT c.household_id, k.campaign_id, k.tipe, k.mulai, k.minggu_mulai,
           k.minggu_selesai - k.minggu_mulai + 1 AS lama_minggu
    FROM campaigns c
    JOIN ringkasan_kampanye k USING (campaign_id)
    WHERE k.minggu_mulai >= 10
),
riwayat AS (
    SELECT i.household_id, i.campaign_id,
           SUM(b.penjualan)   / 8.0 AS belanja_mingguan,
           SUM(b.kunjungan)   / 8.0 AS kunjungan_mingguan,
           SUM(b.diskon_toko) / 8.0 AS diskon_mingguan
    FROM kiriman i
    JOIN belanja_mingguan b
      ON b.household_id = i.household_id
     AND b.minggu BETWEEN i.minggu_mulai - 8 AND i.minggu_mulai - 1
    GROUP BY ALL
),
belanja_produk_kupon AS (
    SELECT i.household_id, i.campaign_id, SUM(t.penjualan) / 8.0 AS belanja_produk_kupon
    FROM kiriman i
    JOIN transaksi_barang t
      ON t.household_id = i.household_id
     AND t.minggu BETWEEN i.minggu_mulai - 8 AND i.minggu_mulai - 1
    JOIN (SELECT DISTINCT campaign_id, product_id FROM coupons) k
      ON k.campaign_id = i.campaign_id AND k.product_id = t.product_id
    GROUP BY ALL
),
kupon_lama AS (
    SELECT i.household_id, i.campaign_id, COUNT(*) AS kupon_pernah_ditukar
    FROM kiriman i
    JOIN coupon_redemptions r
      ON r.household_id = i.household_id AND r.redemption_date < i.mulai
    GROUP BY ALL
),
kampanye_lama AS (
    SELECT i.household_id, i.campaign_id, COUNT(*) AS kampanye_sebelumnya
    FROM kiriman i
    JOIN campaigns c ON c.household_id = i.household_id
    JOIN ringkasan_kampanye k ON k.campaign_id = c.campaign_id AND k.mulai < i.mulai
    GROUP BY ALL
),
penukar AS (
    SELECT DISTINCT household_id, campaign_id FROM coupon_redemptions
)
SELECT
    i.household_id, i.campaign_id, i.tipe, i.minggu_mulai, i.lama_minggu,
    COALESCE(r.belanja_mingguan, 0)       AS belanja_mingguan,
    COALESCE(r.kunjungan_mingguan, 0)     AS kunjungan_mingguan,
    COALESCE(r.diskon_mingguan, 0)        AS diskon_mingguan,
    COALESCE(b.belanja_produk_kupon, 0)   AS belanja_produk_kupon,
    COALESCE(l.kupon_pernah_ditukar, 0)   AS kupon_pernah_ditukar,
    COALESCE(s.kampanye_sebelumnya, 0)    AS kampanye_sebelumnya,
    CASE WHEN i.tipe = 'Type A' THEN 1 ELSE 0 END AS tipe_a,
    CASE WHEN i.tipe = 'Type C' THEN 1 ELSE 0 END AS tipe_c,
    CASE WHEN p.household_id IS NULL THEN 0 ELSE 1 END AS tukar_kupon
FROM kiriman i
LEFT JOIN riwayat r              USING (household_id, campaign_id)
LEFT JOIN belanja_produk_kupon b USING (household_id, campaign_id)
LEFT JOIN kupon_lama l           USING (household_id, campaign_id)
LEFT JOIN kampanye_lama s        USING (household_id, campaign_id)
LEFT JOIN penukar p              USING (household_id, campaign_id)
ORDER BY i.campaign_id, i.household_id;
