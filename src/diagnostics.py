"""Snapshot diagnostics for the live satellite."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import numpy as np

from .nemo_io import iter_nemo_snapshots, read_ascii_snapshot, read_npz_snapshot
from .satellite_ic import ParticleSet


def shrinking_sphere_com(
    particles: ParticleSet,
    shrink_factor: float = 0.85,
    min_particles: int = 128,
    max_iter: int = 64,
) -> tuple[np.ndarray, np.ndarray]:
    """Estimate COM position and bulk velocity using shrinking spheres."""

    particles.validate()
    mask = np.ones(particles.mass.size, dtype=bool)
    center = np.average(particles.pos, axis=0, weights=particles.mass)
    radius = np.max(np.linalg.norm(particles.pos - center, axis=1))

    for _ in range(max_iter):
        rel = particles.pos - center
        distances = np.linalg.norm(rel, axis=1)
        new_mask = mask & (distances <= radius)
        if new_mask.sum() < min_particles:
            break
        mask = new_mask
        center = np.average(particles.pos[mask], axis=0, weights=particles.mass[mask])
        radius *= shrink_factor

    bulk = np.average(particles.vel[mask], axis=0, weights=particles.mass[mask])
    return center, bulk


def lagrange_radii(particles: ParticleSet, center: np.ndarray, fractions: list[float]) -> dict[float, float]:
    """Compute Lagrange radii enclosing requested mass fractions."""

    rel_r = np.linalg.norm(particles.pos - center, axis=1)
    order = np.argsort(rel_r)
    sorted_r = rel_r[order]
    cum_mass = np.cumsum(particles.mass[order])
    total = cum_mass[-1]
    result = {}
    for frac in fractions:
        if not 0 < frac <= 1:
            raise ValueError(f"Lagrange fraction must be in (0,1], got {frac}")
        result[frac] = float(np.interp(frac * total, cum_mass, sorted_r))
    return result


def estimate_bound_mass(
    particles: ParticleSet,
    center: np.ndarray,
    bulk_velocity: np.ndarray,
    g_kpc_kms2_msun: float,
    plummer_scale_radius_kpc: float,
    max_iter: int = 32,
) -> tuple[float, np.ndarray]:
    """Estimate bound mass with an iterative Plummer self-potential energy cut."""

    rel_pos = particles.pos - center
    rel_vel = particles.vel - bulk_velocity
    radius = np.linalg.norm(rel_pos, axis=1)
    speed2 = np.sum(rel_vel**2, axis=1)
    bound = np.ones(particles.mass.size, dtype=bool)

    for _ in range(max_iter):
        m_bound = float(particles.mass[bound].sum())
        phi = -g_kpc_kms2_msun * m_bound / np.sqrt(radius**2 + plummer_scale_radius_kpc**2)
        energy = 0.5 * speed2 + phi
        new_bound = energy < 0.0
        if np.array_equal(new_bound, bound):
            break
        if not np.any(new_bound):
            bound = new_bound
            break
        bound = new_bound
    return float(particles.mass[bound].sum()), bound


def summarize_snapshot(particles: ParticleSet, time_gyr: float, config: dict[str, Any]) -> dict[str, float]:
    """Compute COM, Lagrange radii, and approximate bound mass for one snapshot."""

    center, bulk = shrinking_sphere_com(particles)
    fractions = [float(x) for x in config["diagnostics"]["lagrange_mass_fractions"]]
    radii = lagrange_radii(particles, center, fractions)
    bound_mass, _ = estimate_bound_mass(
        particles,
        center,
        bulk,
        g_kpc_kms2_msun=float(config["units"]["G_kpc_kms2_msun"]),
        plummer_scale_radius_kpc=float(config["diagnostics"]["plummer_bound_mass_scale_radius_kpc"]),
    )
    total_mass = float(particles.mass.sum())
    row: dict[str, float] = {
        "time_gyr": float(time_gyr),
        "total_mass_msun": total_mass,
        "bound_mass_msun": bound_mass,
        "bound_fraction": bound_mass / total_mass if total_mass > 0 else np.nan,
        "com_x_kpc": float(center[0]),
        "com_y_kpc": float(center[1]),
        "com_z_kpc": float(center[2]),
        "com_radius_kpc": float(np.linalg.norm(center)),
        "bulk_vx_kms": float(bulk[0]),
        "bulk_vy_kms": float(bulk[1]),
        "bulk_vz_kms": float(bulk[2]),
    }
    for frac, value in radii.items():
        row[f"r_lagrange_{int(round(frac * 100)):02d}_kpc"] = value
    return row


def load_snapshot_from_spec(spec: dict[str, Any]) -> tuple[ParticleSet, float]:
    """Load one snapshot from a config diagnostics.snapshot_inputs entry."""

    fmt = spec.get("format", "npz").lower()
    path = spec["path"]
    if fmt == "npz":
        particles, embedded_time = read_npz_snapshot(path)
        return particles, float(spec.get("time_gyr", embedded_time))
    if fmt == "ascii":
        return read_ascii_snapshot(path, time_gyr=float(spec.get("time_gyr", np.nan)))
    raise ValueError(
        f"Unsupported snapshot format '{fmt}'. Convert NEMO snapshots to ASCII/NPZ first "
        "or add a local reader in src/nemo_io.py."
    )


def load_snapshots_from_spec(spec: dict[str, Any], config: dict[str, Any]) -> list[tuple[ParticleSet, float]]:
    """Load one or more snapshots from a diagnostics config entry."""

    fmt = spec.get("format", "npz").lower()
    if fmt == "nemo":
        return list(iter_nemo_snapshots(spec["path"], config, times=str(spec.get("times", "all"))))
    return [load_snapshot_from_spec(spec)]


def write_diagnostics_csv(rows: list[dict[str, float]], path: str | Path) -> Path:
    """Write diagnostics rows to CSV."""

    if not rows:
        raise ValueError("No diagnostics rows to write")
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return out
