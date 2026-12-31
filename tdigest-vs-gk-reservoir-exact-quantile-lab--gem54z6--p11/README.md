# t-Digest vs Greenwald-Khanna、蓄水池抽样与精确排序分位数草图探索实验

- **项目编号**：`tdigest-vs-gk-reservoir-exact-quantile-lab--gem54z6--p11`
- **所属批次**：`20261231-gem-54z6`（槽位 `P11`）
- **分类**：D · 探索研发与多基线统计基准实验
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`3`
- **入口文件**：`experiment.py`

## 项目简介

在 3 类 20,000 样本流式工况 × 12 种子上对比 Merging t-Digest (δ=100)、Greenwald-Khanna (ε=0.01)、蓄水池抽样 (k=200) 与精确排序。官方结论：部分成立（Pareto P99.9 随机流中 t-Digest 秩误差 0.046% 显著优于蓄水池 0.285% [t=-2.390, sig=True]，但对 GK 0.147% 未达 α=0.05 显著性 [t=-2.050, sig=False]；而在高斯 P50 [t=-3.243] 与单调排序 Pareto P99.9 [t=-15.662] 均显著优于 GK 且仅用 58–69 个质心）。

## 官方探索结论

- **结论标签**：`部分成立`
- **多基线与图表**：见同目录 `results.json` 与 `benchmark_plot.png`。

## 验证与复测结果

- 12 种子 df=11 t_crit=2.201：Pareto P99.9 t(tD-GK)=-2.0498 (sig=False), t(tD-Res)=-2.3902 (sig=True); Gaussian P50 t(tD-GK)=-3.2426 (sig=True); Sorted Pareto P99.9 t(tD-GK)=-15.6623 (sig=True)。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 3 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 A/B/C 意见：清理 GreenwaldKhanna.quantile 冗余条件、修复 benchmark_plot.png 全部 3 面板柱顶标签与误差线重叠问题（锚定于 mean+std 之上并截断负向误差线至 0），复跑 12 种子实验并视觉复查图表确认零重叠、诚实维持「部分成立」。

## 权威参照

- [Dunning, T., & Ertl, O. (2019) — Computing Extremely Accurate Quantiles Using t-Digests, Software Impacts 7](https://doi.org/10.1016/j.simpa.2021.100049)
- [Greenwald, M., & Khanna, S. (2001) — Space-Efficient Online Computation of Quantile Summaries, ACM SIGMOD](https://doi.org/10.1145/375663.375670)
- [Vitter, J. S. (1985) — Random Sampling with a Reservoir, ACM TOMS 11(1)](https://doi.org/10.1145/3147.3165)
