#!/usr/bin/env python3
"""Run or dry-run the configured gyrfalcON simulation."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.config import ensure_output_dirs, load_config
from src.host_potential import write_nemo_combined_accfile
from src.run_gyrfalcon import run_gyrfalcon


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.yaml", help="Path to YAML configuration")
    parser.add_argument("--dry-run", action="store_true", help="Print command without running gyrfalcON")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    config = load_config(args.config)
    ensure_output_dirs(config)
    ext_cfg = config.get("nemo", {}).get("external_acceleration", {})
    if ext_cfg.get("enabled", False):
        accfile = write_nemo_combined_accfile(config)
        logging.info("Wrote NEMO host acceleration file: %s", accfile)
    run_gyrfalcon(config, dry_run=args.dry_run or bool(config.get("nemo", {}).get("dry_run", False)))


if __name__ == "__main__":
    main()
