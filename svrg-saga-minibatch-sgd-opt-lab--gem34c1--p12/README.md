# P12 — L2 正则化逻辑回归中方差缩减随机梯度（SVRG/SAGA）与 SGD/GD 对照实验室

- **项目 ID**：`svrg-saga-minibatch-sgd-opt-lab--gem34c1--p12`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **当前状态**：已完成（V3）

## 概述

在 12 组固定随机种子（3401..3412，严格对齐 30n 次单样本梯度评估预算）下对比 Full-GD、SGD-Decay、SVRG 与 SAGA：良态下 SVRG（-4.703, t=-8.87）与 SAGA（-9.485, t=-13.81）均 12/12 显著击败 SGD（-2.720）；病态下 SAGA（-4.458, t=-19.83）与 SVRG（-3.161, t=-15.11）均 12/12 显著击败 Full-GD（-2.478），官方结论：成立。

## 探索实验官方结论

- **官方结论标签**：`成立`
- **随机种子**：`3401..3412`（12 种子固定配对 t 检验，df=11，临界值 `t_crit=2.201`）
- **产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（已视觉检查）

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`experiment.py`）与自动化测试/数值基准验证。
- **V2**：3 名独立评审员（#1/#2/#3）均验证 30n 梯度预算严格对齐、Newton-IRLS 基准梯度范数 <= 4e-17、全部 4 项判据 12/12 胜出，认可「成立」结论，并指出 SAGA 的 O(nd) 内存代价与 SVRG 重算 g_old 机制。
- **V3**：在报告中补充 SAGA O(nd) vs SVRG O(d) 内存-步数权衡分析，复验 --self-test 2/2 PASSED 及图表视觉检查通过。

## 权威参照

- [Johnson, R. & Zhang, T. (2013) — Accelerating Stochastic Gradient Descent using Predictive Variance Reduction (SVRG), NeurIPS](https://papers.nips.cc/paper/2013/hash/ac1dd209cbcc5e5d1c6e28598e8cbbe8-Abstract.html)
- [Defazio, A., Bach, F., & Lacoste-Julien, S. (2014) — SAGA: A Fast Incremental Gradient Method With Support for Non-Strongly Convex Composite Objectives, NeurIPS](https://arxiv.org/abs/1407.0202)
- [Bottou, L., Curtis, F. E., & Nocedal, J. (2018) — Optimization Methods for Large-Scale Machine Learning, SIAM Review](https://arxiv.org/abs/1606.04838)
