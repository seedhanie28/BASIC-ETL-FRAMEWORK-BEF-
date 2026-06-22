SELECT
    :dc_code AS branch,
    source_branch,
    tgl_trs,
    kode_kasir,
    no_bon,
    no_urut,
    kode_toko,
    plu,
    qty,
    price,
    discount,
    ROUND(qty * price * (1 - discount), 2) AS net_sales,
    CAST(SYSTIMESTAMP AS TIMESTAMP) AS loaded_at
FROM trans_t
WHERE source_branch = :source_code
  AND tgl_trs BETWEEN :start_date AND :end_date
ORDER BY tgl_trs, kode_toko, no_bon, no_urut
