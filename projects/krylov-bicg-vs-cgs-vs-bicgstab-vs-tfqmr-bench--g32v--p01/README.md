# Unsymmetric Krylov Linear Solvers Benchmark (BiCG vs CGS vs BiCGSTAB vs TFQMR)

- **Batch / Slot**: `20261231-g32v` / `P01`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/benchmark.py`

## Overview
Controlled 10-seed benchmark comparing BiCG, CGS, BiCGSTAB, and TFQMR across 4 unsymmetric/non-normal/indefinite regimes (ConvDiff_Pe5, ConvDiff_Pe40, NonNormal_g1.4, Indefinite_N100) with true relative residual verification, all-trial median+IQR matvecs and wall-clock time.

## Core Mechanism
Scale-invariant breakdown guards, BiCG-scoped A.T transpose, exact in-loop matvec accounting for TFQMR, and median+IQR convergence trajectories exposing BiCGSTAB's 10% convergence collapse on real indefinite systems vs 100% convergence for BiCG/CGS/TFQMR.

## V2 Verified Benchmark Highlights (`results/summary.json`)

| Regime | BiCG Conv / Med Matvecs | CGS Conv / Med Matvecs | BiCGSTAB Conv / Med Matvecs | TFQMR Conv / Med Matvecs |
| --- | --- | --- | --- | --- |
| ConvDiff_Pe5 | 100% / 74.0 | 100% / 45.0 | 100% / 43.0 | 100% / 50.0 |
| ConvDiff_Pe40 | 100% / 74.0 | 100% / 42.0 | 100% / 48.5 | 100% / 43.0 |
| NonNormal_g1.4 | 100% / 48.0 | 100% / 26.0 | 100% / 26.0 | 100% / 29.0 |
| Indefinite_N100 | 100% / 312.0 | 100% / 391.0 | 10% / 700.0 | 100% / 413.0 |

![V2 Benchmark Chart](assets/benchmark.png)
## Reference Projects & Gap Analysis
- https://github.com/PythonOptimizers/pykrylov/blob/master/pykrylov/bicgstab/bicgstab.py
- https://github.com/ribesstefano/GPU-accelerated-Finite-Element-Method-using-Python-and-CUDA/blob/main/TRA105_GPU_accelerated_Computational_Methods_using_Python_and_CUDA.ipynb
- https://github.com/zhaonat/py-maxwell-fd3d

**Gap Analysis**: Reference implementations typically cover a single Krylov variant (e.g., pykrylov BiCGSTAB) or focus on domain-specific PDEs without controlled apples-to-apples matvec and true-residual instrumentation across non-normal and indefinite spectra. This benchmark unifies all 4 transpose/transpose-free Lanczos-type solvers under identical stopping criteria, exact matvec counting, and multi-seed uncertainty reporting.

## V2 Remediation Highlights
Removed dead TFQMR first loop, moved A.T.copy() inside BiCG only, added scale-invariant breakdown guards (1e-30 * norm_scale), counted exact in-loop A@x in TFQMR, replaced Panel C with all-seed Indefinite_N100 trajectories, and unified top shared legend with all-trial median+IQR.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
