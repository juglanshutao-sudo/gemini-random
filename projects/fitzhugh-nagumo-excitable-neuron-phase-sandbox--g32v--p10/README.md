# FitzHugh-Nagumo Excitable Neuron Phase-Plane & Hopf Bifurcation Sandbox

- **Batch / Slot**: `20261231-g32v` / `P10`
- **Category**: `B` (Interactive / Systems / AI)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `web/index.html`

## Overview
Interactive HTML5 Canvas + Python RK4 FitzHugh-Nagumo excitable neuron phase-plane studio displaying cubic/linear nullclines, real-time equilibria stability classification, Hopf bifurcation thresholds, and click-to-seed voltage/recovery trajectories.

## Core Mechanism
RK4 ODE integrator for dv/dt = v - v^3/3 - w + I_ext, dw/dt = eps*(v + a - b*w) with analytical cubic equilibrium solver, Jacobian trace/determinant Hopf stability analysis, hysteresis spike detector, and interactive web phase-plane/timeseries canvas.

## Reference Projects & Gap Analysis
- https://github.com/praveenv253/compneuro/blob/master/assignment2/fitzhugh-nagumo.py
- https://github.com/mlysy/rodeo
- https://github.com/gdetor/differential_equations_dnn
- https://github.com/Willcox-Research-Group/affine-parametric-opinf

**Gap Analysis**: Academic FHN scripts plot static trajectories without live parameter manipulation or analytical Hopf stability markers. This studio pairs a tested Python RK4/bifurcation engine with a zero-dependency Canvas UI showing equilibria stability and true finite-width current pulses.

## V2 Remediation Highlights
Added analytical Hopf bifurcation boundary solver, b==0 edge guard, hysteresis spike counter preventing chattering double-counts, and JS equilibria markers + true pulse-duration window.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
