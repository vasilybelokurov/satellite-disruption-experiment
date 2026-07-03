"""Plotting utilities for orbit and snapshot diagnostics."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np

from .diagnostics import shrinking_sphere_com
from .satellite_ic import ParticleSet

Path(os.environ.get("MPLCONFIGDIR", ".mplconfig")).mkdir(parents=True, exist_ok=True)
Path(os.environ.get("XDG_CACHE_HOME", ".cache")).mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", ".mplconfig")
os.environ.setdefault("XDG_CACHE_HOME", ".cache")


def _pyplot():
    try:
        import matplotlib

        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("matplotlib is required for plotting") from exc
    return plt


def plot_orbit_tracks(orbit: np.ndarray, figure_dir: str | Path) -> list[Path]:
    """Plot radius-time, x-y, and cylindrical R-z tracks."""

    plt = _pyplot()
    figure_dir = Path(figure_dir)
    figure_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []

    t, x, y, z, r = orbit[:, 0], orbit[:, 1], orbit[:, 2], orbit[:, 3], orbit[:, 7]
    cyl_r = np.sqrt(x**2 + y**2)

    fig, ax = plt.subplots()
    ax.plot(t, r)
    ax.set(xlabel="t [Gyr]", ylabel="r [kpc]")
    outputs.append(figure_dir / "orbit_radius_vs_time.png")
    fig.savefig(outputs[-1], dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots()
    ax.plot(x, y)
    ax.set(xlabel="x [kpc]", ylabel="y [kpc]", aspect="equal")
    outputs.append(figure_dir / "orbit_xy.png")
    fig.savefig(outputs[-1], dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots()
    ax.plot(cyl_r, z)
    ax.set(xlabel="R [kpc]", ylabel="z [kpc]")
    outputs.append(figure_dir / "orbit_Rz.png")
    fig.savefig(outputs[-1], dpi=180, bbox_inches="tight")
    plt.close(fig)
    return outputs


def plot_diagnostics_table(table: np.ndarray, figure_dir: str | Path) -> list[Path]:
    """Plot bound fraction, Lagrange radii, and COM radius from diagnostics CSV data."""

    plt = _pyplot()
    figure_dir = Path(figure_dir)
    figure_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    names = table.dtype.names or ()

    fig, ax = plt.subplots()
    ax.plot(table["time_gyr"], table["bound_fraction"], marker="o")
    ax.set(xlabel="t [Gyr]", ylabel="bound mass fraction", ylim=(0, 1.05))
    outputs.append(figure_dir / "bound_mass_fraction.png")
    fig.savefig(outputs[-1], dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots()
    for name in names:
        if name.startswith("r_lagrange_"):
            ax.plot(table["time_gyr"], table[name], marker="o", label=name.replace("_kpc", ""))
    ax.set(xlabel="t [Gyr]", ylabel="Lagrange radius [kpc]")
    ax.legend(fontsize="small")
    outputs.append(figure_dir / "lagrange_radii.png")
    fig.savefig(outputs[-1], dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots()
    ax.plot(table["time_gyr"], table["com_radius_kpc"], marker="o")
    ax.set(xlabel="t [Gyr]", ylabel="COM radius [kpc]")
    outputs.append(figure_dir / "diagnostic_com_radius.png")
    fig.savefig(outputs[-1], dpi=180, bbox_inches="tight")
    plt.close(fig)
    return outputs


def plot_projected_particles(particles: ParticleSet, time_gyr: float, figure_dir: str | Path) -> Path:
    """Plot a projected x-y particle distribution for one snapshot."""

    plt = _pyplot()
    figure_dir = Path(figure_dir)
    figure_dir.mkdir(parents=True, exist_ok=True)
    out = figure_dir / f"particles_xy_t{time_gyr:.3f}gyr.png"
    fig, ax = plt.subplots()
    ax.scatter(particles.pos[:, 0], particles.pos[:, 1], s=0.2, alpha=0.4, linewidths=0)
    ax.set(xlabel="x [kpc]", ylabel="y [kpc]", aspect="equal")
    fig.savefig(out, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out


def make_density_animation(
    snapshots: list[tuple[ParticleSet, float]],
    output_path: str | Path,
    *,
    projection: str = "xy",
    center: str = "com",
    width_kpc: float = 120.0,
    bins: int = 180,
    fps: int = 12,
    max_frames: int | None = None,
) -> Path:
    """Create a GIF animation of projected particle surface density.

    Parameters
    ----------
    snapshots
        Sequence of particle snapshots and times in Gyr.
    output_path
        Output GIF path.
    projection
        One of ``xy``, ``xz``, or ``yz``.
    center
        ``com`` for shrinking-sphere centered frames, or ``host`` for raw host
        coordinates.
    width_kpc
        Width of the square projected window.
    bins
        Number of pixels along each projected axis.
    fps
        GIF playback rate.
    max_frames
        If provided, uniformly subsample the input snapshots.
    """

    if not snapshots:
        raise ValueError("No snapshots supplied for animation")
    if projection not in {"xy", "xz", "yz"}:
        raise ValueError("projection must be one of: xy, xz, yz")
    if center not in {"com", "host"}:
        raise ValueError("center must be either 'com' or 'host'")
    if width_kpc <= 0 or bins <= 0 or fps <= 0:
        raise ValueError("width_kpc, bins, and fps must be positive")

    selected = _subsample_snapshots(snapshots, max_frames)
    axis_index = {"x": 0, "y": 1, "z": 2}
    i = axis_index[projection[0]]
    j = axis_index[projection[1]]
    half_width = 0.5 * float(width_kpc)
    hist_range = [[-half_width, half_width], [-half_width, half_width]]
    bin_area = (float(width_kpc) / bins) ** 2

    frames = []
    for particles, time_gyr in selected:
        origin = shrinking_sphere_com(particles)[0] if center == "com" else np.zeros(3)
        rel = particles.pos - origin
        hist, _, _ = np.histogram2d(
            rel[:, i],
            rel[:, j],
            bins=bins,
            range=hist_range,
            weights=particles.mass,
        )
        surface_density = hist.T / bin_area
        frames.append((np.log10(surface_density + 1.0), float(time_gyr)))

    positive = np.concatenate([frame[0][frame[0] > 0] for frame in frames if np.any(frame[0] > 0)])
    vmax = float(np.percentile(positive, 99.5)) if positive.size else 1.0

    plt = _pyplot()
    try:
        from matplotlib.animation import FuncAnimation, PillowWriter
    except ImportError as exc:
        raise RuntimeError("matplotlib animation support is required") from exc

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.4, 6.0))
    image = ax.imshow(
        frames[0][0],
        origin="lower",
        extent=(-half_width, half_width, -half_width, half_width),
        cmap="magma",
        vmin=0.0,
        vmax=vmax,
        interpolation="nearest",
        animated=True,
    )
    text = ax.text(
        0.03,
        0.95,
        f"t = {frames[0][1]:.2f} Gyr",
        transform=ax.transAxes,
        color="white",
        ha="left",
        va="top",
        fontsize=11,
    )
    ax.set_aspect("equal")
    ax.set_xlabel(f"{projection[0]} relative to {center.upper()} [kpc]")
    ax.set_ylabel(f"{projection[1]} relative to {center.upper()} [kpc]")
    colorbar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    colorbar.set_label(r"log$_{10}$ projected density [M$_\odot$ kpc$^{-2}$]")

    def update(frame_index: int):
        image.set_array(frames[frame_index][0])
        text.set_text(f"t = {frames[frame_index][1]:.2f} Gyr")
        return image, text

    animation = FuncAnimation(fig, update, frames=len(frames), blit=True)
    animation.save(out, writer=PillowWriter(fps=fps))
    plt.close(fig)
    return out


def _subsample_snapshots(
    snapshots: list[tuple[ParticleSet, float]],
    max_frames: int | None,
) -> list[tuple[ParticleSet, float]]:
    """Uniformly subsample snapshots while preserving first and last frames."""

    if max_frames is None or max_frames <= 0 or len(snapshots) <= max_frames:
        return snapshots
    indices = np.linspace(0, len(snapshots) - 1, max_frames)
    unique_indices = np.unique(np.rint(indices).astype(int))
    return [snapshots[int(index)] for index in unique_indices]
