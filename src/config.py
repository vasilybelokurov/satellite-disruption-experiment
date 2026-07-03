"""Configuration helpers for the satellite disruption experiment."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def load_config(path: str | Path) -> dict[str, Any]:
    """Load a YAML configuration file.

    PyYAML is intentionally imported inside the function so that the repository
    can be inspected before dependencies are installed.
    """

    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "PyYAML is required to read config.yaml. Install package 'pyyaml' "
            "in the selected Python environment."
        ) from exc

    with Path(path).expanduser().open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    if not isinstance(config, dict):
        raise ValueError(f"Configuration at {path} did not parse to a mapping")
    return config


def ensure_output_dirs(config: dict[str, Any]) -> None:
    """Create configured output directories if they do not exist."""

    for key in ("orbit_dir", "ic_dir", "snapshot_dir", "diagnostics_dir", "figure_dir"):
        value = config.get("paths", {}).get(key)
        if value:
            Path(value).mkdir(parents=True, exist_ok=True)


def repo_path(path: str | Path) -> Path:
    """Return a path relative to the current working directory."""

    return Path(path).expanduser()

