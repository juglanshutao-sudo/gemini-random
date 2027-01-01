# Stein Binary GCD vs Euclidean Mod, Lehmer-Step & Even-Hybrid 12 种子对照实验

- **项目 ID**：`binary-gcd-stein-vs-euclidean-lehmer-gcd-lab--gem99w5--p12`
- **批次 / 槽位**：`20270102-gem-99w5` / `P12`
- **类别**：D（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **配额属性**：探索研发=是 · 真实需求证据=否 · 独立评审=3 人次
- **官方结论**：`有条件成立`
- **当前状态**：`已完成 (V3)`

## 简介

12 种子（9901–9912，250 对/种子）最大公约数算法对照实验：Stein Binary 100% 消除取模除法（0.0 vs 37.6），但随机 64 位整数循环步数更高（44.2 vs 37.6）；Fibonacci 最坏工况下 EvenHybrid（17.9）与 LehmerStep（34.2）大幅优于 EuclidMod（71.6）。官方结论：有条件成立。

## V3 评审修复与验证记录

应用三名独立评审（Reviewer-A/B/C）修复：全部 4 种 GCD 函数补齐 `abs(a), abs(b)` 负整数防御、条件化 verdict 判定，并修正 `power2_heavy` 工况下 LehmerStep（2.7）优于 EvenHybrid（8.0）的精准表述；12 种子复验通过。

## 基准图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [Stein (1967): Computational Problems Associated with Racah Algebra (Journal of Computational Physics)](https://doi.org/10.1016/0021-9991(67)90047-2)
- [Lehmer (1938): Euclid's Algorithm for Large Numbers (American Mathematical Monthly)](https://doi.org/10.2307/2302607)
- [Knuth (1997): The Art of Computer Programming, Vol. 2 — Seminumerical Algorithms (Section 4.5.2)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
