# 1D Variable-Stiffness Elastic Bar BVP Lab: FDM-2nd vs FEM-P1 vs FEM-P2

- **Batch**: `20261230-g7h5` | **Slot**: `P01` | **Category**: `F`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/run_benchmark.py`
- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Summary
Matched-DOF convergence and accuracy-vs-compute Pareto benchmark comparing 2nd-order FDM, linear FEM-P1, and quadratic FEM-P2 on a variable-stiffness 1D axial elastic bar BVP using banded solvers.

## Core Mechanism
4-point Gauss-Legendre assembly, scipy banded tridiagonal/pentadiagonal solvers with warmed median assembly+solve timing, exact h-ratio convergence order, and odd-DOF P2 validation.

## Verified V2/V3 Benchmark & Test Results
DOF=255: FDM-2nd L2=3.65e-5 (order 2.001, H1 1.000, 0.13ms); FEM-P1 L2=3.90e-5 (order 2.000, H1 1.000, Linf 1.84e-5); FEM-P2 L2=1.12e-6 (order 3.000, H1 2.000, Linf 3.43e-8, 35x more accurate than P1 at equal DOF).

## Verified References
- https://github.com/FEniCS/performance-test
- https://github.com/fenics/dolfinx
- https://github.com/dealii/dealii
- https://github.com/kinnala/scikit-fem
- https://arxiv.org/pdf/2306.08801
