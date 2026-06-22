from __future__ import annotations

from datetime import date, timedelta


def resolve_date_window(mode: str, process_date: date) -> tuple[date, date]:
    if mode == "single_date":
        return process_date, process_date
    if mode == "month_to_date":
        return process_date.replace(day=1), process_date
    raise ValueError(f"Unsupported date_mode: {mode}")


def default_process_date() -> date:
    return date.today() - timedelta(days=1)

