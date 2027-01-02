# Covariance Estimators Benchmark (Sample vs Ledoit-Wolf vs OAS vs Adaptive Regularized Tyler M-Estimator)

- **Batch / Slot**: `20261231-g30t` / `P02`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/benchmark.py`

## Overview

Controlled 12-seed covariance estimation benchmark (p=30) comparing Sample Covariance, Ledoit-Wolf, Oracle Approximating Shrinkage (OAS), and Adaptive-Alpha Regularized Tyler M-Estimator across Gaussian well-posed, high-dimensional (p/n=0.67), Student-t(ν=3), and 10% outlier contamination regimes.

## Core Mechanism

Exact Ledoit-Wolf and OAS shrinkage estimators, Chen-Wiesel-Hero adaptive shrinkage Tyler M-estimator with safe pseudoinverse/zero-quad guards, scale-normalized Frobenius error, Stein's loss, and out-of-sample GMV portfolio risk ratio.

## Reference Projects & Gap Analysis

- https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/covariance/_empirical_covariance.py
- https://github.com/microprediction/precise
- https://github.com/skfolio/skfolio/issues/484

**Gap Analysis**: Standard libraries implement Ledoit-Wolf and OAS but lack an adaptive-alpha Regularized Tyler M-estimator benchmarked directly on both high-dimensional Gaussian shrinkage and heavy-tail/outlier portfolio GMV risk under identical scale-normalized metrics.

## Benchmark Visualization

![Benchmark Results](assets/benchmark.png)

## Key Verified Results

- **Gaussian Well-Posed (n=300, p/n=0.10)**: All 4 estimators align closely (Frob 0.200–0.206; GMV risk ratio 1.039–1.053).
- **High-Dim Gaussian (n=45, p/n=0.67)**: Ledoit-Wolf and OAS slash GMV risk ratio from **1.851** (Sample) down to **1.143 / 1.137** (Frob 0.438 vs 0.516); Adaptive Tyler achieves **1.192**.
- **Heavy-Tail Student-t (ν=3, n=120)**: Adaptive Tyler achieves **0.314** normalized Frobenius error—less than half of Sample (**0.707**) and OAS (**0.655**) and 40% below Ledoit-Wolf (**0.525**).
- **10% Outlier Contamination (8× scale)**: Adaptive Tyler stays completely invariant at **0.315** Frob / **1.104** GMV ratio vs Sample (**0.886** / **1.405**) and OAS (**0.823** / **1.253**).

## V0–V3 Iteration Summary

- **V0**: Registered slot `P02` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)) followed by targeted fixes: Replaced fixed reg=0.05 on Tyler with adaptive Chen-Wiesel-Hero shrinkage, fixed zero-quad weight blowup and removed dead phi_mat code, added ±1 SD bars on Panel B GMV ratio, annotated LW/OAS overlap (|Δ|<=0.002) on Panel C, and added explicit log tick labels (2.3, 3, 5, 10, 50) on Panel D.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
