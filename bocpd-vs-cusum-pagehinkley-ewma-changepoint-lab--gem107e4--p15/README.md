# BOCPD (NIG) vs CUSUM, Page-Hinkley & EWMA 12 种子在线变点检测实验

- **项目 ID**：`bocpd-vs-cusum-pagehinkley-ewma-changepoint-lab--gem107e4--p15`
- **批次 / 槽位**：`20270102-gem-107e4` / `P15`
- **类别**：`D`（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

12 种子在线变点检测对照实验（360 步流，容忍窗口 [0,+25]）：采用公平 20 样本重中心化后，均值突变场景下 BOCPD（F1=1.000）、Page-Hinkley（1.000）与 CUSUM（0.906）均表现优异；纯方差突变场景（Δμ=0）下 BOCPD 以 F1=0.956 碾压 CUSUM（0.332, t=14.91）、Page-Hinkley（0.384）与 EWMA（0.328），但单流耗时高出约 640 倍（44.80 vs 0.070 ms）；官方结论：成立。

## 探索实验官方结论与复现

- **官方结论标签**：`成立`
- **独立评审人数**：3 名独立只读子智能体（Reviewer-A / Reviewer-B / Reviewer-C）
- **复现命令**：`python3 experiment.py`（12 种子 `df=11, t_crit=2.201`，结果保存于 `results.json` 与 `benchmark_plot.png`）

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 3 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A/B/C 三方核心修复：将 CUSUM 与 EWMA 告警后单点重置改为公平的 20 样本滑动重中心化窗口、为 BOCPD 归一化增加 `Z > 0`/`s > 0` 保护、修正图表纵轴标签为 `([0, +25] steps)` 并为超快基线保留 3 位小数；12 种子全量复验并视觉验收图表。

## 权威参照（References）

- [Adams & MacKay (2007): Bayesian Online Changepoint Detection (arXiv:0710.3742)](https://arxiv.org/abs/0710.3742)
- [Page (1954): Continuous Inspection Schemes (Biometrika)](https://doi.org/10.1093/biomet/41.1-2.100)
- [Roberts (1959): Control Chart Tests Based on Geometric Moving Averages (Technometrics)](https://doi.org/10.1080/00401706.1959.10489860)
