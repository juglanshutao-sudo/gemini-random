# Adversarial Review & V2 Remediation Log — P02 (`linsolve-jacobi-vs-gauss-seidel-vs-sor-vs-ssor-bench--g31u--p02`)

- **Batch**: `20261231-g31u`
- **Reviewers**: 3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)
- **Visual Verification**: `verified_v1_and_v2_matplotlib_png`

## V1 -> V2 Remediation Summary
Replaced Python-loop GS/SOR/SSOR with BLAS-backed `solve_triangular` (reversing V1's false Jacobi wall-clock advantage); normalized all plots to equivalent sweeps (SSOR=2/iter) with dedicated SSOR ω tuning; added zero-diagonal, Ostrowski-Reich (0,2), and spectral-radius guards; raised cap=800 with dashed cap line, full Panel A traces, and log-scale Panel D.

## V2 Verification Results
- **Poisson 2D (tol=1e-8, 6 seeds, 100% conv)**: `SOR (ω*)` **36.8 ± 0.7 sweeps** (`0.58 ms`) vs `SSOR (ω_ssor)` **79.7 ± 5.3** (`1.21 ms`), `Gauss-Seidel` **188.0 ± 11.1** (`2.56 ms`), `Jacobi` **386.0 ± 14.9** (`3.02 ms`).
- **Tridiag 1D (ε=0.05, 100% conv)**: `SOR (ω*)` **75.3 ± 0.9 sweeps** (`0.96 ms`) vs `Jacobi` **639.0 ± 18.1 sweeps** (`4.33 ms`).

## Environment Disclosures
- `completed_local_pending_remote_push`: No GitHub PAT is configured in the sandbox; full multi-branch repository archive delivered locally for one-line push.
- Headless Chromium is unavailable in the sandbox (`blocked_by_sandbox_chromium_zygote`); all 4 Exploration R&D `assets/benchmark.png` charts were directly visually inspected in V1 and V2, and Web UIs were validated via `node --check web/app.js` and Python `unittest`.
