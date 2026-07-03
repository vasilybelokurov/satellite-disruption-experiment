"""Live satellite initial-condition generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class ParticleSet:
    """Particle masses, positions, and velocities in physical units."""

    mass: np.ndarray
    pos: np.ndarray
    vel: np.ndarray

    def validate(self) -> None:
        """Validate array shapes, finiteness, and positive masses."""

        n = self.mass.shape[0]
        if self.pos.shape != (n, 3) or self.vel.shape != (n, 3):
            raise ValueError("Particle arrays must have shapes mass=(N,), pos=(N,3), vel=(N,3)")
        if not (np.all(np.isfinite(self.mass)) and np.all(np.isfinite(self.pos)) and np.all(np.isfinite(self.vel))):
            raise ValueError("Particle arrays contain non-finite values")
        if not np.all(self.mass > 0):
            raise ValueError("All particle masses must be positive")


def sample_plummer_sphere(
    total_mass_msun: float,
    scale_radius_kpc: float,
    n_particles: int,
    random_seed: int,
    g_kpc_kms2_msun: float,
) -> ParticleSet:
    """Sample an isotropic equilibrium Plummer sphere.

    The sampler follows the standard Aarseth-Henon-Wielen rejection method for
    the Plummer distribution function. Positions are in kpc, velocities in km/s,
    and masses in Msun.
    """

    if total_mass_msun <= 0 or scale_radius_kpc <= 0 or n_particles <= 0:
        raise ValueError("Plummer mass, scale radius, and N must be positive")

    rng = np.random.default_rng(random_seed)
    mass = np.full(n_particles, total_mass_msun / n_particles, dtype=float)

    u = rng.uniform(0.0, 1.0, n_particles)
    radius = scale_radius_kpc / np.sqrt(u ** (-2.0 / 3.0) - 1.0)
    pos = radius[:, None] * _random_unit_vectors(rng, n_particles)

    q = _sample_plummer_speed_fractions(rng, n_particles)
    v_escape = np.sqrt(2.0 * g_kpc_kms2_msun * total_mass_msun / np.sqrt(radius**2 + scale_radius_kpc**2))
    vel = (q * v_escape)[:, None] * _random_unit_vectors(rng, n_particles)

    particles = ParticleSet(mass=mass, pos=pos, vel=vel)
    recenter_particles(particles)
    particles.validate()
    return particles


def _random_unit_vectors(rng: np.random.Generator, n: int) -> np.ndarray:
    phi = rng.uniform(0.0, 2.0 * np.pi, n)
    cos_theta = rng.uniform(-1.0, 1.0, n)
    sin_theta = np.sqrt(1.0 - cos_theta**2)
    return np.column_stack((sin_theta * np.cos(phi), sin_theta * np.sin(phi), cos_theta))


def _sample_plummer_speed_fractions(rng: np.random.Generator, n: int) -> np.ndarray:
    q = np.empty(n, dtype=float)
    filled = 0
    while filled < n:
        batch = max(1024, n - filled)
        x = rng.uniform(0.0, 1.0, batch)
        y = rng.uniform(0.0, 0.1, batch)
        accept = y < x**2 * (1.0 - x**2) ** 3.5
        accepted = x[accept]
        take = min(accepted.size, n - filled)
        if take:
            q[filled : filled + take] = accepted[:take]
            filled += take
    return q


def recenter_particles(particles: ParticleSet) -> None:
    """Remove finite-N center-of-mass offsets from a particle set."""

    total_mass = particles.mass.sum()
    com = np.sum(particles.mass[:, None] * particles.pos, axis=0) / total_mass
    bulk = np.sum(particles.mass[:, None] * particles.vel, axis=0) / total_mass
    particles.pos -= com
    particles.vel -= bulk


def shift_to_com(particles: ParticleSet, phase_space: np.ndarray) -> ParticleSet:
    """Shift particle coordinates to a chosen COM phase-space point."""

    phase_space = np.asarray(phase_space, dtype=float)
    if phase_space.shape != (6,):
        raise ValueError("phase_space must have shape (6,)")
    shifted = ParticleSet(
        mass=particles.mass.copy(),
        pos=particles.pos + phase_space[:3],
        vel=particles.vel + phase_space[3:],
    )
    shifted.validate()
    return shifted


def make_plummer_satellite(config: dict[str, Any], phase_space: np.ndarray) -> ParticleSet:
    """Create and shift a Plummer satellite from the configuration."""

    sat = config["satellite"]
    units = config["units"]
    particles = sample_plummer_sphere(
        total_mass_msun=float(sat["mass_msun"]),
        scale_radius_kpc=float(sat["scale_radius_kpc"]),
        n_particles=int(sat["n_particles"]),
        random_seed=int(sat.get("random_seed", 1)),
        g_kpc_kms2_msun=float(units["G_kpc_kms2_msun"]),
    )
    return shift_to_com(particles, phase_space)

