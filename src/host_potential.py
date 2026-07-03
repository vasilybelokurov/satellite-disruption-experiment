"""AGAMA host-potential construction.

All user-facing values are in kpc, km/s, Msun, and Gyr. With AGAMA units set to
length=1 kpc and velocity=1 km/s, one internal time unit is 1 kpc/(km/s), i.e.
0.9777922216807892 Gyr by default.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def require_agama():
    """Import AGAMA with a clear error for machines without the package."""

    try:
        import agama
    except ImportError as exc:
        raise RuntimeError(
            "AGAMA is required for host potentials and orbit integration. "
            "Install/configure the 'agama' Python package in this environment."
        ) from exc
    return agama


def set_agama_units(config: dict[str, Any]) -> None:
    """Set AGAMA units from the configuration."""

    agama = require_agama()
    units = config.get("host", {}).get("agama_units", {})
    agama.setUnits(
        length=float(units.get("length", 1.0)),
        velocity=float(units.get("velocity", 1.0)),
        mass=float(units.get("mass", 1.0)),
    )


def make_host_potential(config: dict[str, Any]):
    """Build a multi-component AGAMA potential from ``config``.

    Returns
    -------
    agama.Potential
        Sum of enabled disk, bulge, and halo components.

    Notes
    -----
    The component keyword names follow common AGAMA Python conventions. If a
    local AGAMA version expects different aliases, adjust this small translation
    layer rather than downstream orbit code.
    """

    agama = require_agama()
    set_agama_units(config)
    components_config = config.get("host", {}).get("components", {})
    components = []

    disk = components_config.get("disk", {})
    if disk.get("enabled", False):
        components.append(
            agama.Potential(
                type=disk.get("type", "MiyamotoNagai"),
                mass=float(disk["mass_msun"]),
                scaleRadius=float(disk["scale_radius_kpc"]),
                scaleHeight=float(disk["scale_height_kpc"]),
            )
        )

    bulge = components_config.get("bulge", {})
    if bulge.get("enabled", False):
        components.append(
            agama.Potential(
                type=bulge.get("type", "Spheroid"),
                mass=float(bulge["mass_msun"]),
                scaleRadius=float(bulge["scale_radius_kpc"]),
                gamma=float(bulge.get("gamma", 1.0)),
                beta=float(bulge.get("beta", 4.0)),
                outerCutoffRadius=float(bulge.get("outer_cutoff_radius_kpc", 0.0)),
            )
        )

    halo = components_config.get("halo", {})
    if halo.get("enabled", False):
        components.append(
            agama.Potential(
                type=halo.get("type", "NFW"),
                mass=float(halo["mass_msun"]),
                scaleRadius=float(halo["scale_radius_kpc"]),
            )
        )

    if not components:
        raise ValueError("No enabled host-potential components were configured")
    if len(components) == 1:
        return components[0]
    return agama.Potential(*components)


def agama_time_from_gyr(t_gyr: float, config: dict[str, Any]) -> float:
    """Convert Gyr to AGAMA/NEMO time units of kpc/(km/s)."""

    return float(t_gyr) / float(config["units"]["kpc_per_kms_in_gyr"])


def gyr_from_agama_time(t_code: float, config: dict[str, Any]) -> float:
    """Convert AGAMA/NEMO time units of kpc/(km/s) to Gyr."""

    return float(t_code) * float(config["units"]["kpc_per_kms_in_gyr"])


def write_nemo_combined_accfile(config: dict[str, Any], path: str | Path | None = None) -> Path:
    """Write a NEMO/falcON ``Combined`` acceleration file for the host.

    The falcON external acceleration modules expect gravitational amplitudes in
    velocity-squared units. For Miyamoto-Nagai and Dehnen/Hernquist components
    this means ``G*M`` in ``kpc (km/s)^2``. The NFW falcON module is parameterized
    by ``v_c,max`` rather than by a total mass, so the config provides
    ``vc_max_kms`` explicitly.
    """

    nemo_cfg = config.get("nemo", {})
    ext_cfg = nemo_cfg.get("external_acceleration", {})
    out = Path(path or ext_cfg.get("accfile", "outputs/ic/host_external.acc"))
    out.parent.mkdir(parents=True, exist_ok=True)

    g = float(config["units"]["G_kpc_kms2_msun"])
    components_config = config.get("host", {}).get("components", {})
    lines = [
        "# NEMO/falcON Combined acceleration file generated from config.yaml",
        "# Parameter units: kpc, km/s, Msun; GM values include G.",
    ]

    disk = components_config.get("disk", {})
    if disk.get("enabled", False):
        gm = g * float(disk["mass_msun"])
        lines.extend(
            [
                "accname=MiyamotoNagai",
                f"accpars=0,{gm:.16g},{float(disk['scale_radius_kpc']):.16g},{float(disk['scale_height_kpc']):.16g}",
            ]
        )

    bulge = components_config.get("bulge", {})
    if bulge.get("enabled", False):
        gm = g * float(bulge["mass_msun"])
        gamma = float(bulge.get("gamma", 1.0))
        core = float(bulge.get("core_radius_kpc", 0.0))
        lines.extend(
            [
                "accname=Dehnen",
                f"accpars=0,{gamma:.16g},{gm:.16g},{float(bulge['scale_radius_kpc']):.16g},{core:.16g}",
            ]
        )

    halo = components_config.get("halo", {})
    if halo.get("enabled", False):
        if "vc_max_kms" not in halo:
            raise ValueError(
                "NEMO's falcON NFW acceleration needs host.components.halo.vc_max_kms. "
                "Set this explicitly rather than inferring it from an ambiguous NFW mass."
            )
        lines.extend(
            [
                "accname=NFW",
                f"accpars=0,{float(halo['scale_radius_kpc']):.16g},{float(halo['vc_max_kms']):.16g}",
            ]
        )

    if not any(line.startswith("accname=") for line in lines):
        raise ValueError("No enabled host components were available for NEMO accfile generation")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
