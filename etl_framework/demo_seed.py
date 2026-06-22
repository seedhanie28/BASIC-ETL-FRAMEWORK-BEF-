from __future__ import annotations

import logging
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from .connections import create_oracle_engine


LOGGER = logging.getLogger(__name__)


CREATE_TABLE = """
BEGIN
    EXECUTE IMMEDIATE '
        CREATE TABLE trans_t (
            source_branch VARCHAR2(3) NOT NULL,
            tgl_trs DATE NOT NULL,
            kode_kasir VARCHAR2(20) NOT NULL,
            no_bon VARCHAR2(30) NOT NULL,
            no_urut NUMBER(10) NOT NULL,
            kode_toko VARCHAR2(20) NOT NULL,
            plu NUMBER(18) NOT NULL,
            qty NUMBER(18,3) NOT NULL,
            price NUMBER(18,2) NOT NULL,
            discount NUMBER(18,4) NOT NULL
        )';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -955 THEN RAISE; END IF;
END;
"""


def seed_oracle(source_config: dict[str, Any], process_date: date) -> int:
    engine = create_oracle_engine(source_config)
    branches = ["CMB", "MCX", "MRL", "SLG", "SRY"]
    start_date = process_date.replace(day=1)
    rows: list[dict[str, Any]] = []

    current = start_date
    while current <= process_date:
        for branch_index, branch in enumerate(branches, start=1):
            for sequence in range(1, 4):
                rows.append(
                    {
                        "source_branch": branch,
                        "tgl_trs": current,
                        "kode_kasir": f"K{sequence:02d}",
                        "no_bon": f"{branch}-{current:%Y%m%d}-{sequence:03d}",
                        "no_urut": sequence,
                        "kode_toko": f"T{branch_index:02d}",
                        "plu": 100000 + branch_index * 100 + sequence,
                        "qty": Decimal(sequence),
                        "price": Decimal("12500.00") + Decimal(branch_index * 500),
                        "discount": Decimal("0.05") if sequence == 3 else Decimal("0"),
                    }
                )
        current += timedelta(days=1)

    insert_sql = """
        INSERT INTO trans_t (
            source_branch, tgl_trs, kode_kasir, no_bon, no_urut,
            kode_toko, plu, qty, price, discount
        ) VALUES (
            :source_branch, :tgl_trs, :kode_kasir, :no_bon, :no_urut,
            :kode_toko, :plu, :qty, :price, :discount
        )
    """

    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(CREATE_TABLE)
            connection.exec_driver_sql(
                "DELETE FROM trans_t WHERE tgl_trs BETWEEN :1 AND :2",
                (start_date, process_date),
            )
            connection.exec_driver_sql(insert_sql, rows)
    finally:
        engine.dispose()

    LOGGER.info("Seeded Oracle with %,d sales rows", len(rows))
    return len(rows)
