"""Wrapper for constructing and running gyrfalcON commands."""

from __future__ import annotations

import logging
import shlex
import subprocess
from typing import Any

from .host_potential import agama_time_from_gyr

LOGGER = logging.getLogger(__name__)


def build_gyrfalcon_command(config: dict[str, Any]) -> str:
    """Build the configured gyrfalcON command line."""

    nemo = config["nemo"]
    context = {
        "gyrfalcon": nemo.get("gyrfalcon_executable", "gyrfalcON"),
        "input_snapshot": nemo["input_snapshot"],
        "output_snapshot": nemo["output_snapshot"],
        "tstop_gyr": float(nemo["tstop_gyr"]),
        "timestep_gyr": float(nemo["timestep_gyr"]),
        "output_interval_gyr": float(nemo["output_interval_gyr"]),
        "tstop_nemo": agama_time_from_gyr(float(nemo["tstop_gyr"]), config),
        "step_nemo": agama_time_from_gyr(float(nemo["timestep_gyr"]), config),
        "freqout_nemo": agama_time_from_gyr(float(nemo["output_interval_gyr"]), config),
        "softening_kpc": float(nemo["softening_kpc"]),
        "grav": float(nemo.get("grav", config["units"]["G_kpc_kms2_msun"])),
        "theta": float(nemo.get("theta", 0.6)),
        "kmax": int(nemo.get("kmax", 6)),
    }
    context["external_args"] = str(nemo.get("external_args", "")).format(**context)
    return nemo["gyrfalcon_command_template"].format(**context).strip()


def run_gyrfalcon(config: dict[str, Any], dry_run: bool = False) -> None:
    """Print and optionally run the configured gyrfalcON command."""

    command = build_gyrfalcon_command(config)
    executable = shlex.split(command)[0]
    LOGGER.info("gyrfalcON command: %s", command)
    print(command)
    nemo_start = config.get("nemo", {}).get("nemo_start")
    shell_command = _with_nemo_environment(command, nemo_start)
    if dry_run:
        check_command = _with_nemo_environment(f"command -v {shlex.quote(executable)}", nemo_start)
        found = subprocess.run(["/bin/zsh", "-lc", check_command], check=False, capture_output=True, text=True)
        if found.returncode != 0:
            LOGGER.warning("Dry run only: executable '%s' was not found in the configured environment.", executable)
        return
    subprocess.run(["/bin/zsh", "-lc", shell_command], check=True)


def _with_nemo_environment(command: str, nemo_start: str | None) -> str:
    """Return a shell command that optionally sources the configured NEMO env."""

    if not nemo_start:
        return command
    return f"source {shlex.quote(nemo_start)} && {command}"
