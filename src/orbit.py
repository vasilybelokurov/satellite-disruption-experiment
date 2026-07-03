"""Center-of-mass orbit integration and orbit-file utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from .host_potential import agama_time_from_gyr


ORBIT_COLUMNS = "t,x,y,z,vx,vy,vz,r,v"


def initial_phase_space_from_config(config: dict[str, Any]) -> np.ndarray:
    """Return initial phase-space vector [x,y,z,vx,vy,vz]."""

    ic = config["orbit"]["initial_phase_space"]
    values = np.array(
        [
            ic["x_kpc"],
            ic["y_kpc"],
            ic["z_kpc"],
            ic["vx_kms"],
            ic["vy_kms"],
            ic["vz_kms"],
        ],
        dtype=float,
    )
    validate_phase_space(values)
    return values


def validate_phase_space(phase_space: np.ndarray) -> None:
    """Validate a finite six-vector phase-space coordinate."""

    arr = np.asarray(phase_space, dtype=float)
    if arr.shape != (6,):
        raise ValueError(f"Expected phase-space shape (6,), got {arr.shape}")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Phase-space coordinate contains non-finite values")


def integrate_com_orbit(potential: Any, phase_space: np.ndarray, config: dict[str, Any]) -> np.ndarray:
    """Integrate a single center-of-mass orbit in the configured host potential."""

    validate_phase_space(phase_space)
    try:
        import agama
    except ImportError as exc:
        raise RuntimeError("AGAMA is required for orbit integration") from exc

    orbit_cfg = config["orbit"]
    t_start = float(orbit_cfg.get("t_start_gyr", 0.0))
    t_end = float(orbit_cfg["t_end_gyr"])
    dt = float(orbit_cfg["dt_gyr"])
    if dt <= 0 or t_end <= t_start:
        raise ValueError("Orbit times must satisfy dt > 0 and t_end > t_start")
    n_steps = int(np.floor((t_end - t_start) / dt)) + 1
    total_time_code = agama_time_from_gyr(t_end - t_start, config)

    times_code, trajectory = agama.orbit(
        potential=potential,
        ic=np.asarray(phase_space, dtype=float),
        time=total_time_code,
        trajsize=n_steps,
    )
    times_gyr = t_start + np.asarray(times_code) * float(config["units"]["kpc_per_kms_in_gyr"])
    states = np.asarray(trajectory, dtype=float)
    if states.ndim != 2 or states.shape[1] != 6:
        raise RuntimeError(f"Unexpected AGAMA trajectory shape: {states.shape}")
    radius = np.linalg.norm(states[:, :3], axis=1)
    speed = np.linalg.norm(states[:, 3:], axis=1)
    return np.column_stack((times_gyr, states, radius, speed))


def save_orbit_table(orbit: np.ndarray, path: str | Path) -> Path:
    """Save orbit array to CSV with columns t,x,y,z,vx,vy,vz,r,v."""

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savetxt(out, orbit, delimiter=",", header=ORBIT_COLUMNS, comments="")
    return out


def load_orbit_table(path: str | Path) -> np.ndarray:
    """Load a CSV orbit table produced by :func:`save_orbit_table`."""

    orbit = np.genfromtxt(path, delimiter=",", names=True)
    required = ORBIT_COLUMNS.split(",")
    if orbit.dtype.names is None or any(name not in orbit.dtype.names for name in required):
        raise ValueError(f"Orbit file {path} is missing required columns: {required}")
    return orbit


def phase_space_at_time(orbit_table: np.ndarray, time_gyr: float) -> np.ndarray:
    """Linearly interpolate phase-space coordinates from an orbit table."""

    names = orbit_table.dtype.names
    if names is None:
        raise ValueError("Expected a structured orbit table")
    times = np.asarray(orbit_table["t"], dtype=float)
    if time_gyr < times.min() or time_gyr > times.max():
        raise ValueError(
            f"Requested orbit time {time_gyr} Gyr outside available range "
            f"[{times.min()}, {times.max()}] Gyr"
        )
    return np.array(
        [np.interp(time_gyr, times, orbit_table[name]) for name in ("x", "y", "z", "vx", "vy", "vz")],
        dtype=float,
    )

