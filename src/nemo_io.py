"""NEMO-adjacent snapshot I/O helpers.

The Python-native archive stores mass, x/y/z, and vx/vy/vz arrays. The ASCII
table is deliberately simple so a local NEMO converter can be configured in
``config.yaml`` without changing science code.
"""

from __future__ import annotations

import logging
import shlex
import subprocess
from pathlib import Path
from typing import Any, Iterator

import numpy as np

from .satellite_ic import ParticleSet

LOGGER = logging.getLogger(__name__)


def write_ascii_snapshot(particles: ParticleSet, path: str | Path) -> Path:
    """Write mass,x,y,z,vx,vy,vz table for later NEMO conversion."""

    particles.validate()
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    table = np.column_stack((particles.mass, particles.pos, particles.vel))
    header = "mass_msun x_kpc y_kpc z_kpc vx_kms vy_kms vz_kms"
    np.savetxt(out, table, header=header)
    return out


def write_npz_snapshot(particles: ParticleSet, path: str | Path, time_gyr: float) -> Path:
    """Write a Python diagnostics snapshot."""

    particles.validate()
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, mass=particles.mass, pos=particles.pos, vel=particles.vel, time_gyr=float(time_gyr))
    return out


def read_npz_snapshot(path: str | Path) -> tuple[ParticleSet, float]:
    """Load a Python diagnostics snapshot."""

    data = np.load(path)
    particles = ParticleSet(mass=data["mass"], pos=data["pos"], vel=data["vel"])
    particles.validate()
    time_gyr = float(data["time_gyr"]) if "time_gyr" in data else np.nan
    return particles, time_gyr


def read_ascii_snapshot(path: str | Path, time_gyr: float = np.nan) -> tuple[ParticleSet, float]:
    """Load an ASCII snapshot with columns mass,x,y,z,vx,vy,vz."""

    table = np.loadtxt(path)
    if table.ndim != 2 or table.shape[1] < 7:
        raise ValueError(f"ASCII snapshot {path} must have at least 7 columns")
    particles = ParticleSet(mass=table[:, 0], pos=table[:, 1:4], vel=table[:, 4:7])
    particles.validate()
    return particles, float(time_gyr)


def iter_nemo_snapshots(
    path: str | Path,
    config: dict[str, Any],
    times: str = "all",
) -> Iterator[tuple[ParticleSet, float]]:
    """Yield snapshots from a NEMO stream via ``snapprint``.

    The NEMO time unit is kpc/(km/s), so emitted times are converted to Gyr.
    This reader depends on the configured NEMO environment and intentionally
    shells out to NEMO rather than reimplementing the binary snapshot format.
    """

    command = (
        f"snapprint {shlex.quote(str(path))} "
        "options=m,x,y,z,vx,vy,vz header=nbody,time newline=t "
        f"times={shlex.quote(times)}"
    )
    shell_command = _with_nemo_environment(command, config.get("nemo", {}).get("nemo_start"))
    proc = subprocess.Popen(
        ["/bin/zsh", "-lc", shell_command],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdout is not None

    try:
        line_iter = _numeric_lines(proc.stdout)
        while True:
            try:
                nbody = int(float(next(line_iter).split()[0]))
            except StopIteration:
                break
            time_code = float(next(line_iter).split()[0])
            table = np.empty((nbody, 7), dtype=float)
            for index in range(nbody):
                parts = next(line_iter).split()
                if len(parts) != 7:
                    raise ValueError(f"Expected 7 columns from snapprint, got {len(parts)}")
                table[index] = [float(value) for value in parts]
            particles = ParticleSet(mass=table[:, 0], pos=table[:, 1:4], vel=table[:, 4:7])
            particles.validate()
            time_gyr = time_code * float(config["units"]["kpc_per_kms_in_gyr"])
            yield particles, time_gyr
    finally:
        stderr = proc.stderr.read() if proc.stderr is not None else ""
        return_code = proc.wait()
        if return_code != 0:
            raise RuntimeError(f"snapprint failed with code {return_code}: {stderr.strip()}")


def _numeric_lines(stream) -> Iterator[str]:
    """Yield non-empty, non-debug lines from a NEMO text stream."""

    for raw in stream:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        yield line


def maybe_convert_ascii_to_nemo(config: dict[str, Any], dry_run: bool = False) -> None:
    """Run the configured ASCII-to-NEMO conversion command if enabled."""

    conv = config.get("nemo", {}).get("conversion", {})
    if not conv.get("enabled", False):
        LOGGER.info("NEMO conversion disabled in config.")
        return
    executable = conv.get("executable", "")
    context = {
        "executable": executable,
        "input_ascii": conv["input_ascii"],
        "output_nemo": conv["output_nemo"],
        "n_particles": int(config["satellite"]["n_particles"]),
    }
    command = conv["command_template"].format(**context)
    LOGGER.info("NEMO conversion command: %s", command)
    print(command)
    nemo_start = config.get("nemo", {}).get("nemo_start")
    shell_command = _with_nemo_environment(command, nemo_start)
    if dry_run:
        return
    subprocess.run(["/bin/zsh", "-lc", shell_command], check=True)


def _with_nemo_environment(command: str, nemo_start: str | None) -> str:
    """Return a shell command that optionally sources the configured NEMO env."""

    if not nemo_start:
        return command
    return f"source {shlex.quote(nemo_start)} && {command}"
