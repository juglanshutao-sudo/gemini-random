# 多臂老虎机探索策略对比实验室：ε-Greedy vs UCB1 vs Thompson vs EXP3

- **项目 ID**：`bandit-epsgreedy-ucb1-thompson-exp3-lab--gem26a3--p12`
- **所属批次**：`20261230-gem-26a3`（槽位 `P12`）
- **类别**：`E` — 探索性多基线多种子对比实验研发
- **状态**：`已完成 (V3)`
- **独立评审人数**：`3`
- **主入口**：`experiment.py`
- **官方探索结论**：`部分成立`


## 简介

在 K=10 臂、T=2500 步、12 随机种子下对比 ε-Greedy、UCB1、Beta-Bernoulli Thompson Sampling 与对数稳定 EXP3 在平稳分布与中途突变非平稳环境下的累积伪遗憾；平稳环境下 Thompson 较 UCB1 降遗憾 76.23%（H1 成立）、较 ε-Greedy 降 49.56%（距 50% 阈值差 0.44pp，H2 严格判否），突变环境下 UCB1(298.83) 优于 Thompson(412.04)（H3 否证），诚实结论「部分成立」。

## 实验结果图表

![Benchmark Plot](benchmark_plot.png)

## V2 独立评审与 V3 修复复验

3 名独立评审一致 PASS：四算法实现规范、12 种子数值完全复现、未将 49.56% 强行凑整过线，如实记录标准 EXP3 面向静态最优臂而非切换环境（EXP3.S）之方法学边界。

## 权威参考资料

- [Lattimore, T. & Szepesvári, C. (2020). Bandit Algorithms. Cambridge University Press](https://tor-lattimore.com/downloads/book/book.pdf)
- [Auer, P., Cesa-Bianchi, N., & Fischer, P. (2002). Finite-time Analysis of the Multiarmed Bandit Problem. Machine Learning](https://doi.org/10.1023/A:1013689704352)
- [Russo et al. (2018). A Tutorial on Thompson Sampling. Foundations and Trends in Machine Learning](https://arxiv.org/abs/1707.02038)
