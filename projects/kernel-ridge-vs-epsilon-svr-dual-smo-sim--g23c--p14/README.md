# Kernel Ridge Regression vs Epsilon-SVR (2-Variable Dual SMO)

- **Batch / Slot**: `20261231-g23c` / `P14`
- **Domain**: `E` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Pure-NumPy Kernel Ridge vs Epsilon-SVR using true 2-variable dual SMO maintaining sum(beta)=0 and KKT optimality, demonstrating >2x outlier RMSE reduction over KRR.

## V2 Adversarial Review & Remediation Highlights
Replaced 1-D coordinate ascent with true 2-variable SMO preserving sum(beta)==0 (verified <1e-6); computed intercept b from free support vectors; exposed kkt_violation_ & n_iter_ and added outlier-robustness + KKT tests.
## Verified Reference Projects & Literature
- https://alex.smola.org/papers/2004/SmoSch04.pdf
- https://scikit-learn.org/stable/modules/generated/sklearn.kernel_ridge.KernelRidge.html
- https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVR.html
- https://scikit-learn.org/stable/modules/kernel_ridge.html

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
