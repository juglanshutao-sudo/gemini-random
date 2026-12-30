# P15 — 线性与非线性错配上下文多臂老虎机中 LinUCB、Linear-TS 与 UCB1 对照实验室

- **项目 ID**：`linucb-lints-contextual-bandit-lab--gem34c1--p15`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **当前状态**：已完成（V3）

## 概述

在 12 组固定随机种子（3401..3412，T=600, K=5, d=6）下对比 Epsilon-Greedy、UCB1、LinUCB 与 Linear-TS：线性可实现环境下 LinUCB（19.90, t=-67.74）与 Linear-TS（31.39, t=-65.86）均 12/12 碾压 UCB1（286.79）；纯二次错配环境下 LinUCB（125.53）反而显著劣于 UCB1（109.78, t=+4.75, 仅 1/12 胜），官方结论：有条件成立。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **随机种子**：`3401..3412`（12 种子固定配对 t 检验，df=11，临界值 `t_crit=2.201`）
- **产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（已视觉检查）

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`experiment.py`）与自动化测试/数值基准验证。
- **V2**：3 名独立评审员（#1/#2/#3）均确认 Sherman-Morrison 秩 1 更新与二次零线性相关构造严格正确、一致认可「有条件成立」结论科学诚实，并指出冗余 rng / A 变量与协方差对称化建议（MINOR）。
- **V3**：V3 清理冗余 rng 与 A 变量并对后验协方差显式对称化 0.5*(A_inv + A_inv.T)，重跑复验结果完全一致且 --self-test 2/2 PASSED。

## 权威参照

- [Li, L. et al. (2010) — A Contextual-Bandit Approach to Personalized News Article Recommendation (LinUCB), WWW](https://arxiv.org/abs/1003.0146)
- [Agrawal, S. & Goyal, N. (2013) — Thompson Sampling for Contextual Bandits with Linear Payoffs, ICML](https://arxiv.org/abs/1209.3352)
- [Lattimore, T. & Szepesvári, C. (2020) — Bandit Algorithms, Cambridge University Press](https://tor-lattimore.com/downloads/book/book.pdf)
