# KMV vs HyperLogLog / Linear Counting 同等 1 KB 内存流式基数估计 12 种子探索实验

- **项目 ID**：`kmv-distinct-vs-hll-exact-streaming-lab--gem63j6--p11`
- **所属批次**：`20261231-gem-63j6`（槽位 `P11`）
- **类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **官方实验结论**：`已否证`

## 项目简介

在同等 1 KB 逻辑草图预算下，采用 12 种子对比 KMV (k=128)、HyperLogLog (m=1024)、Linear Counting (8192 bits) 与 Exact Set 在 D=1,000 / 10,000 / 50,000 三基数下的平均相对误差 (MRE) 与耗时。实测 KMV 在全部三区间均显著逊于 HLL（7.74% vs 1.74%, t=+4.3289；9.18% vs 3.42%, t=+4.0791；7.10% vs 1.92%, t=+3.1364），在 D=50,000 时也逊于 LC（7.10% vs 3.12%, t=+2.2696）。官方结论：已否证。

## 实验可视化

![基准实验图表](./benchmark_plot.png)

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 A/C 评 APPROVE（逐比特复现 12 种子均值与配对 t 检验，视觉确认图表清晰）；评审员 B 评 REQUEST_CHANGES，指出 Panel 2 理论参考线用了 RMSE (1/√k, 1.04/√m) 而非与纵轴一致的理论 MRE (√(2/π)·RMSE)，且建议披露 1 KB 逻辑草图口径不含 Python 容器开销。
- **V3**：已将 Panel 2 参考线修正为理论 MRE（~7.05% 与 ~2.59%），在 results.json 写入 budget_note 披露 8-bit 寄存器与 Python 容器开销口径，重跑实验并视觉复检 benchmark_plot.png 通过。官方结论保持“已否证”。

## 参考资料

- [Beyer, K. et al. (2007) — On Synopses for Distinct-Value Estimation Under Multiset Operations (KMV), SIGMOD 2007](https://dl.acm.org/doi/10.1145/1247480.1247504)
- [Flajolet, P. et al. (2007) — HyperLogLog: the analysis of a near-optimal cardinality estimation algorithm, DMTCS AH:127–146](https://algo.inria.fr/flajolet/Publications/FlFuGaMe07.pdf)
- [Whang, K.-Y., Vander-Zanden, B. T., & Taylor, H. M. (1990) — A Linear-Time Probabilistic Counting Algorithm for Database Applications, ACM TODS 15(2):208–229](https://dl.acm.org/doi/10.1145/78922.78925)
