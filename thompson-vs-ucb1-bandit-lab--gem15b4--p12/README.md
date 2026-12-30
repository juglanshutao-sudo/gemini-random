# Exploratory Lab: Multi-Armed Bernoulli Bandit Regret (Thompson Sampling vs KL-UCB vs UCB1 vs ε-Greedy)

- **项目编号**：`thompson-vs-ucb1-bandit-lab--gem15b4--p12`（批次 `20261230-gem-15b4` / 槽位 `P12`）
- **分类**：E · 探索研发与对照实验
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`bandit_regret_lab.py`

## 简介
12-seed paired Common Random Numbers (CRN) Bernoulli bandit benchmark (K=10, T=5,000) comparing Thompson Sampling, KL-UCB, UCB1, and ε-Greedy (0.1). On standard 10-arm, TS cuts regret by 80.07% vs UCB1 and 69.60% vs ε-Greedy, while KL-UCB cuts 56.68% vs UCB1 but only 33.94% vs ε-Greedy (<65% H1 fail). On hard near-tie (Δ=0.05), TS cuts regret 32.51% vs UCB1 (pass) but reaches only 62.80% late optimal-arm pulls (<70% H2 fail). Unanimous 3/3 verdict: 部分成立.

## 探索研发结论
- **官方结论标签**：`部分成立`（3 名独立评审全票一致）
- **结果文件**：`results.json`、`benchmark_plot.png`（已视觉检查）

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：Upgraded experimental harness to paired Common Random Numbers (shared reward matrix per seed across all 4 algorithms) while strictly preserving preregistered H1/H2 thresholds; 3/3 unanimous verdict: 部分成立.

## 权威参考
- [Agrawal, S. & Goyal, N. (2012) Analysis of Thompson Sampling for the Multi-Armed Bandit Problem — COLT](https://proceedings.mlr.press/v23/agrawal12.html)
- [Auer, P., Cesa-Bianchi, N. & Fischer, P. (2002) Finite-Time Analysis of the Multiarmed Bandit Problem (UCB1) — Machine Learning](https://doi.org/10.1023/A:1013689704352)
- [Garivier, A. & Cappé, O. (2011) The KL-UCB Algorithm for Bounded Stochastic Bandits — COLT](https://proceedings.mlr.press/v19/garivier11a.html)
