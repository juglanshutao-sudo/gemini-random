# KLL Sketch (FOCS 2016) vs Greenwald-Khanna / 同内存 Reservoir 流式分位数 12 种子探索实验

- **项目编号**：`kll-sketch-vs-reservoir-gk-exact-quantile-lab--gem64k7--p13`
- **所属批次**：`20261231-gem-64k7`（槽位 `P13`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **状态**：已完成（V3）
- **入口文件**：`experiment.py`

## 项目概述

在 N=16,000 数据流与 12 种子下，对比 KLL (k=128)、GK (ε=0.01)、同峰值内存 Reservoir Sampling 与 ExactSort 在对数正态、单调漂移与双峰突变 3 类流上的最大秩误差与峰值保留元素数。修复 GK 查询越界与 KLL 奇数压缩权重守恒后，GK 严格满足 ε<=1.0%（三工况均值均为 0.99%，峰值 139–203 项）；KLL 最大秩误差（0.89% / 0.36% / 0.89%）在全部三工况均显著优于同内存 Reservoir（3.19% / 3.53% / 4.08%），但峰值元素数（284 项）高于 GK。官方结论：有条件成立。

## 官方实验结论

- **结论标签**：`有条件成立`
- **独立评审人数**：3 名（A/B/C 全覆盖）

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 A/B 均评 FAIL，精准捕获两项核心算法缺陷——GKSketch.query() 返回越界当前项而非前驱项导致最大秩误差达 1.87%–2.30% 违反 ε=1.0% 保证，且 KLLSketch 奇数长度压缩丢弃余项导致总权重漂移；评审员 C 评 PASS_WITH_FIXES 并建议如实披露 GK 内存低于 KLL。
- **V3**：已修正 GKSketch.query() 返回前驱项使全部 12 种子×3 工况严格满足误差<=1.0%（实测 0.994%），修正 KLLSketch 保留奇数尾项并加入断言严格校验总权重守恒 sum_w==N；重跑实验并将结论据实更新为“有条件成立”，视觉复检 benchmark_plot.png 通过。

## 参考资料

- [Karnin, Z., Lang, K., & Liberty, E. (2016) — Optimal Quantile Approximation in Streams (KLL), IEEE FOCS 2016](https://arxiv.org/abs/1603.05346)
- [Greenwald, M. & Khanna, S. (2001) — Space-Efficient Online Computation of Quantile Summaries, ACM SIGMOD 2001](https://doi.org/10.1145/375663.375670)
- [Vitter, J. S. (1985) — Random Sampling with a Reservoir, ACM Transactions on Mathematical Software 11(1):37–57](https://doi.org/10.1145/3147.3165)
