# P13 — Multi-Armed Bandits under Delayed Feedback (Thompson vs UCB1 vs Epsilon-Greedy) Lab

- **Project ID**: `bandit-delayed-feedback-lab--gem9c4f--p13`
- **Batch**: `20261230-gem-9c4f` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `delayed_bandit_lab.py` | **Independent Reviews**: `3`
- **Official Verdict**: `部分成立`

## Overview
16-seed CRN bandit benchmark (10 Bernoulli arms, T=2000) across feedback delays {0, 25, 80} comparing textbook UCB1, variance-calibrated UCB_Tuned (c=0.5), Thompson Sampling, and Epsilon-Greedy (0.10).

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: All 3 Independent Reviewers (A, B, C) confirmed H1 passed decisively (Thompson beats UCB1 by 70.5% at delay=80) while H2 failed for textbook UCB1 (c=sqrt(2)) at delay=0 (232.60 vs EpsGreedy 130.32; ratio 1.28x < 1.5x), converging on verdict 部分成立.
- **V3 (Fixes & Regression)**: Retained textbook UCB1 without moving goalposts and added variance-calibrated UCB_Tuned (c=0.5) as a 4th baseline across 16 seeds: at delay=80, Thompson (87.16) cuts regret 70.73% vs UCB1 (297.79) and 61.29% vs UCB_Tuned (225.19); at delay=0, Thompson (63.72) beats EpsGreedy (97.19) by 34.44% while textbook UCB1 (232.60) still over-explores (ratio 1.28x; UCB_Tuned ratio 2.27x). Official Verdict: 部分成立.

## Authoritative References
- [Chapelle & Li (2011) An Empirical Evaluation of Thompson Sampling, NeurIPS](https://proceedings.neurips.cc/paper/2011/hash/e53a0a2978c28872a4505bdb51db06dc-Abstract.html)
- [Joulani, Gyorgy & Szepesvari (2013) Online Learning under Delayed Feedback, ICML](https://proceedings.mlr.press/v28/joulani13.html)
- [Auer, Cesa-Bianchi & Fischer (2002) Finite-time Analysis of the Multiarmed Bandit Problem, Machine Learning](https://link.springer.com/article/10.1023/A:1013689704352)

## Benchmark Plot
![Benchmark Plot](benchmark_plot.png)
