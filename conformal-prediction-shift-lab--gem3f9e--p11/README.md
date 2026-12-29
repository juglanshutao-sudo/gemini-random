# Split vs Weighted Conformal Prediction under Covariate Shift Lab (`conformal-prediction-shift-lab--gem3f9e--p11`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P11` · **Category**: `E`
- **Entrypoint**: `conformal_lab.py` · **Independent Reviews**: `3`
- **Official Scientific Verdict**: `部分成立`

## Overview
12-seed exploratory benchmark comparing Naive Gaussian Parametric, Unweighted Split Conformal Prediction, and Weighted Conformal Prediction (Tibshirani et al. 2019) under i.i.d. heteroscedastic Student-t(3) noise and N(0.9, 1) covariate shift.

## Independent Audit & V3 Iteration
3/3 Independent Reviewers (A, B, C) converged on verdict 部分成立: under i.i.d. Student-t(3), Split CP hits 90.88% coverage (width 2.366) while Gaussian Parametric over-covers at 92.78% (+12.31% wider, missing H1's strict <0.86 or >=15% width threshold); under covariate shift, Split CP drops to 80.92% (just above H2's strict <0.80 threshold) while oracle-weighted CP restores 91.25% coverage at 1.852x width (0.017% infinite intervals). V3 fixed chart error-bar label collision and logged inf_interval_rate + explicit verdict.

## References
- [Tibshirani, Foygel Barber, Candès & Ramdas (2019) Conformal Prediction Under Covariate Shift, NeurIPS](https://arxiv.org/abs/1904.06019)
- [Angelopoulos & Bates (2023) Conformal Prediction: A Gentle Introduction, Foundations and Trends in ML](https://arxiv.org/abs/2107.07511)
- [Lei, G'Sell, Rinaldo, Tibshirani & Wasserman (2018) Distribution-Free Predictive Inference for Regression, JASA](https://arxiv.org/abs/1604.04173)
