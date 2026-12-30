# Gaussian Process Regression Scaling Lab: Exact Cholesky GP vs Nystrom vs RFF vs Local KNN

- **批次 / 槽位**: `20261230-g12r` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

8-seed single-threaded BLAS Gaussian Process scaling and uncertainty calibration lab comparing Exact Cholesky GP, variance-corrected Nystrom (Subset-of-Regressors), Random Fourier Features (RFF), and cKDTree Local KNN GP on standardized Friedman-5D up to N=2400.

## 核心机制

Exact solve_triangular Woodbury predictive variance in Nystrom GP, equal basis budget (M=D=96) across runtime and calibration panels, noisy-target Gaussian NLL alignment, cdist O(N1*N2) kernel memory, strict kernel/variance/shape validation, and 2x2 non-colliding visualization.

## V2–V3 实测结果与验收结论

8 seeds (single-thread BLAS, equal rank M=D=96): at N=2400 ExactGP=292.48ms vs Nystrom(M=96)=3.77ms (77.6x speedup) vs RFF(D=96)=6.09ms (48.0x speedup); at N=1000 Latent Test RMSE ExactGP=0.097, Nystrom=0.113, LocalKNN=0.150, RFF=0.178; Noisy-Target Gaussian NLL ExactGP=-0.064, Nystrom=-0.048, LocalKNN=0.048, RFF=0.239.

## V2 独立对抗评审整改摘要

- Aligned Gaussian NLL scoring to noisy test observations y_te_noisy while tracking latent RMSE on noiseless f(X_te), and equalized basis budgets (M=D=96) up to N=2400.
- Replaced 3D distance tensor allocation with scipy.spatial.distance.cdist and cKDTree LocalKNN lookup, and added strict kernel/var>0/shape/finiteness guards.
- Split Panel 3 into dedicated RMSE and Noisy-Target NLL panels with IQR error bars and added O(N^3)/O(N) reference slopes; visually verified V2 gp_benchmark.png via view_file.

## 参考项目与文献

- https://gaussianprocess.org/gpml/
- https://proceedings.neurips.cc/paper/2000/hash/19de10adbaa1b2ee13f77f679fa1483a-Abstract.html
- https://papers.nips.cc/paper/3182-random-features-for-large-scale-kernel-machines
- https://github.com/cornellius-gp/gpytorch
- https://github.com/GPflow/GPflow
- https://scikit-learn.org/stable/modules/gaussian_process.html
