# Lotka-Volterra Predator-Prey Phase Portrait & Hamiltonian Sandbox

- **Batch / Slot**: `20261231-g29r` / `P10`
- **Category**: `F` (Interactive / Systems)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `web/index.html`

## Overview

Interactive browser phase-portrait and time-series sandbox paired with a validated Python RK4 solver verifying conservation of the Lotka-Volterra Hamiltonian first integral H(x, y).

## Core Mechanism

4th-order Runge-Kutta integrator with strict positive/finite parameter validation, live alpha/beta/delta/gamma sliders, auto-scaled phase/time canvases, equilibrium marker, and click-to-spawn trajectories.

## Key V2 Adversarial Review Remediations

Added interactive alpha/beta/delta/gamma controls, dynamic auto-scaling axes/legend, equilibrium marker, viewport meta, bool/NaN parameter rejection, and RK4 non-positive overshoot guard.

## Verified Reference Projects & Gap Analysis

- https://github.com/dh4gan/lotka-volterra
- https://github.com/smkalami/lotka-volterra-in-python
- https://github.com/scipy/scipy/blob/main/scipy/optimize/_optimize.py

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
