from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


JOB_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


@dataclass(frozen=True)
class ScaffoldResult:
    job_config: Path
    query_file: Path


JOB_TEMPLATE = """\
name: {job_name}
description: TODO - describe what this ETL job does

source:
  type: oracle
  connection:
    host: ${{ORACLE_HOST:-localhost}}
    port: ${{ORACLE_PORT:-1521}}
    service_name: ${{ORACLE_SERVICE:-FREEPDB1}}
    user: ${{ORACLE_USER:-ETL_DEMO}}
    password: ${{ORACLE_PASSWORD:-etl_demo_password}}
  query: sql/oracle/{job_name}.sql

target:
  type: clickhouse
  connection:
    host: ${{CLICKHOUSE_HOST:-localhost}}
    port: ${{CLICKHOUSE_PORT:-8123}}
    user: ${{CLICKHOUSE_USER:-etl}}
    password: ${{CLICKHOUSE_PASSWORD:-etl_demo_password}}
  # TODO - replace this with the real ClickHouse table.
  table: YOUR_DATABASE.YOUR_TABLE
  strategy: replace_range

# Supported values: single_date or month_to_date.
date_mode: single_date
chunk_size: 1000
max_workers: ${{ETL_MAX_WORKERS:-5}}

# Add, remove, or rename branches as required.
# Every value defined below is available as an Oracle bind parameter.
branches:
  CMB:
    source_code: CMB
    dc_code: "5006"
"""


QUERY_TEMPLATE = """\
/*
Oracle extraction query draft for the "{job_name}" job.

How to use this file:
1. Replace TRANS_T and the selected columns with your real Oracle source.
2. Keep :start_date and :end_date when the job is date-based.
3. Values from the selected branch in jobs/{job_name}.yml are available as
   bind parameters. For example: :source_code and :dc_code.
4. The SELECT column names and data types must match the destination
   ClickHouse table configured in jobs/{job_name}.yml.
5. Do not add quotes around bind parameters. Use :dc_code, not ':dc_code'.

The framework executes this query once for every configured branch and streams
the result to ClickHouse using the configured chunk_size.
*/

SELECT
    :dc_code AS branch,
    :source_code AS source_branch,
    tgl_trs,
    /* TODO - add the remaining target columns here. */
    CAST(SYSTIMESTAMP AS TIMESTAMP) AS loaded_at
FROM trans_t
WHERE source_branch = :source_code
  AND tgl_trs BETWEEN :start_date AND :end_date
"""


def create_job_scaffold(
    project_root: Path,
    job_name: str,
    *,
    force: bool = False,
) -> ScaffoldResult:
    if not JOB_NAME_PATTERN.fullmatch(job_name):
        raise ValueError(
            "Job name must start with a lowercase letter and contain only "
            "lowercase letters, numbers, and underscores."
        )

    job_config = project_root / "jobs" / f"{job_name}.yml"
    query_file = project_root / "sql" / "oracle" / f"{job_name}.sql"
    existing = [path for path in (job_config, query_file) if path.exists()]
    if existing and not force:
        names = ", ".join(str(path.relative_to(project_root)) for path in existing)
        raise FileExistsError(
            f"Refusing to overwrite existing file(s): {names}. Use --force to replace."
        )

    job_config.parent.mkdir(parents=True, exist_ok=True)
    query_file.parent.mkdir(parents=True, exist_ok=True)
    job_config.write_text(JOB_TEMPLATE.format(job_name=job_name), encoding="utf-8")
    query_file.write_text(QUERY_TEMPLATE.format(job_name=job_name), encoding="utf-8")
    return ScaffoldResult(job_config=job_config, query_file=query_file)

