# P13 · Exploratory Lab: Weighted Streaming Sampling (A-Res vs Priority Sampling HT vs Offline PPS vs Uniform)

- **Project ID**: `reservoir-vs-priority-sample-lab--gem12e7--p13`
- **Batch**: `20261230-gem-12e7` | **Category**: `E (探索研发与对照实验)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `stream_sample_lab.py` | **Independent Reviews**: `3`
- **Exploratory Verdict**: **`有条件成立`**

## Overview
12-seed (40 trials/seed) heavy-tailed Zipf (N=5000, k=100, s=1.15) streaming sampling benchmark comparing Uniform Algorithm R, Efraimidis-Spirakis A-Res (HH estimator), Offline PPS WOR, and provably unbiased Duffield-Lund-Thorup Priority Sampling with Threshold Horvitz-Thompson estimation.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `stream_sample_lab.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 3 independent read-only subagent review(s).
- **V3**: Aligned docstring Zipf exponent to s=1.15; added provably unbiased Priority Sampling + Threshold Horvitz-Thompson arm (Priority_HT_Unbiased) and empirical relative bias telemetry alongside RMSE/MSE.

## Exploratory Findings & Official Verdict
- **Official Verdict**: **`有条件成立`**
- **Summary**: H1 成立：A-Res 与离线 PPS 的 Top-10% 重尾占比差仅 0.0014（≤ 0.03），较均匀蓄水池高 +60.52 个百分点（≥ 40 pp）；H2 指标达标但有方法论前提：A-Res+HH 降 MSE 93.57%，而 V3 新增无偏 Priority-HT 降 MSE 98.04%（偏差 +0.35%）。因无放回抽样套用有放回 Hansen-Hurwitz 估计量仅在 y/w 近常数时近无偏，在一般目标下需使用 Priority-HT 才能保证无偏，3 名独立评审一致裁定「有条件成立」。
- **Artifacts**: `results.json`, `benchmark_plot.png` (visually inspected).

## Authoritative References
- [Efraimidis & Spirakis (2006) Weighted Random Sampling with a Reservoir — Information Processing Letters](https://doi.org/10.1016/j.ipl.2005.11.003)
- [Duffield, Lund & Thorup (2007) Priority Sampling for Estimation of Arbitrary Subset Sums — JACM](https://doi.org/10.1145/1314690.1314696)
- [Vitter (1985) Random Sampling with a Reservoir — ACM TOMS](https://doi.org/10.1145/3147.3165)
