#!/usr/bin/env python3
"""Analyze configured snapshots and produce diagnostics plots."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.config import ensure_output_dirs, load_config
from src.diagnostics import load_snapshots_from_spec, summarize_snapshot, write_diagnostics_csv
from src.plotting import plot_diagnostics_table, plot_projected_particles


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.yaml", help="Path to YAML configuration")
    parser.add_argument("--no-plots", action="store_true", help="Skip diagnostic plots")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    config = load_config(args.config)
    ensure_output_dirs(config)

    rows = []
    loaded_for_projection = []
    for spec in config["diagnostics"]["snapshot_inputs"]:
        for particles, time_gyr in load_snapshots_from_spec(spec, config):
            rows.append(summarize_snapshot(particles, time_gyr, config))
            loaded_for_projection.append((particles, time_gyr))
            logging.info("Analyzed %s at t=%.6g Gyr", spec["path"], time_gyr)

    csv_path = write_diagnostics_csv(rows, config["diagnostics"]["output_csv"])
    logging.info("Wrote diagnostics CSV: %s", csv_path)

    if not args.no_plots:
        table = np.genfromtxt(csv_path, delimiter=",", names=True)
        for path in plot_diagnostics_table(table, config["paths"]["figure_dir"]):
            logging.info("Wrote figure: %s", path)
        for particles, time_gyr in loaded_for_projection[:3]:
            path = plot_projected_particles(particles, time_gyr, config["paths"]["figure_dir"])
            logging.info("Wrote figure: %s", path)


if __name__ == "__main__":
    main()
