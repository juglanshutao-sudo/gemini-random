# 2D Diffusion Sampler Lab: Exact GMM Score DDPM (Linear/Cosine) vs DDIM

- **批次 / 槽位**: `20261230-g11q` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/diffusion_2d.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Analytical Bayes-optimal 2D Gaussian Mixture Model diffusion simulator comparing DDPM (linear & cosine beta schedules) against 20-step DDIM (eta=0 deterministic ODE and eta=0.5) via RBF MMD^2.

## 核心机制

Closed-form Bayes-optimal score/noise prediction for isotropic 2D GMM rings, linear & Nichol-Dhariwal cosine noise schedules, DDIM strided sampling with configurable eta, RBF MMD^2 evaluation, and strict parameter validation.

## V2–V3 实测结果与验收结论

Verified 600-sample 8-mode GMM ring MMD^2: DDIM-cosine (20 steps, eta=0.5) 0.00212, DDPM-linear (T=100) 0.00227, DDPM-cosine (T=100) 0.00305, DDIM-cosine (20 steps, eta=0) 0.00374; all V2 parameter guard tests PASS.

## V2 独立对抗评审整改摘要

- Added strict parameter guards for 1<=n_steps<=T_train, sigma0>0, n_samples>=1, k>=1 in make_gmm_ring, and sigma>0 in rbf_mmd2.
- Expanded unit test suite covering all invalid parameter ValueError paths.

## 参考项目与文献

- https://arxiv.org/abs/2006.11239
- https://arxiv.org/abs/2102.09672
- https://arxiv.org/abs/2010.02502
