# Partial Least Squares (NIPALS PLS1/PLS2) vs PCR Collinear Regression Engine

- **Batch / Slot**: `20261231-g32v` / `P14`
- **Category**: `D` (Interactive / Systems / AI)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/cli.py`

## Overview
Pure-NumPy NIPALS Partial Least Squares (PLS1 & multi-target PLS2) vs SVD Principal Component Regression (PCR) engine with VIP feature-importance scores, optional feature scaling, and K-fold cross-validation RMSE.

## Core Mechanism
Deflated NIPALS latent-variable extraction initialized by max-norm target column (handling zero target columns in PLS2), rotation-matrix regression coefficients, VIP scoring, and collinearity benchmark showing PLS outperforming PCR when high-variance nuisance factors dominate X.

## Reference Projects & Gap Analysis
- https://github.com/johnsonandjohnson/open_nipals
- https://github.com/netneurolab/pypyls
- https://github.com/kwstat/nipals

**Gap Analysis**: Chemometrics packages often couple NIPALS to heavy frameworks or omit direct PCR cross-validation comparisons on high-variance nuisance regimes. This lightweight engine provides clean PLS1/PLS2, VIP scores, and reproducible CV comparisons.

## V2 Remediation Highlights
Fixed PLS2 zero-first-column initialization via argmax column norm, sliced matrices to actual extracted rank on early convergence, preserved 1D prediction shapes, added scale=True option and K-fold cross_val_rmse.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
