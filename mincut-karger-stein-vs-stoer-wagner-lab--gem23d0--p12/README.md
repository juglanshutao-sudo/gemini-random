# 全局最小割：Karger vs Karger-Stein vs Stoer-Wagner 12 种子实证实验室 (`P12`)

- **批次**：`20261230-gem-23d0` · **类别**：`E` (探索研发与算法实证实验) · **入口**：`experiment.py`
- **独立评审数**：3 · **状态**：已完成 (`V3`)
- **官方结论**：`部分成立`

## 简介

在 12 种子 n=36 植入桥割哑铃图与稀疏环加弦图上对比 Stoer-Wagner、Karger 与 Karger-Stein。V3 实测哑铃图 Stoer-Wagner 1.116ms vs Karger(95%) 3.891ms（3.488×，H1 成立），KS 单次命中率 100% vs Karger 61.7%（1.622× < 2.0×，H2 否证），稀疏环 5 次 Karger 0.787ms 仍慢于 SW 0.432ms（1.824×，H3 否证）；官方结论：部分成立。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：3 名独立评审在 40/40 随机加权图上验证 Stoer-Wagner 与穷举割 100% 一致，指出 1 项 MINOR：karger_stein_single_trial 在 n≤6 基例未检测孤立顶点（非连通图应返回 0）。
- **V3 修复与复验**：V3 在 n≤6 基例补齐 len(nodes) < n 返回 0 的孤立点守卫并复跑 12 种子基准，保持诚实结论「部分成立」。

## 权威参照

- [M. Stoer & F. Wagner (1997) — A Simple Min-Cut Algorithm (JACM 44(4))](https://dl.acm.org/doi/10.1145/263867.263872)
- [D. R. Karger (1993) — Global Min-cuts in RNC, and Other Ramifications of a Simple Min-Cut Algorithm (SODA)](https://dl.acm.org/doi/10.5555/313559.313605)
- [D. R. Karger & C. Stein (1996) — A New Approach to the Minimum Cut Problem (JACM 43(4))](https://dl.acm.org/doi/10.1145/234533.234534)
