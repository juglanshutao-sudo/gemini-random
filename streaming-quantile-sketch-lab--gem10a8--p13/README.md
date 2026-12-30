# Streaming Quantile Estimation: t-Digest vs Reservoir vs Fixed Histogram Lab (`P13`)

- **Project ID**: `streaming-quantile-sketch-lab--gem10a8--p13`
- **Batch**: `20261230-gem-10a8` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `quantile_sketch_lab.py`
- **Independent Reviews**: `3`
- **Official Scientific Verdict**: `部分成立`

## Overview
12-seed exploratory R&D lab comparing strict memory-bounded Dunning k1(q) t-Digest (peak <= 200 items), Reservoir Sampling (B=200), and Fixed-Width Histogram (B=200) on Log-Normal(0,1.5) and Pareto(alpha=1.5) streams.

## V2 Independent Review -> V3 Fixes
CRITICAL V2 fairness fix: replaced 800-item buffer with exact Dunning k1(q) scale function enforcing strict peak working memory <= 200 items, and added Pareto(alpha=1.5) diagnostic arm. Honestly records 部分成立: t-Digest cuts P99 error 91.42% vs Reservoir, while Fixed Histogram unexpectedly beats t-Digest on P99 when 500-item bootstrap brackets P99.

## Authoritative References
- [Dunning & Ertl (2019) Computing Extremely Accurate Quantiles Using t-Digests, arXiv:1902.04023](https://arxiv.org/abs/1902.04023)
- [Vitter (1985) Random Sampling with a Reservoir, ACM TOMS](https://doi.org/10.1145/3147.3165)
- [Greenwald & Khanna (2001) Space-Efficient Online Computation of Quantile Summaries, SIGMOD](https://doi.org/10.1145/375663.375670)
