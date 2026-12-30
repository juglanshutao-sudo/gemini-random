# Missing-Data Imputation Benchmark (Mean / kNN / IterRidge MICE / SoftSVD)

- **Batch / Slot**: `20261231-g28q` / `P02`
- **Category**: `E` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/benchmark.py`

## Overview
Controlled missing-data imputation benchmark comparing Mean, BLAS-vectorized kNN(k=5), Iterative Ridge (MICE), and convex nuclear-norm SoftSVD across MCAR, MAR, MNAR, and nonlinear Cluster-MAR regimes.

## Core Mechanism
BLAS-vectorized masked Euclidean kNN, pure convex singular-value-thresholding SoftSVD without oracle rank leakage, 10-seed evaluation with warmup + log-y runtime IQR bars.

## Key Empirical / Functional Findings
Across 10 seeds (180x10), IterRidge wins linear regimes (NRMSE 0.332 MCAR / 0.341 MAR / 0.392 MNAR) while vectorized kNN(k=5) wins nonlinear Cluster-MAR (0.264 vs IterRidge 0.302 and SoftSVD 0.415). Median runtimes on Linear_MAR: Mean 0.07 ms, SoftSVD 2.91 ms, IterRidge 5.88 ms, kNN 10.19 ms.

## Benchmark Visual
![Benchmark Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- https://github.com/iskandr/fancyimpute
- https://github.com/AnotherSamWilson/miceforest
- https://miceforest.readthedocs.io/

**Gap Analysis**: Compared against `fancyimpute` and `miceforest`, this benchmark removes oracle rank leakage in SVD, vectorizes kNN on equal NumPy footing, and contrasts linear vs nonlinear cluster missingness in a self-contained reproducible suite.

## Verification & Independent Review
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Visual Verification**: `verified_via_view_file`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
