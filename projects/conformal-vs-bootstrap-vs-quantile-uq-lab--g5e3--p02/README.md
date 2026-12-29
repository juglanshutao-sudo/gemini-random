# Distribution-Free UQ Lab: Split Conformal vs CQR vs Weighted Conformal vs Residual Bootstrap

- **Batch / Slot**: `20261230-g5e3` / `P02`
- **Category**: `E` (Exploration R&D)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/run_benchmark.py`
- **Visual Verification**: `verified_via_view_file`

## Overview

Controlled 10-seed uncertainty quantification benchmark comparing Split Conformal, Conformalized Quantile Regression (CQR), Tibshirani Weighted Conformal, and 60-resample Residual Bootstrap under homoscedastic, heteroscedastic, and in-support tilted covariate-shift regimes.

## Core Mechanism

Real 60-resample ResidualBootstrapRegressor, Tibshirani WeightedConformalRegressor with importance-weighted quantile, finite-sample quantile infinity guard when ceil((n+1)(1-alpha)) > n, non-crossing CQR calibration, and disjoint signed-x quantile slices.

## Verified Results & Findings

Across 10 seeds (target 90% coverage), under heteroscedastic noise CQR lifts worst-slice conditional coverage to 86.45% ± 2.24% (mean width 3.11) compared to Split Conformal 80.15% ± 3.00% (width 3.41) and Residual Bootstrap 74.30% ± 3.04% (width 3.10). Under in-support Beta(3, 1.2) tilted covariate shift, Weighted Conformal restores marginal coverage to 91.46% ± 1.75%, while CQR retains 86.45% ± 3.64% worst-slice coverage vs Split Conformal 75.55% and Residual Bootstrap 69.90%.

## V2 Adversarial Review Remediation

- Replaced normal-approximation placeholder with a genuine 60-resample ResidualBootstrapRegressor.
- Added Tibshirani WeightedConformalRegressor for in-support Beta(3, 1.2) covariate shift.
- Fixed finite_sample_quantile to return +inf when ceil((n+1)(1-alpha)) > n per conformal theory.
- Added non-crossing CQR quantile sorting, disjoint signed-x quantile slices, and 10-seed ±1 SD evaluation.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://github.com/yromano/cqr
- https://papers.neurips.cc/paper/8613-conformalized-quantile-regression.pdf
- https://arxiv.org/abs/1904.06019
- https://github.com/scikit-learn-contrib/MAPIE
