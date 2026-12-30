# 探索研发：二分图最大匹配 Hopcroft-Karp vs 标准 Kuhn DFS vs 贪心热启动 Kuhn 基准实验室

- **项目编号**：`bipartite-match-hopcroft-karp-vs-kuhn-lab--gem20a7--p15`（Batch `20261230-gem-20a7` / `P15`）
- **类别**：`E` — 探索性算法与基准研究
- **入口文件**：`bipartite_match_lab.py`
- **当前状态**：`已完成`（`V3`）

## 简介

12 种子可复现图匹配实验，在稀疏随机图（N=500）、稠密随机图（N=350）与长增广路陷阱链对抗图（N=450）三类机制下对比 Hopcroft-Karp O(E√V)、标准 Kuhn DFS 与贪心热启动 Kuhn 的性能边界。

## 探索研发结论

- **官方结论标签**：`成立`
- **独立评审数量**：3 名独立只读评审员完成 V2 审计并在 V3 复验
- **实验产物**：`results.json` 与 `benchmark_plot.png`（已视觉核验）

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：3 名独立评审确认三算法在随机/空图/非方阵二分图上匹配基数 100% 一致，指出 results.json 缺失 IQR 离散度统计、H2 代码漏写稠密图 2× 显式校验，并提醒对抗链图上贪心热启动可一次性匹配 449/450 节点。
- **V3**：补齐全部机制的 IQR 离散度统计、在 H2 判据中显式加入 dense_random <= 2.0×HK 校验并重跑 12 种子基准与视觉复核图表：对抗链图 Hopcroft-Karp（0.919ms）较标准 Kuhn（32.013ms）加速 34.84×（H1 通过）；稀疏/稠密随机图贪心热启动较标准 Kuhn 加速 1.71× / 7.50× 且均在 HK 2× 之内（H2 通过），官方结论「成立」，并在报告中如实披露贪心热启动在链图的高饱和特性。

## 参考资料

- [Hopcroft & Karp (1973) — An n^(5/2) Algorithm for Maximum Matchings in Bipartite Graphs (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/0202019)
- [CP-Algorithms — Kuhn's Algorithm for Maximum Bipartite Matching](https://cp-algorithms.com/graph/kuhn_maximum_bipartite_matching.html)
- [Cormen et al. (CLRS 4th ed.) — Maximum Bipartite Matching](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
