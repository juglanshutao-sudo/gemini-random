# Deficit Round Robin (DRR) vs Packet-RR, Packet-WRR & VC-WFQ 12 种子调度实验

- **项目 ID**：`drr-vs-rr-wrr-wfq-packet-scheduler-lab--gem107e4--p12`
- **批次 / 槽位**：`20270102-gem-107e4` / `P12`
- **类别**：`D`（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

12 种子异构 4 流（64B–1500B）分组调度对照实验：DRR 在字节公平性上几乎完美（Jain=1.0000, Min/Max=0.986），显著压倒 Packet-RR（0.5262, t=1000.1）与 Packet-WRR（0.5265），同时单包 CPU 开销显著低于堆实现 VC-WFQ（0.18 vs 0.31 μs/pkt, t=-49.9）；官方结论：成立。

## 探索实验官方结论与复现

- **官方结论标签**：`成立`
- **独立评审人数**：3 名独立只读子智能体（Reviewer-A / Reviewer-B / Reviewer-C）
- **复现命令**：`python3 experiment.py`（12 种子 `df=11, t_crit=2.201`，结果保存于 `results.json` 与 `benchmark_plot.png`）

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 3 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A/B/C 三方修复：彻底修复 `run_rr` 每包全队列扫描导致的 3.8× 计时偏差（`Packet-RR` 现为 0.14 μs/pkt）、修复 `run_drr` 小 quantum 提前退出边界、引入预热+5次中位数计时并修正图表总标题；12 种子全量复验并视觉验收图表。

## 权威参照（References）

- [Shreedhar & Varghese (1996): Efficient Fair Queueing Using Deficit Round-Robin (IEEE/ACM ToN)](https://doi.org/10.1109/90.502236)
- [Demers, Keshav & Shenker (1989): Analysis and Simulation of a Fair Queueing Algorithm (SIGCOMM)](https://doi.org/10.1145/75246.75248)
- [Jain, Chiu & Hawe (1984): A Quantitative Measure of Fairness and Discrimination](https://arxiv.org/abs/cs/9809099)
