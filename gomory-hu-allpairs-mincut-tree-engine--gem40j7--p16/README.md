# Gusfield Gomory-Hu 全点对最小割树算法引擎

- **项目编号**：`gomory-hu-allpairs-mincut-tree-engine--gem40j7--p16`
- **批次 / 槽位**：`20261231-gem-40j7` / `P16`
- **类别**：`E`（图论与组合算法核心引擎）
- **入口文件**：`gomory_hu.py`
- **独立评审人次**：1

## 项目简介

纯 Python 实现 Gusfield (1990) 无图收缩 Gomory-Hu 树算法，仅用 n−1 次 Dinic 最大流即可精确回答无向带权图全部 C(n,2) 点对最小割查询，通过非连通图、30 组随机图全点对精确预言机与 n=50 压力测试。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 MINOR：确认 Gusfield 树构造与无向 Dinic 残量图完全正确；V3 按建议将固定 INF=10**18 改为动态边权和 +1、增加 s==t 异常守卫并提升递归栈上限，--self-test 复验全过。

## 权威参照

- [Gusfield, D. (1990) — Very Simple Methods for All Pairs Network Flow Analysis, SIAM J. Comput. 19(1)](https://epubs.siam.org/doi/10.1137/0219009)
- [Gomory, R. E. & Hu, T. C. (1961) — Multi-Terminal Network Flows, J. SIAM 9(4)](https://epubs.siam.org/doi/10.1137/0109047)
- [Dinic, E. A. (1970) — Algorithm for Solution of a Problem of Maximum Flow in Networks with Power Estimation](https://www.cs.bgu.ac.il/~dinitz/Papers/Dinitz_alg.pdf)
