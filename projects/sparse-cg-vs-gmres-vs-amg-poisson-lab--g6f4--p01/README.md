# Sparse Linear Solver Lab: CG vs GMRES(20) vs PCG-IC0 vs Multigrid Line-GS

- **Batch**: `20261230-g6f4` | **Slot**: `P01` | **Category**: `F`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/run_benchmark.py`
- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Summary
Anisotropic 2D Poisson sparse solver benchmark comparing CG, GMRES(20), PCG-Jacobi, PCG-IC(0) with Manteuffel shift, Point-GS Geometric Multigrid, and Zebra Line-GS Multigrid across eps_x in {1.0, 0.05, 0.005}.

## Core Mechanism
Broad-spectrum RHS forcing, Zebra y-line tridiagonal multigrid smoother (MG-LineGS), warmed median setup/solve timing split, strict GMRES(m) max_matvecs budget + true residual check, and residual-vs-work-units visualization.

## Verified V2/V3 Benchmark & Test Results
31x31 grid (tol=1e-8): eps_x=1.0 MG-PointGS 7 cyc (46.7 wu, 8.06ms), MG-LineGS 5 cyc (50.0 wu, 33.15ms), PCG-IC0 34 iters (68.0 wu, setup 8.04ms + solve 27.72ms), CG 92 iters (3.76ms), GMRES(20) 204 iters (11.49ms); eps_x=0.05 MG-LineGS 5 cyc vs MG-PointGS 30 cyc; eps_x=0.005 MG-PointGS stalls (45 cyc, res=2.11e-5) while MG-LineGS converges in 3 cyc (30.0 wu, res=1.58e-9, 16.90ms) and PCG-IC0 in 11 iters (22.0 wu).

## Verified References
- http://ftp.demec.ufpr.br/multigrid/Bibliografias/Briggs_et_al_2000_Tutorial_with_corrections.pdf
- https://github.com/pyamg/pyamg
- https://docs.scipy.org/doc/scipy-1.18.0/reference/sparse.linalg.html
- https://arxiv.org/abs/2403.00743
