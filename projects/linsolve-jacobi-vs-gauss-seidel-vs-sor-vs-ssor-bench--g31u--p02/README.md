# Stationary Iterative Linear Solvers Benchmark (Jacobi vs Gauss-Seidel vs SOR vs SSOR)

**Batch**: `20261231-g31u` | **Slot**: `P02` | **Category**: `F` | **Stage**: `V3`

## Overview
BLAS-equalized, work-normalized benchmark comparing Jacobi, Gauss-Seidel, Young-optimal SOR (ω*), and tuned SSOR across 2D Poisson, Anisotropic 2D (1:8), Dense Diagonally Dominant SPD, and 1D Tridiagonal regimes.

## Core Mechanism
Matrix-splitting `scipy.linalg.solve_triangular` implementations for GS/SOR/SSOR (eliminating Python-loop vs BLAS timing bias), equivalent-sweep normalization (SSOR = 2 sweeps/iter), spectral-radius validation, and full convergence traces to tol=1e-8.

## Reference Projects & Gap Analysis
- https://github.com/awnonbhowmik/Jacobi-Gauss-Seidel-and-SOR-Method
- https://github.com/nickklos10/cot-4500-as4
- https://github.com/Jakuska/laplace_equation

**Gap Analysis**: Classroom reference repos typically loop in pure Python for GS/SOR while vectorizing Jacobi, omit SSOR 2-sweep accounting, and skip zero-diagonal/Property-A validation; this benchmark equalizes BLAS execution tiers and normalizes all curves to equivalent sweeps.

## Benchmark Visualization (V2 Verified)

![Benchmark Results](assets/benchmark.png)

## Verified V2 Results & Testing
- **Poisson 2D (tol=1e-8, 6 seeds, 100% conv)**: `SOR (ω*)` **36.8 ± 0.7 sweeps** (`0.58 ms`) vs `SSOR (ω_ssor)` **79.7 ± 5.3** (`1.21 ms`), `Gauss-Seidel` **188.0 ± 11.1** (`2.56 ms`), `Jacobi` **386.0 ± 14.9** (`3.02 ms`).
- **Tridiag 1D (ε=0.05, 100% conv)**: `SOR (ω*)` **75.3 ± 0.9 sweeps** (`0.96 ms`) vs `Jacobi` **639.0 ± 18.1 sweeps** (`4.33 ms`).

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P02` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)): Replaced Python-loop GS/SOR/SSOR with BLAS-backed `solve_triangular` (reversing V1's false Jacobi wall-clock advantage); normalized all plots to equivalent sweeps (SSOR=2/iter) with dedicated SSOR ω tuning; added zero-diagonal, Ostrowski-Reich (0,2), and spectral-radius guards; raised cap=800 with dashed cap line, full Panel A traces, and log-scale Panel D.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/benchmark.py`
