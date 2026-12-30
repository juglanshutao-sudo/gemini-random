# 1:20 极度不平衡分类下 Focal Loss、类别加权与 Platt 概率校准探索实验室

- **项目编号**：`focal-classweight-pr-auc-lab--gem32a9--p15`
- **所属批次**：`20261230-gem-32a9`（槽位 `P15`）
- **类别**：`D` — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在 1:20 严格分层划分（1050/420/630）与 12 种子下对比 Standard-LogReg、ClassWeighted、Focal Loss、Platt-CW 与 Platt-Focal：Platt 校准在两种分布下均以 12/12 胜率将 Brier Score 大幅压低至匹配 Standard-LogReg（t=-41.1904 vs CW，t=-41.2314 vs Focal），同时 PR-AUC 与 Standard-LogReg 无显著退化，官方结论：成立。

## 探索研发结论与实验摘要

- **官方结论标签**：`成立`（`Supported`）
- **随机种子**：`3201..3212`（12 种子配对 t 检验，`df=11`, `t_crit=2.201`）
- **结果图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：3 名独立评审员（#1/#2/#3）确认解析 Focal 梯度经有限差分验证精确，但检出 MAJOR 缺陷：缺少 Platt-Calibrated-CW 对照以解耦校准与损失函数、非分层划分导致少数类样本量波动、以及缺少 Platt-Focal vs Standard-LogReg 的 Brier 配对 t 检验。
- **V3 修复复验**：V3 改为精确 1:20 分层三向划分，新增 Platt-Calibrated-CW 对照组与 Platt-Focal vs Standard-LogReg Brier 配对 t 检验，重跑 12 种子并视觉复验 5 柱新图表（结论更新为「成立」）。

## 权威参照

- [Lin, T.-Y. et al. (2017) — Focal Loss for Dense Object Detection, ICCV](https://arxiv.org/abs/1708.02002)
- [Platt, J. (1999) — Probabilistic Outputs for Support Vector Machines](https://www.researchgate.net/publication/2594015_Probabilistic_Outputs_for_Support_Vector_Machines_and_Comparisons_to_Regularized_Likelihood_Methods)
- [Saito, T. & Rehmsmeier, M. (2015) — The Precision-Recall Plot Is More Informative than the ROC Plot on Imbalanced Datasets, PLOS ONE](https://doi.org/10.1371/journal.pone.0118432)
