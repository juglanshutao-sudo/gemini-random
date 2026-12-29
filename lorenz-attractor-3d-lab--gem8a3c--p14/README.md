# 3D Lorenz Attractor & Benettin Lyapunov Divergence Lab (`P14`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `F`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Interactive 3D projected RK4 Lorenz attractor visualizer with twin diverging trajectories, real-time Benettin tangent-renormalized maximal Lyapunov exponent readout, and Python numerical verifier (lambda1=0.9804, max_radius=48.003).

## V2 → V3 Independent Review & Hardening
Reviewer C reproduced verify_lorenz.py (lambda1=0.9804, max_radius=48.003) and caught MAJOR defect in V1 index.html Lyapunov readout (missing Benettin renormalization, under-reporting 0.35–0.51); V3 replaced HTML estimator with true Benettin tangent renormalization matching verify_lorenz.py.

## References
- [Lorenz (1963) Deterministic Nonperiodic Flow (Journal of the Atmospheric Sciences)](https://journals.ametsoc.org/view/journals/atsc/20/2/1520-0469_1963_020_0130_dnf_2_0_co_2.xml)
- [Benettin et al. (1980) Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://link.springer.com/article/10.1007/BF02128236)
- [Strogatz — Nonlinear Dynamics and Chaos (Ch. 9: Lorenz Equations)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
