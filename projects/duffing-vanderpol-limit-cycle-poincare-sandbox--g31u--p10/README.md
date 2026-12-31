# Duffing & Van der Pol Phase-Portrait + Poincaré Section Sandbox

**Batch**: `20261231-g31u` | **Slot**: `P10` | **Category**: `B` | **Stage**: `V3`

## Overview
Interactive RK4 nonlinear-oscillator sandbox and Python numerical engine for forced Duffing chaos and Van der Pol limit cycles with exact linearly interpolated Poincaré stroboscopic sections.

## Core Mechanism
4th-order Runge-Kutta integrator with exact `t = k·T` linear interpolation (zero stroboscopic phase drift), parameter validation (`omega > 0`, `dt > 0`), and dual-canvas phase-portrait + waveform Web UI overlaying amber Poincaré points.

## Reference Projects & Gap Analysis
- https://github.com/vkulkar/Duffing
- https://github.com/dynamicslab/modified-SINDy/blob/master/ReadMe.md
- https://github.com/MichaelMillerCSU/Koopman-online-updated-MPC

**Gap Analysis**: Script-only Duffing repos lack interactive browser exploration and often sample Poincaré points at rounded integer timesteps (accumulating phase drift); this studio provides exact interpolated stroboscopic sections in both Python and browser canvas.

## Verified V2 Results & Testing
- **Tests**: 2/2 `unittest` + `node --check web/app.js` passed.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P10` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Systems & Interactive QA reviewer (R5)): Added `omega > 0` and `dt > 0` validation; replaced integer-step rounding with exact `t = k·T` linear interpolation for Poincaré sections; upgraded Web UI to render live Poincaré points and expose `delta` & `omega` sliders.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `web/index.html`
