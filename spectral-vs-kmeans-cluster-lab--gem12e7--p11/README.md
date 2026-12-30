# P11 · Exploratory Lab: Non-Convex vs Density-Heterogeneous Clustering (K-Means++ vs Spectral vs DBSCAN)

- **Project ID**: `spectral-vs-kmeans-cluster-lab--gem12e7--p11`
- **Batch**: `20261230-gem-12e7` | **Category**: `E (探索研发与对照实验)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `cluster_lab.py` | **Independent Reviews**: `3`
- **Exploratory Verdict**: **`部分成立`**

## Overview
12-seed reproducible clustering benchmark comparing K-Means++, Normalized k-NN Spectral Clustering, fixed-ε DBSCAN, and label-free k-distance Auto-ε DBSCAN across Concentric Rings, Two Moons, and 5× density-heterogeneous Gaussian blobs.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `cluster_lab.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 3 independent read-only subagent review(s).
- **V3**: Decoupled per-(seed, dataset, method) RNG streams, added DBSCAN noise-rate telemetry, and added label-free k-distance DBSCAN_AutoEps diagnostic arm without moving preregistered H1/H2 goalposts.

## Exploratory Findings & Official Verdict
- **Official Verdict**: **`部分成立`**
- **Summary**: H1 部分成立：Spectral_kNN 在两个非凸数据集上均达到 ARI=1.000（高于 K-Means++ +0.8387），但固定 ε 的 DBSCAN 在 concentric_rings 上仅 0.8350（< 0.90 阈值未达标）；H2 部分成立：Spectral/K-Means++ 耗时比 17.68×（≥ 5× 达标），但异质高斯团上 K-Means++ − DBSCAN = +0.1518 ARI（< +0.20 阈值未达标）。3 名独立评审一致裁定「部分成立」。
- **Artifacts**: `results.json`, `benchmark_plot.png` (visually inspected).

## Authoritative References
- [Ng, Jordan & Weiss (2001) On Spectral Clustering: Analysis and an Algorithm — NeurIPS](https://proceedings.neurips.cc/paper/2001/hash/801272ee79cfde7fa5960571fee36b9b-Abstract.html)
- [Arthur & Vassilvitskii (2007) k-means++: The Advantages of Careful Seeding — SODA](https://dl.acm.org/doi/10.5555/1283383.1283494)
- [Ester et al. (1996) A Density-Based Algorithm for Discovering Clusters (DBSCAN) — KDD](https://cdn.aaai.org/KDD/1996/KDD96-037.pdf)
