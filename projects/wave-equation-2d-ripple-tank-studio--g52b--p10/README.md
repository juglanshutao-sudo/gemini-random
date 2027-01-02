# 2D Wave Equation Ripple Tank & Double-Slit Interference Studio (HiDPI Canvas + Python FDTD)

**Batch**: `20270102-g52b` | **Slot**: `P10` | **Category**: `A` | **Status**: `V3`

## Overview
Interactive 2D finite-difference time-domain (FDTD) acoustic/water wave ripple tank studio with double-slit diffraction, Mur absorbing boundaries, point/plane wave emitters, drawable barrier walls, and matched pure-Python solver with unit tests.

## Key Result
Maintains CFL-stable 2D wave propagation with real-time double-slit interference fringes on a cached HiDPI offscreen canvas (zero per-frame canvas allocations) and verified Python FDTD parity.

## Reference Projects & Gap Analysis
- [Falstad 2D Ripple Tank Applet](https://www.falstad.com/ripple/) — *Gap*: Classic browser ripple tank; our studio pairs a modern zero-dependency HiDPI Canvas UI with an inspectable, unit-tested Python FDTD reference engine.
- [PhET Wave Interference Simulation](https://phet.colorado.edu/en/simulations/wave-interference) — *Gap*: Heavy framework bundle; our studio offers instant offline double-slit presets, interactive wall drawing, and CFL stability verification.
- [Taflove & Hagness — Computational Electrodynamics (FDTD)](https://en.wikipedia.org/wiki/Finite-difference_time-domain_method) — *Gap*: Textbook FDTD theory; our studio brings Mur absorbing boundaries and energy-decay checks into an interactive sandbox.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + node --check PASS
- **Review Summary**: Audited by R5 Studios & Systems QA. V2 added NaN/Inf/bool parameter guards in Python solver and eliminated per-frame offscreen canvas allocation in web/app.js; unittest and node --check pass. Live Chromium screenshot blocked by sandbox zygote.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
