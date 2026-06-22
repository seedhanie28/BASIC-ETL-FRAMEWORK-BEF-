from __future__ import annotations

import argparse
import logging
import os
from datetime import date
from pathlib import Path

from .dates import default_process_date
from .logging_utils import configure_logging
from .scaffold import create_job_scaffold


LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(os.getenv("ETL_PROJECT_ROOT", Path.cwd())).resolve()


def parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use date format YYYY-MM-DD") from error


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="etl", description="Config-driven ETL demo")
    parser.add_argument("--verbose", action="store_true")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser(
        "add", help="Create a new job config and Oracle SQL draft"
    )
    add_parser.add_argument("job")
    add_parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing job config and SQL draft",
    )

    run_parser = subparsers.add_parser("run", help="Run an ETL job")
    run_parser.add_argument("job")
    run_parser.add_argument("--date", type=parse_date, default=default_process_date())
    run_parser.add_argument("--branch", action="append", dest="branches")

    demo_parser = subparsers.add_parser(
        "demo", help="Seed Oracle, run ETL, and validate ClickHouse"
    )
    demo_parser.add_argument("--job", default="sales")
    demo_parser.add_argument("--date", type=parse_date, default=default_process_date())
    return parser


def print_summary(results) -> None:
    print("\nBRANCH | ROWS | SECONDS")
    print("-------+------+--------")
    for item in results:
        print(f"{item.branch:<6} | {item.rows:>4} | {item.seconds:>7.2f}")
    print(f"TOTAL  | {sum(item.rows for item in results):>4} |")


def main() -> int:
    args = build_parser().parse_args()
    configure_logging(args.verbose)

    if args.command == "add":
        try:
            result = create_job_scaffold(PROJECT_ROOT, args.job, force=args.force)
        except (ValueError, FileExistsError) as error:
            LOGGER.error("%s", error)
            return 2

        print("Created ETL job scaffold:")
        print(f"  Job config : {result.job_config.relative_to(PROJECT_ROOT)}")
        print(f"  Query draft: {result.query_file.relative_to(PROJECT_ROOT)}")
        print("\nNext: edit both files, create the target table, then run:")
        print(f"  etl run {args.job} --date YYYY-MM-DD")
        return 0

    if args.command == "run":
        from .config import load_job
        from .pipeline import Pipeline

        config = load_job(PROJECT_ROOT, args.job)
        results = Pipeline(config).run(args.date, args.branches)
        print_summary(results)
        return 0

    from .config import load_job
    from .demo_seed import seed_oracle
    from .pipeline import Pipeline

    config = load_job(PROJECT_ROOT, args.job)
    seeded = seed_oracle(config["source"]["connection"], args.date)
    results = Pipeline(config).run(args.date)
    loaded = sum(item.rows for item in results)
    if loaded != seeded:
        raise RuntimeError(f"Demo validation failed: seeded={seeded}, loaded={loaded}")
    print_summary(results)
    LOGGER.info("Demo validation passed: Oracle %,d = ClickHouse %,d", seeded, loaded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
