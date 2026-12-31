# Ill-Conditioned Least Squares & QR Stability Benchmark (Normal Eq vs CGS vs MGS vs Householder QR)

**Batch**: `20261231-g31u` | **Slot**: `P03` | **Category**: `F` | **Stage**: `V3`

## Overview
Numerical stability benchmark comparing Normal Equations (Cholesky), Classical Gram-Schmidt (CGS), Unaugmented MGS (Qᵀb), Björck Augmented MGS ([A|b]), and Householder QR across Well-Conditioned, Vandermonde, Läuchli (ε=1e-7), Hilbert Tall, and κ∈[10¹, 10¹¹] sweeps.

## Core Mechanism
Honest Cholesky failure reporting (no silent SVD fallback), Björck augmented MGS vs unaugmented MGS separation on inconsistent least squares (`r=1e-4`), scale-relative rank thresholds, and measured `np.linalg.cond(A)` annotations.

## Reference Projects & Gap Analysis
- https://github.com/fastai/numerical-linear-algebra/blob/master/nbs/8.%20Implementing%20QR%20Factorization.ipynb
- https://github.com/tensorflow/probability/blob/master/tensorflow_probability/python/math/gram_schmidt.py
- https://github.com/alectois/QR-factorization-methods-comparison
- https://github.com/denizd1/numethods

**Gap Analysis**: Standard QR comparison notebooks often test consistent (`r=0`) systems or silently fall back to SVD on Cholesky failure, obscuring Björck's classic O(κε) vs O(κ²εr) distinction between augmented and unaugmented MGS; this benchmark isolates both regimes quantitatively.

## Benchmark Visualization (V2 Verified)

![Benchmark Results](assets/benchmark.png)

## Verified V2 Results & Testing
- **Läuchli (m=11, κ=3.16e+07)**: `MGS (Aug [A|b])` **3.13e-13** & `Householder QR` **4.27e-13** (`orth_err=1.95e-15`) vs `MGS (Qᵀb)` **1.75e-02** and `Normal Eq` **2.92e-02**.
- **Hilbert Tall (κ=4.76e+10)**: `Normal Eq (Chol)` **FAIL (`chol_ok=0.00`)**, `CGS` **1.22e+02**, `MGS (Qᵀb)` **4.47e+03**, while `MGS (Aug [A|b])` **8.35e-02** tracks `Householder QR` **6.08e-02** (`orth_err=2.33e-15`).

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P03` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)): Removed silent SVD fallback in Normal Eq (honest NaN + `Chol FAIL` annotation); added Björck Augmented MGS (`[A|b]`) alongside Unaugmented MGS (`Qᵀb`); matched `r=1e-4` residual across regimes and κ-sweep; fixed scale-relative thresholds for `1e-16` matrices and `m<n` guard; added measured κ labels, ±SD bands, ε_mach line, and O(κε)/O(κ²εr) reference slopes.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/benchmark.py`
