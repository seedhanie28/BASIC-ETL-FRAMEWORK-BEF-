from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml


ENV_PATTERN = re.compile(r"^\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-(.*))?\}$")


def _resolve_env(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _resolve_env(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_resolve_env(item) for item in value]
    if not isinstance(value, str):
        return value

    match = ENV_PATTERN.match(value)
    if not match:
        return value

    name, default = match.groups()
    resolved = os.getenv(name, default)
    if resolved is None:
        raise ValueError(f"Environment variable {name} is required")
    return resolved


def load_job(project_root: Path, job_name: str) -> dict[str, Any]:
    path = project_root / "jobs" / f"{job_name}.yml"
    if not path.is_file():
        raise FileNotFoundError(f"Job config not found: {path}")

    with path.open(encoding="utf-8") as handle:
        config = yaml.safe_load(handle)

    config = _resolve_env(config)
    config["_project_root"] = project_root
    config["_config_path"] = path
    return config

