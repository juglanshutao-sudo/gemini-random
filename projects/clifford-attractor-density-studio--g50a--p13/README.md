# Clifford Strange Attractor Log-Density & Lyapunov Studio

- **Batch**: `20270101-g50a` | **Slot**: `P13` | **Category**: `D` | **Track**: `standard` | **Stage**: `V3`

## Overview

Interactive HiDPI Canvas & Python studio rendering Clifford strange attractors via log-density histogram tone mapping and Jacobian maximal Lyapunov exponent estimation.

## Reference Projects & Gap Analysis

- [Paul Bourke Clifford Attractors](https://paulbourke.net/fractals/clifford/): Mathematical gallery; our studio adds interactive parameter exploration, log-density rendering, and numerical Lyapunov exponent estimation.
- [Chaotica](https://www.chaoticafractals.com/): Commercial fractal flame renderer; our zero-dependency HTML5 Canvas + Python engine is open and reproducible.
- [Datashader Clifford Attractor](https://datashader.org/user_guide/Points.html): Heavy Python/Numba rasterizer; our pure-Python + Canvas studio runs interactively with zero external dependencies.

## Key Verification & Empirical Findings (V2 -> V3)

Verified log-density histogram accumulation, positive Lyapunov exponent for chaotic presets, negative Lyapunov exponent for contractive fixed-point regimes, `burn_in` validation, and JS syntax (`node --check`).

## Independent Adversarial Review & V2 Remediation Summary

- R5 (Studios & Systems QA): Flagged missing `burn_in` validation and contractive fixed-point Lyapunov test coverage (P2). Added validation and contractive-regime unit test in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && node --check web/app.js
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
- Browser rendering note: `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`; Python engine verified via `unittest`).
