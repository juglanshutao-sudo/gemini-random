# 蓄水池抽样 Algorithm L (几何跳跃) vs Algorithm R 与最小堆优先抽样探索实验

- **项目 ID**：`reservoir-alg-l-vs-alg-r-heap-sample-lab--gem56b8--p12`
- **批次号**：`20261231-gem-56b8`（槽位 `P12`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **状态**：已完成（V3，独立评审 3 份）

## 项目摘要

在 3 类流式抽样工况 × 12 种子上对比 Li (1994) Algorithm L、Vitter Algorithm R 与最小堆优先抽样。官方结论：有条件成立（大流小样本 n=50k, k=100 上 Alg L 仅 1,891.2 次 PRNG 调用，较 Alg R 49,900 次减少 96.2% [t=-2343.68]；中等样本 k=2,500 仍节省 52.8% [t=-408.75]；但高采样比 n=500, k=250 上因每次跳跃需多次随机抽取，Alg L 511.8 次显著反超 Alg R 250.0 次 [t=+67.44]）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **复现命令**：`python3 experiment.py`（生成 `results.json` 与 `benchmark_plot.png`）

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 3 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A/B/C 意见：将 math.log(1.0 - w) 升级为数值更稳健的 math.log1p(-w) 并增加 w>=1.0 与 k>=n 边界早退护栏，说明 PRNG 调用次数指标口径，复跑 12 种子完全复现。

## 权威参照（≥ 3 项）

- [Li, K.-H. (1994) — Reservoir-Sampling Algorithms of Time Complexity O(n(1 + log(N/n))), ACM TOMS 20(4)](https://doi.org/10.1145/198429.198435)
- [Vitter, J. S. (1985) — Random Sampling with a Reservoir, ACM TOMS 11(1)](https://doi.org/10.1145/3147.3165)
- [Efraimidis, P. S. & Spirakis, P. G. (2006) — Weighted Random Sampling with a Reservoir, Information Processing Letters 97(5)](https://doi.org/10.1016/j.ipl.2005.11.003)
