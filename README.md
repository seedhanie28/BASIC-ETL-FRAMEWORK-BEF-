<p align="center">
  <img src="assets/bef-framework.svg" alt="BEF Framework — Basic ETL Framework Py" width="100%">
</p>

<h1 align="center">Basic ETL Framework Py</h1>

<p align="center">
  A reusable, configuration-driven Python skeleton for building ETL jobs.
</p>

This project demonstrates a configuration-driven, end-to-end ETL pipeline:

```text
Oracle Free -> Python ETL -> ClickHouse
```

The sample `sales` job reads an Oracle extraction query from
`sql/oracle/sales.sql`, runs it in parallel for the CMB, MCX, MRL, SLG, and SRY
branches, and loads the results into `etl_demo.sales` in ClickHouse.

## Creating a New ETL Job

The framework includes an `etl add` command that generates a job configuration
and an Oracle SQL draft.

When using Docker:

```powershell
docker compose build etl
docker compose run --rm --no-deps etl add inventory_daily
```

The command creates:

```text
jobs/inventory_daily.yml
sql/oracle/inventory_daily.sql
```

The generated SQL file contains instructions explaining:

- How to replace the draft source table and columns.
- How `:start_date` and `:end_date` are supplied.
- How branch values such as `:source_code` and `:dc_code` become bind
  parameters.
- How the selected Oracle columns must match the ClickHouse target table.

Generated files are written to the host because the `jobs` and `sql`
directories are mounted into the ETL container.

The command refuses to replace existing files by default. To intentionally
regenerate them:

```powershell
docker compose run --rm --no-deps etl add inventory_daily --force
```

Job names must use lowercase letters, numbers, and underscores, for example:

```text
inventory_daily
master_product
sales_summary_2026
```

After editing the generated YAML and SQL files and creating the ClickHouse
target table, run the new job:

```powershell
docker compose run --rm etl run inventory_daily --date 2026-06-21
```

### Running the CLI Without Docker

Install the dependencies and CLI in editable mode:

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip install -e .
```

The `etl` command will then be available locally:

```powershell
etl add inventory_daily
etl run inventory_daily --date 2026-06-21
```

## Quick Start

Copy the example environment configuration:

```powershell
Copy-Item .env.example .env
```

Build the images and run the complete demo:

```powershell
docker compose up --build --abort-on-container-exit etl
```

The command will:

1. Start Oracle Free and ClickHouse.
2. Create and seed the demo `TRANS_T` table in Oracle.
3. Run the `sales` ETL job for all five branches in parallel.
4. Delete the existing target date range before loading, making reruns
   idempotent.
5. Validate the Oracle source row count against the ClickHouse target row
   count.

The default processing date is yesterday.

To run the demo for a specific date:

```powershell
docker compose run --rm etl demo --job sales --date 2026-06-21
```

To rerun the pipeline without recreating the demo source data:

```powershell
docker compose run --rm etl run sales --date 2026-06-21
```

To process only one branch:

```powershell
docker compose run --rm etl run sales --date 2026-06-21 --branch CMB
```

## Inspecting the Result

Run the following query inside the ClickHouse container:

```powershell
docker compose exec clickhouse clickhouse-client `
  --user etl `
  --password etl_demo_password `
  --query "SELECT branch, count(), sum(net_sales) FROM etl_demo.sales GROUP BY branch ORDER BY branch"
```

## Stopping the Environment

Stop and remove the containers:

```powershell
docker compose down
```

Stop the containers and delete all demo database volumes:

```powershell
docker compose down -v
```

## Project Structure

```text
etl_framework/          Framework core and command-line interface
jobs/sales.yml          Sales pipeline configuration
sql/oracle/sales.sql    Extraction query executed against Oracle
docker/clickhouse/init  ClickHouse target table definition
tests/                  Automated tests for framework behavior
pyproject.toml          Python package and `etl` CLI registration
```

The `jobs/sales.yml` file separates source connections, target connections,
date handling, chunk size, and branch mappings from the Python implementation.

A new ETL job can therefore be added by creating a job configuration and SQL
file without duplicating one Python script for every branch.

## Running the Tests

The `tests` directory contains small automated checks for reusable framework
logic. It does not contain production data and is not part of the ETL runtime.

Run the tests locally with:

```powershell
py -3.12 -m unittest discover -s tests -v
```

## Demo Notes

The Oracle Free image is relatively large, and its first startup may take
several minutes.

Before pulling and extracting the Oracle image, ensure the drive used by Docker
Desktop has sufficient free space. At least 15 GB of available space is
recommended.

The included users, passwords, and data are intended only for local
demonstration. Do not reuse them in production.
