# LOESS & Nadaraya-Watson Tricube Robust Smoother Engine

- **Batch / Slot**: `20261231-g28q` / `P14`
- **Category**: `E` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/loess.py`

## Overview
Zero-dependency Python nonparametric regression engine implementing Gaussian Nadaraya-Watson kernel smoothing and Cleveland's tricube locally weighted LOESS with Tukey bisquare robustness.

## Core Mechanism
Scale-invariant dimensionless local coordinates u=(x-x0)/h, exact even/odd median residual scale with noiseless-outlier fallback, and strict finite/iters input guards.

## Key Empirical / Functional Findings
Rejects +50.0 isolated spikes on 1e-4-scaled x-axes cleanly back to within <1.5 of true trend while maintaining strict numerical stability.

## Reference Projects & Gap Analysis
- https://www.statsmodels.org/devel/generated/statsmodels.nonparametric.smoothers_lowess.lowess.html
- https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/linear_model/_ransac.py
- https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/linear_model/_theil_sen.py

**Gap Analysis**: Compared against heavyweight statsmodels/scikit-learn smoothers, this pure-Python engine exposes readable tricube + bisquare internals with scale-invariant normal equations and noiseless-outlier protection.

## Verification & Independent Review
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Visual Verification**: `not_applicable_cli`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
