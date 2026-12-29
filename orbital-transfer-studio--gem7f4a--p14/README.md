# Orbital Transfer Studio (`P14`)

- **Project ID**: `orbital-transfer-studio--gem7f4a--p14`
- **Batch**: `20261230-gem-7f4a` | **Category**: `F` (工程、科研与算法) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `index.html`

## Overview
Interactive 2D N-body & patched-conic orbital transfer studio featuring Hohmann, Bi-Elliptic, Gravity Assist Slingshot, and High-Eccentricity presets, toggleable Velocity-Verlet / RK4 / Euler integrators, live energy-drift telemetry, and Python numerical verifier.

## References (>= 3)
- **Curtis, Orbital Mechanics for Engineering Students** (https://www.elsevier.com/books/orbital-mechanics-for-engineering-students/curtis/978-0-08-102133-0): Interactive real-time mission sandbox with live energy-drift chart
- **Hairer et al., Geometric Numerical Integration** (https://www.springer.com/gp/book/9783540306634): Side-by-side live & Python 20-orbit energy drift comparison (Euler 57.6% vs Verlet 0.076% vs RK4 2.9e-5%)
- **Kerbal Space Program / NASA GMAT** (https://software.nasa.gov/software/GSC-17177-1): Lightweight browser-native patched-conic & manual impulse burn trainer

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Fixed planet substep evaluation in Verlet/RK4 (evaluating planet position at t, t+dt/2, t+dt instead of frozen t+dt), guarded zero-velocity manual burns, and aligned Python verifier docstring to 20 orbits.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
