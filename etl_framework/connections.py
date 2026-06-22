from __future__ import annotations

from typing import Any

import clickhouse_connect
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine


def create_oracle_engine(config: dict[str, Any]) -> Engine:
    url = URL.create(
        "oracle+oracledb",
        username=config["user"],
        password=config["password"],
        host=config["host"],
        port=int(config.get("port", 1521)),
        query={"service_name": config["service_name"]},
    )
    return create_engine(url, pool_pre_ping=True)


def create_clickhouse_client(config: dict[str, Any]):
    return clickhouse_connect.get_client(
        host=config["host"],
        port=int(config.get("port", 8123)),
        username=config["user"],
        password=config["password"],
    )

