# 等内存 1,024 字节基数估计：Linear Counting vs HyperLogLog、KMV 与 ExactSet 12 种子探索实验

- **项目 ID**：`linear-counting-vs-hll-kmv-exact-card-lab--gem58d1--p12`
- **所属批次**：`20261231-gem-58d1`（槽位 `P12`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`3`
- **官方实验结论**：`部分成立`

## 项目简介

在严格等内存 1,024 字节预算与 12 种子下对比 Linear Counting（8,192 bit）、HyperLogLog（1,024 桶）、KMV（128 哈希）与 ExactSet。实测 n=2,000 时 LC 相对误差 0.664% 显著优于 HLL 2.468%（t=-4.7169）；n=10,000 时 LC 0.471% 仍优于 HLL 2.201%（t=-3.0369）；n=50,000（负载 6.10）时 LC 方差急升至 2.976% ± 2.627%，与 HLL 3.214% 无显著优势（t=-0.2497）。官方结论：部分成立。

## 实测与验收结果

- 12 种子复跑 PASS：n=2k LC `0.664%` vs HLL `2.468%` (`t=-4.7169`)；n=50k LC `2.976%` vs HLL `3.214%` (`t=-0.2497`)；官方结论 `部分成立`。

## 实验可视化图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全部 PASS：逐比特复现 12 种子统计与配对 t 检验，认可“部分成立”诚实判定；建议移除未使用的 `import hashlib` 并将 KMV 下误差棒截断至 0 避免越过 y=0 轴线。
- **V3**：移除未使用的 `import hashlib`，将误差棒下界截断为 `min(mean, std)`，重跑实验并视觉验收更新后的 `benchmark_plot.png`。

## 权威参照（≥ 3 项）

- [Whang, K.-Y., Vander-Zanden, B. T. & Taylor, H. M. (1990) — A Linear-Time Probabilistic Counting Algorithm for Database Applications, ACM TODS 15(2)](https://dl.acm.org/doi/10.1145/78922.78925)
- [Flajolet, P. et al. (2007) — HyperLogLog: the analysis of a near-optimal cardinality estimation algorithm, DMTCS](https://dmtcs.episciences.org/3545)
- [Beyer, K. et al. (2007) — On Synopses for Distinct-Value Estimation Under Multiset Operations (KMV), SIGMOD](https://dl.acm.org/doi/10.1145/1247480.1247504)
