#!/usr/bin/env python3
"""Integrate the satellite COM orbit in the configured AGAMA host."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.config import ensure_output_dirs, load_config
from src.host_potential import make_host_potential
from src.orbit import initial_phase_space_from_config, integrate_com_orbit, save_orbit_table
from src.plotting import plot_orbit_tracks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.yaml", help="Path to YAML configuration")
    parser.add_argument("--no-plots", action="store_true", help="Skip orbit plots")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    config = load_config(args.config)
    ensure_output_dirs(config)

    potential = make_host_potential(config)
    phase_space = initial_phase_space_from_config(config)
    orbit = integrate_com_orbit(potential, phase_space, config)
    orbit_path = save_orbit_table(orbit, config["orbit"]["output_csv"])
    logging.info("Wrote orbit table: %s", orbit_path)

    if not args.no_plots:
        paths = plot_orbit_tracks(orbit, config["paths"]["figure_dir"])
        for path in paths:
            logging.info("Wrote figure: %s", path)


if __name__ == "__main__":
    main()

