#!/usr/bin/env python3
"""Generate Plummer satellite initial conditions and optional NEMO conversion."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.config import ensure_output_dirs, load_config
from src.nemo_io import maybe_convert_ascii_to_nemo, write_ascii_snapshot, write_npz_snapshot
from src.orbit import load_orbit_table, phase_space_at_time
from src.satellite_ic import make_plummer_satellite


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.yaml", help="Path to YAML configuration")
    parser.add_argument(
        "--orbit-time",
        type=float,
        default=None,
        help="Insertion time in Gyr. Defaults to satellite.insertion_time_gyr.",
    )
    parser.add_argument("--convert-nemo", action="store_true", help="Run configured ASCII-to-NEMO converter")
    parser.add_argument("--dry-run-conversion", action="store_true", help="Print converter command only")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    config = load_config(args.config)
    ensure_output_dirs(config)

    insertion_time = (
        float(args.orbit_time)
        if args.orbit_time is not None
        else float(config["satellite"].get("insertion_time_gyr", 0.0))
    )
    orbit = load_orbit_table(config["orbit"]["output_csv"])
    phase_space = phase_space_at_time(orbit, insertion_time)
    particles = make_plummer_satellite(config, phase_space)

    ascii_path = write_ascii_snapshot(particles, config["satellite"]["ascii_output"])
    npz_path = write_npz_snapshot(particles, config["satellite"]["npz_output"], insertion_time)
    logging.info("Wrote ASCII ICs: %s", ascii_path)
    logging.info("Wrote Python diagnostics ICs: %s", npz_path)

    if args.convert_nemo:
        maybe_convert_ascii_to_nemo(config, dry_run=args.dry_run_conversion)


if __name__ == "__main__":
    main()

