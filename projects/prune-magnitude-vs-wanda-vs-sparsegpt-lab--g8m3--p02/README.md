# Post-Training LLM Weight Pruning Lab: Magnitude vs Wanda vs SparseGPT

- **批次 / 槽位**: `20261230-g8m3` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats)
- **视觉复验**: `verified_via_view_file`

## 项目简介

Held-out reconstruction benchmark comparing Magnitude, Wanda, and Cholesky-OBS SparseGPT under 50% unstructured and 2:4 semi-structured sparsity across isotropic, outlier-channel, and AR(1) correlated-outlier activations.

## 核心机制

Cholesky-factorized inverse Hessian OBS column compensation, held-out calibration/evaluation split, 2:4 block mask enforcement, singular-Hessian damping guards, and median runtime + cosine std reporting.

## V2–V3 实测结果与验收结论

d_in=256, d_out=128, 2:4 sparsity (5 seeds): isotropic Magnitude 0.1329 (0.46ms) vs Wanda 0.1329 (0.59ms) vs SparseGPT 0.1483 (6.17ms); outlier_channels Magnitude 0.7677 vs Wanda 0.1485 vs SparseGPT 0.1635; correlated_outliers Magnitude 0.7638 vs Wanda 0.1490 vs SparseGPT 0.0590 (12.9x lower MSE than Magnitude, 2.5x lower than Wanda).

## V2 独立对抗评审整改摘要

- Corrected OBS saliency formula comment (W_ij^2 / R_jj^2) and added sparsity, 2:4 divisibility, block_size, and singular-Hessian guards.
- Added median runtime (ms) and cosine_std tracking across 5 seeds.
- Anchored bar value labels strictly above mean+SD error bars (visually verified via view_file).

## 参考项目与文献

- https://arxiv.org/abs/2306.11695
- https://github.com/locuslab/wanda
- https://arxiv.org/abs/2301.00774
- https://github.com/IST-DASLab/sparsegpt
- https://arxiv.org/pdf/2104.08378
- https://arxiv.org/abs/2610.28947
- https://github.com/zlab-princeton/llm-pruning-collection
