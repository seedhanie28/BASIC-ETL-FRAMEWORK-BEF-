CREATE DATABASE IF NOT EXISTS etl_demo;

CREATE TABLE IF NOT EXISTS etl_demo.sales
(
    branch String,
    source_branch LowCardinality(String),
    tgl_trs Date,
    kode_kasir String,
    no_bon String,
    no_urut UInt32,
    kode_toko String,
    plu UInt64,
    qty Decimal(18, 3),
    price Decimal(18, 2),
    discount Decimal(18, 4),
    net_sales Decimal(18, 2),
    loaded_at DateTime
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(tgl_trs)
ORDER BY (tgl_trs, branch, kode_toko, no_bon, no_urut);
