-- Tiap baris adalah satu pemeriksaan. Kolom "jumlah" menunjukkan banyaknya baris bermasalah.
SELECT 'baris transaksi dobel' AS pemeriksaan,
       (SELECT COUNT(*) FROM transactions)
     - (SELECT COUNT(*) FROM (SELECT DISTINCT household_id, basket_id, product_id FROM transactions)) AS jumlah
UNION ALL
SELECT 'penjualan nol atau minus', COUNT(*) FROM transactions WHERE sales_value <= 0
UNION ALL
SELECT 'jumlah barang nol atau minus', COUNT(*) FROM transactions WHERE quantity <= 0
UNION ALL
SELECT 'produk tidak ada di tabel produk', COUNT(*) FROM transactions t LEFT JOIN products p USING (product_id) WHERE p.product_id IS NULL
UNION ALL
SELECT 'penerima kampanye tanpa transaksi',
       COUNT(*) FROM (SELECT DISTINCT household_id FROM campaigns EXCEPT SELECT DISTINCT household_id FROM transactions)
UNION ALL
SELECT 'rumah tangga tanpa data demografi',
       COUNT(*) FROM (SELECT DISTINCT household_id FROM transactions EXCEPT SELECT household_id FROM demographics);
