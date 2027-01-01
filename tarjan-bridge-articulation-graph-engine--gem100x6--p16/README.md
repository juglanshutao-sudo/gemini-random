# Tarjan 迭代式无向图桥、割点与点双连通分量 O(V+E) 引擎

- **项目编号**：`tarjan-bridge-articulation-graph-engine--gem100x6--p16`
- **所属批次**：`20270102-gem-100x6`（槽位 `P16`，类别 `B · 图论算法与离散结构引擎`）
- **入口文件**：`tarjan_bridge.py`
- **独立评审人数**：1 名（已完成 V0—V3 迭代闭环）

## 项目简介

零依赖 Python 非递归 Tarjan 算法引擎，单次显式栈 DFS 线性时间求解无向图的桥（Bridges）、割点（Articulation Points）与点双连通分量（BCC），经 200 组随机图暴力 Oracle 100% 交叉验证，5,000 节点大图耗时 11.27 ms。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 1 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：应用 Reviewer-A（PASS_WITH_FIXES）修复：移除无效 `or True` 条件并完整实现 `--json` 机器可读输出模式；自测与 `--json` 复验全部通过（oracle_graphs=200, big_n=5000, time_ms=11.27）。

## 权威参照

- [Tarjan, R. E. (1972): Depth-First Search and Linear Graph Algorithms (SIAM J. Comput.)](https://doi.org/10.1137/0201010)
- [Hopcroft, J. & Tarjan, R. (1973): Algorithm 447: Efficient Algorithms for Graph Manipulation (CACM)](https://doi.org/10.1145/362248.362272)
- [CP-Algorithms: Finding Bridges and Articulation Points in O(N+M)](https://cp-algorithms.com/graph/bridge-searching.html)
