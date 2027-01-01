# Prim 二叉堆 vs Prim 稠密矩阵 vs Kruskal vs Borůvka 最小生成树密度交叉点探索评测

- **项目编号**：`prim-mst-heap-vs-prim-dense-kruskal-boruvka-lab--gem84g9--p15`
- **所属批次**：`20270101-gem-84g9`（槽位 `P15`，类别 `D`）
- **探索研发**：是 | **真实需求证据**：否 | **独立评审数**：3
- **官方实验结论**：`部分成立`
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`

## 简介

12 种子（稀疏 V=350 E=1050、中等 V=350 E=5250、稠密 V=260 p=0.70 E≈23,627，3次重复+随机顺序，MST 权值误差 <1e-6）最小生成树四算法多基线对照实验，官方结论「部分成立」：在稠密图上，O(V²) 的 Prim 稠密矩阵版（2.41 ms）显著击败全部三项基线（Prim 堆 6.55 ms t=8.80、Kruskal 4.96 ms t=16.05、Borůvka 13.44 ms t=155.99）；但在稀疏图上，虽然 Prim 堆（0.365 ms）大幅快于 Prim 稠密（4.12 ms）与 Borůvka（0.724 ms），却因 CPython 的 C 层 `sorted()` + 扁平并查集优势而慢于 Kruskal（0.257 ms, t=-11.08）。

## 运行与验证

运行 `python3 experiment.py` 复现 12 种子统计、`results.json` 与 `benchmark_plot.png`。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 3 名独立评审审查并形成结构化缺陷清单。
- **V3**：三名独立评审（Reviewer-A/B/C）中 Reviewer-C 指出 V1/V2 判据未将 Kruskal 纳入稀疏图全基线胜出条件存在选择性比较风险，并建议补充断图保护、Borůvka 按秩合并、预热与图规模记录 → V3 纳入全三项基线配对检验后，诚实检出稀疏图 Kruskal 快于 Prim 堆（0.257 vs 0.365 ms, t=-11.08），官方结论严格降级为「部分成立」。

## 参考资料

- [Prim (1957) — Shortest Connection Networks and Some Generalizations (Bell Syst. Tech. J.)](https://doi.org/10.1002/j.1538-7305.1957.tb01515.x)
- [Kruskal (1956) — On the Shortest Spanning Subtree of a Graph (Proc. AMS)](https://doi.org/10.1090/S0002-9939-1956-0078686-7)
- [Nešetřil, Milková & Nešetřilová (2001) — Otakar Borůvka on Minimum Spanning Tree Problem (Discrete Math.)](https://doi.org/10.1016/S0012-365X(00)00224-7)
