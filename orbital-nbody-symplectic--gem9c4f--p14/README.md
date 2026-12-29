# P14 — Kepler Orbital Mechanics: Symplectic Velocity-Verlet vs Explicit Euler & RK4 Lab

- **Project ID**: `orbital-nbody-symplectic--gem9c4f--p14`
- **Batch**: `20261230-gem-9c4f` | **Category**: `F` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview
Interactive 2-body Kepler orbital integrator visualizer plus 500-orbit Python conservation verifier comparing Symplectic Velocity-Verlet against Explicit Euler and RK4 at both equal force-evaluation budgets and equal time steps.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer C flagged docstring/code orbit mismatch (500 vs 200), redundant acc() call in Verlet, and unfair equal-dt comparison giving RK4 4x more force evaluations than Verlet.
- **V3 (Fixes & Regression)**: Aligned verify_symplectic.py to 500 orbits, cached Verlet acceleration (1 force eval/step), and added equal-force-eval comparison (Verlet dt=0.025 final dE=0.00225, dL=0.0 vs RK4 dt=0.100 blowup dE=148.11, dL=0.982; Euler dE=0.6004); PASS.

## Authoritative References
- [Hairer, Lubich & Wanner — Geometric Numerical Integration (Symplectic Integrators)](https://link.springer.com/book/10.1007/3-540-30666-8)
- [Verlet (1967) Computer 'Experiments' on Classical Fluids. I, Physical Review](https://journals.aps.org/pr/abstract/10.1103/PhysRev.159.98)
- [Yoshida (1990) Construction of Higher Order Symplectic Integrators, Physics Letters A](https://doi.org/10.1016/0375-9601(90)90092-3)
