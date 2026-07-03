# Satellite Disruption Experiment Journal

## 2026-07-03

- Started a reproducible Python-driven scaffold for a live satellite evolved in a fixed multi-component Milky-Way-like host.
- Created the requested directory layout under `src/`, `scripts/`, and `outputs/`.
- Installation scope check before any local package installation:
  - No package installation commands have been run.
  - Active interpreter: `python3` reports Python 3.13.5.
  - Not currently importable in this interpreter: `numpy`, `scipy`, `matplotlib`, `yaml`/PyYAML, `astropy`, `h5py`, `agama`.
  - Not currently found on `PATH`: `gyrfalcON`, `unsio2nemo`, `snapprint`.
- Proposed Python dependency tiers:
  - Required for core pipeline scripts: `numpy`, `scipy`, `matplotlib`, `pyyaml`.
  - Optional but useful for richer table/unit/file handling: `astropy`, `h5py`.
  - Required for host potentials and orbit integration as specified: `agama`.
- Proposed external-code dependency:
  - NEMO with `gyrfalcON` and any local snapshot conversion helpers or external-potential plugins needed by the local installation.
- No local installs will be attempted unless explicitly approved.
- Added `config.yaml`, reusable modules under `src/`, CLI scripts under `scripts/`,
  `requirements.txt`, and `README.md`.
- The scaffold keeps AGAMA/NEMO details configurable and defers their imports or
  executable checks to runtime where possible.
- Validation run without installing packages:
  - `python3 -m py_compile src/*.py scripts/*.py` passed.
  - Scripts were marked executable.
  - Full pipeline execution was not attempted because the active interpreter
    lacks required runtime packages and NEMO executables are not on `PATH`.
- Local venv installation:
  - Created `.venv`.
  - Upgraded `pip`, `setuptools`, and `wheel`.
  - Installed `numpy`, `scipy`, `matplotlib`, `pyyaml`, `astropy`, and `h5py`
    from `requirements.txt`.
  - Installed `agama` into `.venv`; the successful command required
    `--no-build-isolation` and AGAMA's `--yes` build option so Eigen could be
    fetched non-interactively.
  - Verified imports for all Python dependencies.
  - `gyrfalcON` and `snapprint` are still not visible on `PATH`; these are
    external NEMO tools, not venv Python packages.
- Post-install validation in `.venv`:
  - Verified imports for `numpy 2.5.0`, `scipy 1.18.0`, `matplotlib 3.11.0`,
    `pyyaml 6.0.3`, `astropy 8.0.0`, `h5py 3.16.0`, and `agama`.
  - `python scripts/01_integrate_orbit.py --config config.yaml` completed and
    wrote the COM orbit and orbit figures.
  - `python scripts/02_make_satellite_ic.py --config config.yaml --orbit-time 0.0`
    completed and wrote ASCII/NPZ satellite ICs.
  - `python scripts/04_analyze_snapshots.py --config config.yaml` completed and
    wrote diagnostics CSV plus figures.
  - `python scripts/03_run_simulation.py --config config.yaml --dry-run` prints
    the configured `gyrfalcON` command and warns that `gyrfalcON` is not on
    `PATH`; a real N-body run still requires sourcing or installing NEMO.
  - Adjusted plotting to use local `.mplconfig` and `.cache` paths with the
    non-interactive `Agg` backend, avoiding unwritable home-directory caches.
- Prepared the project for publication:
  - Restored repository-relative paths in `config.yaml`.
  - Kept generated IC products under `outputs/ic`.
  - Kept the example density GIF under `outputs/figures`.
  - Left full N-body snapshot streams untracked by default because they are
    generated outputs.
  - Removed local virtual-environment, cache, bytecode, and vendored NEMO
    source-tree artifacts from the publishable workspace.
- Added a reusable density-animation stage:
  - `scripts/05_make_animation.py`
  - `src.plotting.make_density_animation`
  - Default output: `outputs/figures/satellite_disruption_density.gif`
  - Default view: COM-centered `xy` projected log surface density.
- Generated `outputs/figures/satellite_disruption_density.gif` from the
  external NEMO snapshot stream. The GIF has 100 frames at 640x600 pixels.
