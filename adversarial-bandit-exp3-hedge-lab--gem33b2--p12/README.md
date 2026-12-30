# P12 — 周期翻转对抗环境与平稳环境下多臂老虎机（UCB1/TS/EXP3/EXP3-IX）遗憾对照实验室

- **项目 ID**：`adversarial-bandit-exp3-hedge-lab--gem33b2--p12`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **当前状态**：已完成（V3）

## 概述

在 12 组固定随机种子（3301..3312，T=2000, K=6, 8 trials/seed）下检验 EXP3-IX 在 250 步周期翻转非平稳环境中是否显著优于随机老虎机：实验诚实证伪原假设——在固定单臂外部遗憾口径下，UCB1（-469.02）与 Thompson Sampling（-34.67）因切换追踪机制取得负外部遗憾，显著优于 EXP3（+105.39）与 EXP3-IX（+119.19，t=+123.96, 0/12 胜），仅鲁棒性代价判据 c3 成立，官方结论：已否证。

## 探索实验官方结论

- **官方结论标签**：`已否证`
- **随机种子**：`3301..3312`（12 种子固定配对 t 检验，df=11，临界值 `t_crit=2.201`）
- **产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（已视觉检查）

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`experiment.py`）与自动化测试/数值基准验证。
- **V2**：3 名独立评审员（#1/#2/#3）一致认可实验未篡改判据、如实报告周期翻转场景下随机算法获负外部遗憾并给出「已否证」结论的科学诚实性，并分析核心机制：固定单臂外部遗憾不惩罚非自适应周期切换，真正需要对比自适应对手或动态/切换遗憾（Switching Regret）。
- **V3**：在 README 与批次报告中完整保留「已否证」官方标签与负外部遗憾机理解释，复验 --self-test 4/4 PASSED 及 benchmark_plot.png（含 y=0 参考线与对称误差棒）视觉检查通过。

## 权威参照

- [Auer, P., Cesa-Bianchi, N., Freund, Y., & Schapire, R. E. (2002) — The Nonstochastic Multiarmed Bandit Problem, SIAM J. Comput.](https://doi.org/10.1137/S0097539701398375)
- [Neu, G. (2015) — Explore no more: Improved high-probability regret bounds for non-stochastic bandits (EXP3-IX), NeurIPS](https://arxiv.org/abs/1506.03271)
- [Lattimore, T. & Szepesvári, C. (2020) — Bandit Algorithms, Cambridge University Press](https://tor-lattimore.com/downloads/book/book.pdf)
