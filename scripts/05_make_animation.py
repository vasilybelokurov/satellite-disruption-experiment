#!/usr/bin/env python3
"""Create a projected density animation from the NEMO snapshot stream."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.config import ensure_output_dirs, load_config
from src.diagnostics import load_snapshots_from_spec
from src.plotting import make_density_animation


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.yaml", help="Path to YAML configuration")
    parser.add_argument("--projection", default=None, choices=["xy", "xz", "yz"], help="Projected axes")
    parser.add_argument("--center", default=None, choices=["com", "host"], help="Frame centering")
    parser.add_argument("--width-kpc", type=float, default=None, help="Projected square width")
    parser.add_argument("--bins", type=int, default=None, help="Histogram bins per axis")
    parser.add_argument("--fps", type=int, default=None, help="GIF frames per second")
    parser.add_argument("--max-frames", type=int, default=None, help="Uniformly subsample to at most this many frames")
    parser.add_argument("--output", default=None, help="Output GIF path")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    config = load_config(args.config)
    ensure_output_dirs(config)
    anim_cfg = config.get("animation", {})

    snapshot_specs = config["diagnostics"]["snapshot_inputs"]
    snapshots = []
    for spec in snapshot_specs:
        snapshots.extend(load_snapshots_from_spec(spec, config))
    if not snapshots:
        raise RuntimeError("No snapshots were loaded for animation")

    output = args.output or anim_cfg.get("output_gif", "outputs/figures/satellite_disruption_density.gif")
    path = make_density_animation(
        snapshots,
        output,
        projection=args.projection or anim_cfg.get("projection", "xy"),
        center=args.center or anim_cfg.get("center", "com"),
        width_kpc=float(args.width_kpc if args.width_kpc is not None else anim_cfg.get("width_kpc", 120.0)),
        bins=int(args.bins if args.bins is not None else anim_cfg.get("bins", 180)),
        fps=int(args.fps if args.fps is not None else anim_cfg.get("fps", 12)),
        max_frames=args.max_frames if args.max_frames is not None else anim_cfg.get("max_frames", None),
    )
    logging.info("Wrote animation: %s", path)


if __name__ == "__main__":
    main()
