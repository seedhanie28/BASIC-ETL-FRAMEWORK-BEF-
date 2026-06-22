from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from time import perf_counter
from typing import Any

from sqlalchemy import text

from .connections import create_clickhouse_client, create_oracle_engine
from .dates import resolve_date_window


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class BranchResult:
    branch: str
    rows: int
    seconds: float


class Pipeline:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.project_root = Path(config["_project_root"])

    def run(
        self,
        process_date: date,
        selected_branches: list[str] | None = None,
    ) -> list[BranchResult]:
        branches = self._select_branches(selected_branches)
        workers = min(int(self.config.get("max_workers", len(branches))), len(branches))

        LOGGER.info(
            "Starting job=%s date=%s branches=%s workers=%d",
            self.config["name"],
            process_date,
            ",".join(branches),
            workers,
        )

        results: list[BranchResult] = []
        with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="etl") as pool:
            futures = {
                pool.submit(self._run_branch, name, values, process_date): name
                for name, values in branches.items()
            }
            for future in as_completed(futures):
                branch = futures[future]
                try:
                    result = future.result()
                except Exception:
                    LOGGER.exception("Branch %s failed", branch)
                    raise
                results.append(result)

        results.sort(key=lambda item: item.branch)
        LOGGER.info("Job completed: %d rows", sum(item.rows for item in results))
        return results

    def _select_branches(
        self, selected: list[str] | None
    ) -> dict[str, dict[str, Any]]:
        configured = self.config["branches"]
        if not selected:
            return configured

        unknown = sorted(set(selected) - set(configured))
        if unknown:
            raise ValueError(f"Unknown branches: {', '.join(unknown)}")
        return {name: configured[name] for name in selected}

    def _run_branch(
        self,
        branch: str,
        branch_config: dict[str, Any],
        process_date: date,
    ) -> BranchResult:
        started = perf_counter()
        start_date, end_date = resolve_date_window(
            self.config["date_mode"], process_date
        )
        query_path = self.project_root / self.config["source"]["query"]
        query = query_path.read_text(encoding="utf-8")
        params = {
            **branch_config,
            "start_date": start_date,
            "end_date": end_date,
        }

        oracle = create_oracle_engine(self.config["source"]["connection"])
        clickhouse = create_clickhouse_client(self.config["target"]["connection"])
        table = self.config["target"]["table"]
        chunk_size = int(self.config.get("chunk_size", 1000))
        loaded_rows = 0

        LOGGER.info(
            "[%s] Extracting %s through %s", branch, start_date, end_date
        )

        try:
            self._prepare_target(
                clickhouse,
                table,
                str(branch_config["dc_code"]),
                start_date,
                end_date,
            )

            with oracle.connect() as connection:
                result = connection.execution_options(
                    stream_results=True
                ).execute(text(query), params)
                columns = [name.lower() for name in result.keys()]

                while True:
                    rows = result.fetchmany(chunk_size)
                    if not rows:
                        break
                    clickhouse.insert(
                        table,
                        [tuple(row) for row in rows],
                        column_names=columns,
                    )
                    loaded_rows += len(rows)
                    LOGGER.info("[%s] Loaded %,d rows", branch, loaded_rows)

            target_count = self._target_count(
                clickhouse,
                table,
                str(branch_config["dc_code"]),
                start_date,
                end_date,
            )
            if target_count != loaded_rows:
                raise RuntimeError(
                    f"Validation failed for {branch}: "
                    f"loaded={loaded_rows}, target={target_count}"
                )
        finally:
            oracle.dispose()
            clickhouse.close()

        elapsed = perf_counter() - started
        LOGGER.info("[%s] Complete: %,d rows in %.2fs", branch, loaded_rows, elapsed)
        return BranchResult(branch=branch, rows=loaded_rows, seconds=elapsed)

    def _prepare_target(
        self, client, table: str, dc_code: str, start_date: date, end_date: date
    ) -> None:
        strategy = self.config["target"].get("strategy")
        if strategy != "replace_range":
            raise ValueError(f"Unsupported load strategy: {strategy}")

        client.command(
            f"ALTER TABLE {table} DELETE "
            "WHERE branch = {branch:String} "
            "AND tgl_trs BETWEEN {start:Date} AND {end:Date} "
            "SETTINGS mutations_sync = 1",
            parameters={
                "branch": dc_code,
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
        )

    @staticmethod
    def _target_count(
        client, table: str, dc_code: str, start_date: date, end_date: date
    ) -> int:
        result = client.query(
            f"SELECT count() FROM {table} "
            "WHERE branch = {branch:String} "
            "AND tgl_trs BETWEEN {start:Date} AND {end:Date}",
            parameters={
                "branch": dc_code,
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
        )
        return int(result.first_item)

