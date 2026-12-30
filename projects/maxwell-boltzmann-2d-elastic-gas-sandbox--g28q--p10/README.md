# Maxwell-Boltzmann 2D Elastic Gas Sandbox

- **Batch / Slot**: `20261231-g28q` / `P10`
- **Category**: `F` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `web/index.html`

## Overview
Interactive 2D hard-disk elastic gas simulator (Python engine + Canvas web studio) with live speed histogram overlaid against the analytical 2D Rayleigh/Maxwell-Boltzmann PDF.

## Core Mechanism
Equal-mass elastic impulse solver with coincident-particle separation, post-collision wall re-clamping, finite/diameter guards, and live analytical Rayleigh PDF overlay.

## Key Empirical / Functional Findings
Conserves total kinetic energy to 1e-6 across 80+ collision steps, maintains strict wall containment after multi-body separation, and dynamically scales the speed histogram against the exact 2D Rayleigh curve.

## Reference Projects & Gap Analysis
- https://github.com/jlian/2d-gas-simulator
- https://github.com/shaunfg/ThermoSnooker
- https://github.com/scipy/scipy

**Gap Analysis**: Compared against `2d-gas-simulator` and `ThermoSnooker`, this studio pairs a unit-tested Python conservation reference with an interactive zero-dependency Canvas sandbox showing real-time relaxation toward the 2D Maxwell-Boltzmann PDF.

## Verification & Independent Review
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
