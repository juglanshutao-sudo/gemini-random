# Knuth 洗牌 vs 朴素全范围交换 vs 随机键排序 vs Sattolo 偏差与性能探索评测

- **项目编号**：`knuth-shuffle-vs-naive-swap-sortkey-bias-lab--gem84g9--p11`
- **所属批次**：`20270101-gem-84g9`（槽位 `P11`，类别 `D`）
- **探索研发**：是 | **真实需求证据**：否 | **独立评审数**：3
- **官方实验结论**：`有条件成立`
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`

## 简介

12 种子（n=4 每种子 24,000 次排列统计 + n=20 不动点 + n=5,000 10次重复随机顺序计时）洗牌算法均匀性与速度对照实验，官方结论「有条件成立」：Knuth 严格无偏（TVD=0.01171, χ²=21.90 < 35.17），显著优于存在组合偏差的 Naive Swap（TVD=0.06652, t=38.06）与零不动点 Sattolo（TVD=0.75000）；但在 CPython n=5,000 下，依托 C 层 Timsort 的 Sort-Key（0.92 ms）反超纯 Python 循环 Knuth（1.06 ms, t=-35.93），故速度假设仅在同语言底层实现下成立。

## 运行与验证

运行 `python3 experiment.py` 复现 12 种子统计、`results.json` 与 `benchmark_plot.png`。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 3 名独立评审审查并形成结构化缺陷清单。
- **V3**：三名独立评审（Reviewer-A/B/C）中 Reviewer-C 检出 `len(name)` 导致 `sortkey`/`sattolo` 种子冲突、缺少预热与随机执行顺序及固定 TVD 阈值过脆 → V3 改为显式算法索引种子、增加预热+10次重复+随机顺序+边界断言，并改用 TVD<0.02 且 χ²<35.17（df=23, α=0.05）判据，复跑维持诚实结论「有条件成立」，图表复检清晰。

## 参考资料

- [Knuth (1997) — The Art of Computer Programming, Vol. 2: Seminumerical Algorithms (Algorithm P)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Durstenfeld (1964) — Algorithm 235: Random Permutation (CACM)](https://dl.acm.org/doi/10.1145/364520.364540)
- [Wilson (2004) — Overview of Sattolo's Algorithm](https://algo.inria.fr/seminars/sem04-05/wilson.pdf)
