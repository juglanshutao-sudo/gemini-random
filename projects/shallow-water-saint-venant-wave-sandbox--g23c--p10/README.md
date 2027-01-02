# 2D Shallow Water (Saint-Venant) Lax-Friedrichs Wave Sandbox

- **Batch / Slot**: `20261231-g23c` / `P10`
- **Domain**: `A` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Conservation-verified 2D Saint-Venant Lax-Friedrichs simulator with adaptive CFL substepping and an interactive HTML5 Canvas wave tank (Pause/Step/Reset/Presets/live CFL & Mass HUD).

## V2 Adversarial Review & Remediation Highlights
Enforced full characteristic CFL (|u|+sqrt(gh)) with adaptive substepping & strict_cfl guard preventing NaN blowups; zeroed dry-bed velocities; added full nonlinear advection + Pause/Step/Reset/Presets/HUD to web/app.js.

## Environment & Visual Verification Note
- Interactive web/app.js syntax-checked via node --check; headless browser screenshot status: blocked_by_sandbox_chromium_zygote.

## Verified Reference Projects & Literature
- https://en.wikipedia.org/wiki/Shallow_water_equations
- https://www.cambridge.org/core/books/finite-volume-methods-for-hyperbolic-problems/97D5D1ACB1926DA1D4D52EAD6909E2B9
- https://en.wikipedia.org/wiki/Courant%E2%80%93Friedrichs%E2%80%93Lewy_condition
- https://en.wikipedia.org/wiki/Lax%E2%80%93Friedrichs_method

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
