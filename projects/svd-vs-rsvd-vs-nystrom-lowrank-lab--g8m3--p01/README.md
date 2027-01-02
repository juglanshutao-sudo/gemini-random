# Low-Rank Matrix Approximation Lab: Exact SVD vs Randomized SVD vs Nyström

- **批次 / 槽位**: `20261230-g8m3` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats)
- **视觉复验**: `verified_via_view_file`

## 项目简介

Matched-rank accuracy-vs-runtime Pareto benchmark comparing Exact SVD, QR-stabilized Randomized SVD (q=0,1,2), Uniform Nyström, DiagColNorm Nyström, and true Ridge-Leverage Nyström across slow-decay and rotated 2-sparse coherent spiked PSD regimes.

## 核心机制

QR-stabilized power iterations, rotated 2-sparse coherent spike generator, exact ridge-leverage sampling (lambda=0.5*tr(A)/k), single-threaded warmed median+IQR timing, and NaN/bounds guards.

## V2–V3 实测结果与验收结论

n=300, k=20 (coherent_spiked_psd): Exact-SVD fro=0.0064 (7.98ms); rSVD(q=0) fro=0.0085 (0.69ms); rSVD(q=1) fro=0.0064 (1.03ms, 7.7x faster); rSVD(q=2) fro=0.0064 (1.42ms); Nystrom-Uniform fro=0.9242 (0.43ms); Nystrom-DiagColNorm fro=0.1914 (0.53ms); Nystrom-RidgeLev fro=0.2292 (2.61ms).

## V2 独立对抗评审整改摘要

- Renamed column-norm heuristic to Nystrom-DiagColNorm and implemented true Nystrom-RidgeLev (lambda=0.5*tr(A)/k).
- Replaced diagonal-only spikes with rotated 2-sparse coherent spikes and enforced single-threaded BLAS warmed median+IQR timing.
- Added input/NaN/rank guards and fixed Panel 3 Pareto annotation offsets (visually re-verified via view_file).

## 参考项目与文献

- https://arxiv.org/abs/0909.4061
- https://arxiv.org/abs/1605.07583
- https://jmlr.org/papers/v6/drineas05a.html
- https://arxiv.org/abs/1609.00048
- https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/decomposition/_truncated_svd.py
