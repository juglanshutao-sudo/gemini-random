# 探索研发：Bron-Kerbosch 枢轴+退化序 vs 基础/朴素极大团枚举基准

- **项目编号**：`P12` / `bron-kerbosch-pivot-vs-basic-degen-clique-lab--gem85h0--p12`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`D`（探索研发）
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方实验结论**：`已否证`

## 简介

在 12 独立随机种子、ER(n=55,p=0.22) 与 BA(n=65,m=4) 图上严格对比 BK-Pivot-Degen、BK-Pivot、BK-Basic 与 Naive-Backtrack（4 算法极大团集合 100% 精确一致）。实测退化序+枢轴递归调用仅减少 36.55%(ER)/40.34%(BA)（未达 50% 预设阈值），且小规模图下因退化序预处理开销反而慢于 BK-Basic（ER 0.817ms vs 0.483ms, t=+9.16），官方结论：已否证。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 3 名独立评审审查并定位边界缺陷。
- **V3**：经 3 名独立评审（Reviewer-A/B/C）交叉复核：100% 极大团一致性与全部配对 t 检验零误差复现，反直觉否证结论严谨诚实。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 权威参照

- [Bron & Kerbosch (1973) — Algorithm 457: Finding All Cliques of an Undirected Graph (CACM)](https://doi.org/10.1145/362342.362367)
- [Tomita, Tanaka & Takahashi (2006) — The Worst-Case Time Complexity for Generating All Maximal Cliques](https://doi.org/10.1016/j.tcs.2006.06.015)
- [Eppstein, Löffler & Strash (2013) — Listing All Maximal Cliques in Large Sparse Real-World Graphs (JEA)](https://doi.org/10.1145/2400682.2400685)
