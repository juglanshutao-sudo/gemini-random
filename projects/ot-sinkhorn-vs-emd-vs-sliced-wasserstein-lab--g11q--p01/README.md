# Optimal Transport Lab: Exact EMD (LP & Assignment) vs Biased Sinkhorn vs Sinkhorn Divergence vs Sliced Wasserstein

- **批次 / 槽位**: `20261230-g11q` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

7-seed warmed Optimal Transport benchmark comparing Exact EMD (Assignment & HiGHS LP), Log-Domain Sinkhorn, Debiased Sinkhorn Divergence S_eps, and 256-projection Sliced Wasserstein across sample-size scaling, entropic bias sweeps, and high-dimensional approximation error.

## 核心机制

Debiased Sinkhorn Divergence S_eps(a,b) = OT_eps(a,b) - 0.5*OT_eps(a,a) - 0.5*OT_eps(b,b), shared marginal validator, separated Exact EMD Assignment vs HiGHS LP (N<=80), open markers for non-converged sweep points, and median/IQR shading across 7 seeds.

## V2–V3 实测结果与验收结论

7 seeds (warmed, single-threaded BLAS): N=80 median runtime Exact EMD (Assignment) 0.417ms vs Sliced Wasserstein 0.425ms vs Log-Sinkhorn 6.938ms vs Sinkhorn Divergence 197.948ms vs Exact EMD (HiGHS LP) 6662.256ms; N=192 Sliced Wasserstein 0.903ms vs Exact EMD (Assignment) 2.957ms vs Log-Sinkhorn 18.435ms vs Sinkhorn Divergence 485.651ms; d=64 relative error vs Exact W2^2: Debiased S_eps 0.0713 vs Biased Sinkhorn 0.0713 vs isotropic-scaled SW2 0.9189.

## V2 独立对抗评审整改摘要

- Added debiased sinkhorn_divergence_log and shared _validate_marginals validation in sinkhorn_log.
- Separated Exact EMD (Assignment, uniform) from general Exact EMD (HiGHS LP, N<=80) and added non-uniform rectangular marginal tests.
- Added warmup, 7 seeds, median/IQR shading, and open markers for non-converged eps sweep points; visually verified V2 ot_benchmark.png via view_file.

## 参考项目与文献

- https://arxiv.org/abs/1306.0895
- https://www.semanticscholar.org/paper/Sliced-and-Radon-Wasserstein-Barycenters-of-Bonneel-Rabin/d60efe595605a9fcc41f7b705d46b27b0caccbce
- https://arxiv.org/abs/1803.00567
- https://github.com/PythonOT/POT
- https://github.com/ott-jax/ott
