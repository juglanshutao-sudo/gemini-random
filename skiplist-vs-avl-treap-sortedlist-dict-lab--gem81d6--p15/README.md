# Skip List vs AVL 树 vs Treap vs 有序数组有序字典多负载探索评测

- **项目编号**：`skiplist-vs-avl-treap-sortedlist-dict-lab--gem81d6--p15`
- **所属批次**：`20270101-gem-81d6`（槽位 `P15`，类别 `D`）
- **主入口**：`experiment.py / results.json / benchmark_plot.png`
- **独立评审数**：3
- **状态**：已完成

## 项目简介

12 种子（5 次中位数计时 + GC 隔离）纯 Python 有序字典对照实验，官方结论「有条件成立」：全部结构通过 300 键等价性断言；在随机插入查询（A: SkipList 4.136±0.101ms vs AVL 4.585±0.048ms, t=-17.56）、单调插入（B: 3.721 vs 4.623ms, t=-21.41）及范围扫描（C: SkipList 1.008±0.040ms 显著快于 AVL 2.867ms t=-148.96 与 Treap 2.959ms t=-98.12）中 Skip List 稳定胜过旋转平衡树；但在 N=1800–2200 规模下 C 实现的有序数组（bisect + list.insert/slice）在三负载均最快（A: 0.981ms, B: 0.629ms, C: 0.211ms, t=+77.51）。

## 探索假设与失败判据

- **可证伪假设**：假设 H1–H3：在纯 Python 实现的有序字典对照中，Skip List 在范围扫描（Regime C）上凭借底层单链顺序遍历显著快于 AVL 树与 Treap 的树递归遍历；但在中等规模（N≈2000）下，底层由 C 连续内存驱动的 Sorted Array (bisect) 凭借缓存局部性与极低解释器开销仍将显著快于纯 Python 指针结构。
- **失败判据**：若任一结构在等价性测试中出现 contains 或 range_query 不一致，或在 Regime C 中 Skip List 未显著快于 AVL 树（df=11, t_crit=2.201），则假设降级或否证。
- **官方结论**：**有条件成立**
- **基准图表**：![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 3 名独立评审员代码与实验审查。
- **V3**：Reviewer-A/B 给 PASS，Reviewer-C 指出首轮计时受 Python GC 抖动影响导致方差尖峰 → V3 已引入 warmup + gc.disable() + 5 次重复取中位数计时，重跑后三负载 CV 降至 1%–4%（A: 4.136±0.101 vs AVL 4.585±0.048, C: 1.008±0.040 vs AVL 2.867±0.061 vs SortedArray 0.211±0.008），图表视觉复检无重叠。

## 权威参考资料

- [Pugh (1990) — Skip Lists: A Probabilistic Alternative to Balanced Trees (CACM)](https://dl.acm.org/doi/10.1145/78973.78977)
- [Seidel & Aragon (1996) — Randomized Search Trees (Treaps, Algorithmica)](https://link.springer.com/article/10.1007/BF01940876)
- [Adelson-Velsky & Landis (1962) — An Algorithm for the Organization of Information (AVL Trees)](https://en.wikipedia.org/wiki/AVL_tree)
