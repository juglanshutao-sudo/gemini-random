# 探索研发：最小生成树 Kruskal vs Prim(Heap/Dense) vs Borůvka 基准实验室

- **项目 ID**：`kruskal-vs-prim-boruvka-mst-lab--gem17d2--p15`
- **批次**：`20261230-gem-17d2`（槽位 `P15`）
- **类别**：`E` — 探索性算法与基准研究
- **入口文件**：`mst_lab.py`
- **独立评审数**：3 名
- **官方实验结论**：`部分成立`

## 项目简介

12 种子可复现实验对比 Kruskal（DSU）、Prim 二叉堆、Prim 稠密矩阵与 Borůvka 并行轮次算法在稀疏图（V=400, E≈1200）与 50% 稠密图（V=400, E≈40000）上的操作数与墙钟耗时。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：3 名独立评审一致建议「部分成立」（MAJOR）：H1 稀疏图全部通过，但 H2 稠密图被数据直接否证（C 实现的 Timsort 使 Kruskal 墙钟快于纯 Python 标量循环的 Prim_Dense，比值 0.41× 远低于 ≥2.0× 阈值）；同时指出 V1 Kruskal ops 为估算公式。
- **V3（修复复验）**：将 Kruskal ops 改为独立非计时轮次的真实排序比较计数 + DSU 路径压缩步数（稀疏图 Kruskal/Prim_Dense 降至 0.84%，Prim_Heap 1.12%，Borůvka 4.0 轮，H1 全部成立）；严格保留 H2 否证结果（稠密图 Kruskal/Prim_Dense 墙钟 0.41× < 2.0×），诚实记录 Python 解释器常数效应，官方结论「部分成立」。

## 真实权威参照

- [Joseph B. Kruskal (1956) — On the Shortest Spanning Subtree of a Graph (Proc. AMS)](https://www.ams.org/journals/proc/1956-007-01/S0002-9939-1956-0078686-7/)
- [Robert C. Prim (1957) — Shortest Connection Networks and Some Generalizations (Bell Syst. Tech. J.)](https://ieeexplore.ieee.org/document/6773228)
- [Cormen, Leiserson, Rivest & Stein (2022) — Introduction to Algorithms (CLRS 4th ed., Ch. 21 MST)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
