# Initial Detailed Prompt

Create a reproducible Python-driven project for a satellite disruption
experiment. The goal is to evolve a live satellite galaxy in a fixed,
multi-component Milky-Way-like host potential and produce orbit diagnostics,
initial conditions, N-body outputs, and publication-ready diagnostic figures.

Build the project as a small repository with clear separation between reusable
library code and executable pipeline scripts. Use Python for configuration,
orbit integration, initial-condition generation, diagnostics, and plotting. Use
AGAMA for the host potential and orbit integration. Use NEMO/gyrfalcON for the
collisionless N-body evolution of the live satellite, with command templates
kept configurable because NEMO command syntax and external-potential interfaces
vary between installations.

The repository should include:

- A `config.yaml` file containing all numerical parameters and paths.
- A `src/` package with modules for:
  - loading configuration and creating output directories;
  - constructing a disk, bulge, and halo host potential with AGAMA;
  - integrating the satellite centre-of-mass orbit;
  - sampling a Plummer satellite model;
  - writing ASCII, NumPy, and NEMO-compatible initial conditions;
  - constructing and running the configured gyrfalcON command;
  - reading snapshots for diagnostics;
  - plotting orbit, particle, diagnostic, and animation products.
- A `scripts/` directory with command-line stages:
  - `01_integrate_orbit.py`;
  - `02_make_satellite_ic.py`;
  - `03_run_simulation.py`;
  - `04_analyze_snapshots.py`;
  - `05_make_animation.py`.
- An `outputs/` layout for orbits, initial conditions, snapshots, diagnostics,
  and figures.
- A `requirements.txt` for ordinary Python dependencies.
- A README with complete install and run instructions.

Use kpc, km/s, Msun, and Gyr as user-facing units. Store the conversion from
Gyr to the AGAMA/NEMO time unit of kpc/(km/s) in the configuration. Keep the
default numerical values suitable for testing the pipeline, but state clearly
that they are not calibrated scientific conclusions.

The default host should contain:

- a Miyamoto-Nagai disk;
- a spheroidal bulge;
- an NFW halo.

The default satellite should be a one-component Plummer sphere with configurable
mass, scale radius, particle number, random seed, and orbit insertion time.
Leave a clear TODO for replacing it with a two-component
stars-plus-dark-matter equilibrium dwarf model.

The pipeline should:

1. Integrate the satellite COM orbit in the fixed host.
2. Sample the Plummer satellite and shift it onto the selected COM phase-space
   point.
3. Write ASCII and NumPy initial-condition files, and optionally convert them
   to a NEMO snapshot using a configurable command.
4. Generate a NEMO/falcON host acceleration file where possible.
5. Construct and run, or dry-run, the configured gyrfalcON command.
6. Analyze generated snapshots by computing COM position, bulk velocity,
   Lagrange radii, approximate bound mass, bound fraction, and diagnostic plots.
7. Create a projected density animation of the disruption.

Make the code defensive about optional dependencies. Import heavy packages such
as AGAMA and PyYAML only where needed, and emit clear errors if a required
package or external executable is missing. Provide a dry-run mode for NEMO
execution so users can inspect the exact command before launching a run.

Keep all machine-specific paths out of version-controlled defaults. The
committed configuration should use repository-relative paths, and any local NEMO
startup script path should be left empty or documented as a user-local setting.

Include generated initial conditions and an example density animation in the
repository, but do not commit large full simulation snapshot streams by default.
