# K-Means Initialization & Triangle-Inequality Acceleration Scaling Lab

- **Batch**: `20270101-g50a` | **Slot**: `P02` | **Category**: `F` | **Track**: `exploration` | **Stage**: `V3`

## Overview

Empirical scaling laboratory comparing Lloyd (Random Init), K-Means++ (Lloyd), exact Elkan triangle-inequality pruning, and Mini-Batch K-Means (b=64) on runtime and per-point MSE across 3 regimes.

## Reference Projects & Gap Analysis

- [scikit-learn KMeans & MiniBatchKMeans](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html): Production Cython/OpenMP implementation; our lab provides transparent pure-Python step-matched comparisons of Elkan vs Lloyd vs Mini-Batch under fixed `max_iter=25`.
- [SciPy scipy.cluster.vq.kmeans2](https://docs.scipy.org/doc/scipy/reference/generated/scipy.cluster.vq.kmeans2.html): Supports random/k-means++ init without Elkan bounds or Mini-Batch; lacks built-in multi-regime MSE vs runtime IQR plotting.
- [Faiss Kmeans](https://github.com/facebookresearch/faiss): High-throughput SIMD/GPU clustering; our lab isolates exact algorithmic behavior (Elkan exact MSE identity vs K-Means++ and local-minimum variance of random init).

## Benchmark Visualization (V2 Verified)

![Benchmark Scaling Chart](assets/benchmark.png)

## Key Verification & Empirical Findings (V2 -> V3)

Across 5 instances x 5 repeats (`max_iter=25`, 48 CSV rows): on `gaussian_blobs` (`N=1600, K=8`), `lloyd_random` suffers severe local-minimum traps with median per-point MSE **41.5962** (24.1681 ms), whereas `kmeans_pp` and `elkan_pp` reduce MSE by **14.1x** to **2.9467**, with `elkan_pp` running in **7.4679 ms** (**1.22x** faster than `kmeans_pp` 9.1197 ms, **3.24x** faster than `lloyd_random`). On `high_k_uniform` (`N=1600, K=24`), `elkan_pp` cuts runtime by **33.1%** over `kmeans_pp` (**86.722 ms** vs **129.6236 ms**) at identical exact MSE (**69.1011**), while `minibatch` (`b=64`) achieves **15.5184 ms** (**8.35x** speedup over `kmeans_pp`) at a **+8.8%** MSE tradeoff (**75.1922**).

## Independent Adversarial Review & V2 Remediation Summary

- R1 (Algorithm Correctness): Flagged `_lloyd_loop` returning `-1` labels when `max_iter <= 0` (P0), `1e200` `OverflowError` in distance squaring (P1), and negative `batch_size` (P2). Fixed in V2 with explicit initial assignment, overflow-safe coordinate scaling/checks, and strict parameter validation.
- R2 (Benchmark Methodology): Flagged undisclosed `max_iter=25` and omitted `mse_p25`/`mse_p75` in CSV (P1-P2). Disclosed `max_iter=25` in chart suptitle and exported full `mse_p25`/`mse_p75` columns to both CSV and JSON in V2.
- R3 (Visualization & Data Integrity): Verified 0 numeric mismatches; flagged mixed log/minor x-ticks and identical Elkan/K-Means++ MSE overlap note (P1-P2). Fixed in V2 with clean integer x-ticks (`200, 400, 800, 1600`) and explicit legend annotation `Elkan Exact (= K-Means++ MSE)`; re-verified visually.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 -m src.benchmark
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
