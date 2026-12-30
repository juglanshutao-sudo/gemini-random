# 多臂伯努利老虎机（Thompson Sampling / KL-UCB / UCB1 / ε-Greedy）有限时域探索实验室

- **项目编号**：`bandit-ucb1-thompson-klucb-lab--gem32a9--p13`
- **所属批次**：`20261230-gem-32a9`（槽位 `P13`）
- **类别**：`D` — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在 T=2000, K=8, 12 种子 × 10 次试验下采用 CRN 共同随机数对比 4 种策略：Thompson 与 KL-UCB 在宽/窄间隙下均以 12/12 胜率碾压 UCB1，但在窄间隙（Δ=0.04）有限时域下 KL-UCB 探索项偏保守（t=11.5267 弱于 ε-Greedy）且 Thompson 与 ε-Greedy 持平（t=-0.7432），官方结论诚实评定为：有条件成立。

## 探索研发结论与实验摘要

- **官方结论标签**：`有条件成立`（`Conditionally Supported`）
- **随机种子**：`3201..3212`（12 种子配对 t 检验，`df=11`, `t_crit=2.201`）
- **结果图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：3 名独立评审员（#1/#2/#3）均认可「有条件成立」的诚实结论与有限时域过探索发现，建议改为 CRN 共享奖励序列以提升配对检验统计功效，并消除硬编码最优臂 arm==0。
- **V3 修复复验**：V3 改为 CRN 共享 (horizon, K) 伯努利奖励矩阵并采用 np.argmax(probs) 动态最优臂，重跑 12 种子后差异标准差显著收敛（t_kl_vs_eg=+11.53），视觉复验新图表通过。

## 权威参照

- [Auer, P., Cesa-Bianchi, N. & Fischer, P. (2002) — Finite-time Analysis of the Multiarmed Bandit Problem (UCB1)](https://doi.org/10.1023/A:1013689704352)
- [Garivier, A. & Cappé, O. (2011) — The KL-UCB Algorithm for Bounded Stochastic Bandits, COLT](https://proceedings.mlr.press/v19/garivier11a.html)
- [Agrawal, S. & Goyal, N. (2012) — Analysis of Thompson Sampling for the Multi-armed Bandit Problem, COLT](https://proceedings.mlr.press/v23/agrawal12.html)
