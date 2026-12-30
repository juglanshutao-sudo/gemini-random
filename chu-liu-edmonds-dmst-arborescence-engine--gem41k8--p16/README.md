# Chu-Liu / Edmonds 有向最小生成树（最小树形图）引擎

- **项目 ID**：`chu-liu-edmonds-dmst-arborescence-engine--gem41k8--p16`
- **批次**：`20261231-gem-41k8`（槽位 `P16`）
- **分类**：E — 经典图论与高级算法引擎
- **入口文件**：`dmst_edmonds.py`
- **独立评审数**：1
## 简介

纯 Python 实现 Chu-Liu / Edmonds 最小树形图（Directed MST）算法，支持负权边、零权环、平行边、自环过滤、递归缩环与精确边还原及不可达图判定，通过 40+200 组暴力 Oracle 零误差验证与 n=60 稠密压力测试。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `dmst_edmonds.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员代码/安全/统计审计。
- **V3**：V2 独立评审 PASS（追加 200 组含负权/零权/平行边/自环随机暴力 Oracle 测试 0 偏差，确认缩环与边展开精确无误）。

## 权威参照

- [Chu, Y. J. & Liu, T. H. (1965) — On the Shortest Arborescence of a Directed Graph, Scientia Sinica 14](https://en.wikipedia.org/wiki/Edmonds%27_algorithm)
- [Edmonds, J. (1967) — Optimum Branchings, J. Res. Natl. Bur. Stand. 71B(4)](https://nvlpubs.nist.gov/nistpubs/jres/71B/jresv71Bn4p233_A1b.pdf)
- [Tarjan, R. E. (1977) — Finding Optimum Branchings, Networks 7(1)](https://onlinelibrary.wiley.com/doi/10.1002/net.3230070103)
