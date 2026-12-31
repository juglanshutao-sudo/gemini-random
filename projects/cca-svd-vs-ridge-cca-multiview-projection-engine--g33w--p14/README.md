# SVD vs Regularized Ridge-CCA Multi-View Projection Engine

- **Batch / Slot**: `20261231-g33w` / `P14`
- **Category**: `D` (Interactive / AI / Systems)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Pure-NumPy Canonical Correlation Analysis engine supporting unregularized pseudoinverse SVD-CCA and Ridge-regularized CCA for high-dimensional multi-view alignment.

## Verified Results & Verification Notes

Python `unittest` verified synthetic latent recovery (`corr > 0.9`), validation errors, and finite output on zero-variance views with `reg=0.0`.

## Reference Projects & Gap Analysis

- [virtualscreenlab/CCA](https://github.com/virtualscreenlab/CCA) — Domain-specific CCA script without clean `fit`/`transform`/`score_correlations` API or zero-variance pseudoinverse safeguards.
- [CPJKU/cca_layer](https://github.com/CPJKU/cca_layer) — Deep learning framework layer requiring heavy ML dependencies rather than lightweight pure-NumPy linear/ridge CCA.
- [moskomule/cca.pytorch](https://github.com/moskomule/cca.pytorch) — PyTorch SVCCA wrapper for CNNs; lacks standalone general-purpose tabular multi-view Ridge-CCA CLI and input validation.

## V2 Adversarial Review Remediations

Reviewed by: R5 (Systems & Interactive QA).

- Added strict 2D shape, matching sample count `>= 2`, non-negative `reg_x`/`reg_y`, and finiteness validation in `RegularizedCCA.fit()` and `transform()`.
- Replaced naive `1e-12` eigenvalue floor when `reg == 0` with tolerance-thresholded pseudoinverse zeroing (preventing `1e6` noise amplification on zero-variance views) and exposed `effective_components_`.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
