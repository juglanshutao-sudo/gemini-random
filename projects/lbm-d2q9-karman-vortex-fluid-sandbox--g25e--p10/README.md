# D2Q9 Lattice Boltzmann Kármán Vortex Street Fluid Sandbox

> Batch `20261231-g25e` · Slot `P10` · Domain `A` · Category `interactive` · Stage `V3`

## Overview
Real-time 2D D2Q9 BGK Lattice Boltzmann fluid dynamics sandbox (Python verification core + interactive HTML5 Canvas UI) simulating Kármán vortex shedding behind a draggable cylinder with Zou-He velocity inlet, half-way bounce-back obstacle, and vorticity/speed/pressure field visualization.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
node --check web/app.js && python3 -m http.server 8000 --directory web
```

## V2 Adversarial Review Highlights

- Aligned Python and JS kinematic viscosity stability floor to nu >= 0.002 (tau >= 0.506) and enforced D2Q9 Mach velocity clamp u0 <= 0.2.
- Re-equilibrated newly exposed fluid nodes when dragging or resizing the cylinder in web/app.js to prevent stale bounce-back pressure shocks.
- Added zero-density division guards in JS Zou-He inlet and macroscopic velocity updates.

## Authoritative References

- [Krüger et al. (2017), The Lattice Boltzmann Method: Principles and Practice](https://www.timm-krueger.de/lattice-boltzmann-book)
- [Qian, d'Humières & Lallemand (1992), Lattice BGK Models for Navier-Stokes Equation](https://academic.oup.com/epl/article-abstract/17/6/479/9163294)
- [Kármán vortex street — Wikipedia](https://en.wikipedia.org/wiki/K%C3%A1rm%C3%A1n_vortex_street)
