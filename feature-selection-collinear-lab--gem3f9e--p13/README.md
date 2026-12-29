# Feature Selection Support Stability under Multicollinearity Lab (`feature-selection-collinear-lab--gem3f9e--p13`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P13` · **Category**: `E`
- **Entrypoint**: `fs_lab.py` · **Independent Reviews**: `3`
- **Official Scientific Verdict**: `已否证`

## Overview
12-seed high-dimensional regression study (n=150, p=60, k=8 in two correlated blocks) comparing Lasso, ElasticNet (l1_ratio=0.5), OMP, and Ridge_TopK across rho in {0.0, 0.5, 0.85} on both oracle top-k and non-oracle raw support Jaccard.

## Independent Audit & V3 Iteration
3/3 Independent Reviewers (A, B, C) converged on honest refutation (已否证) of H1: same-sign correlated blocks raised SNR to 16.0 and oracle top_k=8 masked false positives so ElasticNet - Lasso oracle Jaccard was 0.0 (< +0.15). V3 raised CD iters=500 (tol=1e-6) and added non-oracle raw support Jaccard, revealing Lasso (0.937, MSE 4.596) actually outperforms untuned ElasticNet (0.668, MSE 5.326) at rho=0.85 while OMP collapses to 0.416.

## References
- [Zou & Hastie (2005) Regularization and Variable Selection via the Elastic Net, JRSS-B](https://doi.org/10.1111/j.1467-9868.2005.00503.x)
- [Tibshirani (1996) Regression Shrinkage and Selection via the Lasso, JRSS-B](https://doi.org/10.1111/j.2517-6161.1996.tb02080.x)
- [Meinshausen & Bühlmann (2010) Stability Selection, JRSS-B](https://doi.org/10.1111/j.1467-9868.2010.00740.x)
