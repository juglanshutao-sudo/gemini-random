# P12 · Exploratory Lab: PageRank Iterative Solvers (Power vs Gauss-Seidel vs Aitken Extrapolation)

- **Project ID**: `pagerank-power-vs-gauss-seidel-lab--gem12e7--p12`
- **Batch**: `20261230-gem-12e7` | **Category**: `E (探索研发与对照实验)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `pagerank_lab.py` | **Independent Reviews**: `3`
- **Exploratory Verdict**: **`部分成立`**

## Overview
12-seed reproducible PageRank solver benchmark on N=600 directed preferential-attachment web graphs (5% dangling nodes) comparing Power Iteration, Gauss-Seidel, and Aitken-Extrapolated Power under a uniform true operator L1 residual <= 1e-8 stopping criterion.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `pagerank_lab.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 3 independent read-only subagent review(s).
- **V3**: Standardized stopping across all 3 solvers to true operator residual ||T(r)-r||_1 <= 1e-8; removed dead denom in Aitken solver with 5-step residual-guarded extrapolation; padded plot ylim to 1.28× max for clean label spacing.

## Exploratory Findings & Official Verdict
- **Official Verdict**: **`部分成立`**
- **Summary**: H1 成立：统一真残差标准下，α=0.85 时 Gauss-Seidel 较 Power 减少 39.76% 迭代（13.0 vs 21.58，≥ 35% 达标），稳态向量 L1 差仅 1.15e-8（≤ 1e-7）；H2 部分成立：α=0.95 时 Gauss-Seidel 节拍 42.03%（≥ 40% 达标），但 Power 迭代倍率仅 1.14×（< 2.5× 未达标，因优先连接图强枢纽使第二特征值远小于 1）。3 名独立评审一致裁定「部分成立」。
- **Artifacts**: `results.json`, `benchmark_plot.png` (visually inspected).

## Authoritative References
- [Page, Brin, Motwani & Winograd (1999) The PageRank Citation Ranking — Stanford InfoLab](http://ilpubs.stanford.edu:8090/422/)
- [Arasu et al. (2002) PageRank Computation and the Structure of the Web — WWW](https://dl.acm.org/doi/10.1145/511446.511461)
- [Kamvar et al. (2003) Extrapolation Methods for Accelerating PageRank Computations — WWW](https://doi.org/10.1145/775152.775190)
