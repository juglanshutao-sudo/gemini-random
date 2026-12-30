# 流式概念漂移检测（Page-Hinkley / ADWIN / CUSUM / Fixed-Window-Z）探索实验室

- **项目编号**：`drift-detect-page-hinkley-adwin-lab--gem32a9--p12`
- **所属批次**：`20261230-gem-32a9`（槽位 `P12`）
- **类别**：`D` — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在 12 种子 × 25 条流上对比 4 种漂移检测器在突变与线性渐变漂移下的检测延迟与误报率；V3 校准 CUSUM 阈值并修正误报重跑窗口后，Page-Hinkley（t=-19.8706, 12/12 胜）与 ADWIN（t=-16.9525, 12/12 胜）均在低误报率下显著优于 Fixed-Window-Z，官方结论：成立。

## 探索研发结论与实验摘要

- **官方结论标签**：`成立`（`Supported`）
- **随机种子**：`3201..3212`（12 种子配对 t 检验，`df=11`, `t_crit=2.201`）
- **结果图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：3 名独立评审员（#1/#2/#3）一致检出两项 MAJOR 问题：CUSUM 阈值未对齐导致 23.3% 误报率混杂，以及误报后固定 onset-60 重跑给 Fixed-Window-Z（需 100 步）引入 40 步结构性惩罚，并指出自测存在恒真断言。
- **V3 修复复验**：V3 校准 CUSUM 阈值至 16.5（FAR 降至 6.3%）、按各检测器预热长度修正重跑切片（FWZ 用 onset-100）、新增 cond_delay_mean 指标并替换恒真自测为 20 流空假说 FAR 校验，重跑 12 种子并视觉复验新图表（结论仍为「成立」）。

## 权威参照

- [Page, E. S. (1954) — Continuous Inspection Schemes, Biometrika](https://doi.org/10.1093/biomet/41.1-2.100)
- [Bifet, A. & Gavaldà, R. (2007) — Learning from Time-Changing Data with Adaptive Windowing (ADWIN), SDM](https://doi.org/10.1137/1.9781611972771.42)
- [Gama, J. et al. (2014) — A Survey on Concept Drift Adaptation, ACM Computing Surveys](https://doi.org/10.1145/2523813)
