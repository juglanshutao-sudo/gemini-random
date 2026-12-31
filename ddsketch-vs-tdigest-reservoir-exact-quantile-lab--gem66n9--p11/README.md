# DDSketch vs t-Digest / Reservoir / Exact 重尾延迟分位数 12 种子探索实验

- **项目编号**：`P11` (`ddsketch-vs-tdigest-reservoir-exact-quantile-lab--gem66n9--p11`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`run_experiment.py`
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

在 12 组独立随机种子（101..112，N=30,000）混合对数正态+Pareto 重尾延迟流上，对比对数分桶 DDSketch(α=0.01) 与 t-Digest(δ=100)、蓄水池抽样(k=1024) 及精确排序。实测 DDSketch p99.9 平均相对误差 0.658%（最大 0.9542% <= 1.0%），显著优于 Reservoir（30.616%, t=-4.941）与 t-Digest（35.578%, t=-3.769），并透明记录内存桶数差异（341.8 vs 58.7）。官方结论：成立。

## 官方实验结论

- **官方结论标签**：`成立`
- **实验产物**：`results.json`、`benchmark_plot.png`（12 种子可复现实验 + 配对 $t$ 检验 `df=11, t_crit=2.201` + 3 名独立评审交叉复核）

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：3 名独立评审员（A/B/C）交叉评审均评 PASS_WITH_MINOR_FIXES，确认图表视觉清晰且与 results.json 精确一致；建议补充空输入守卫、采用 Dunning 质心中点插值并跟踪 min/max、收紧阈值至 <=1.0% 并注明桶数不对称。
- **V3**：已补齐空输入守卫、升级 SimpleTDigest 为 Dunning 中点插值+min/max 边界、收紧判定阈值至 <=1.0% 并写入 memory_asymmetry_note；重跑 12 种子实验并视觉复验 benchmark_plot.png 通过，结论保持「成立」。

## 权威参照（≥3）

- [Masson, C., Rim, J. E., & Lee, H. K. (2019) — DDSketch: A Fast and Fully-Mergeable Quantile Sketch with Relative-Error Guarantees, PVLDB 12(12), 2195–2205](https://doi.org/10.14778/3352063.3352135)
- [Dunning, T. & Ertl, O. (2019) — Computing Extremely Accurate Quantiles Using t-Digests, arXiv:1902.04023](https://arxiv.org/abs/1902.04023)
- [Vitter, J. S. (1985) — Random Sampling with a Reservoir, ACM Trans. Math. Software 11(1), 37–57](https://doi.org/10.1145/3147.3165)
