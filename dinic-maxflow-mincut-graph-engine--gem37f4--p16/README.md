# Dinic 最大流与最小割核心算法引擎（迭代 DFS + 当前弧优化）

- **项目 ID**：`dinic-maxflow-mincut-graph-engine--gem37f4--p16`
- **所属批次**：`20261231-gem-37f4`（槽位 `P16`，类别 `E` — 经典图论与算法核心引擎）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`dinic_engine.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
纯 Python 实现带当前弧优化与迭代式 DFS 的 Dinic 最大流/最小割引擎，通过 40 组随机图 Edmonds-Karp 预言机比对、最大流最小割定理校验、n=1500 深链防栈溢出（10²² 超大容量）及 402 节点二分匹配压测。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审指出递归 DFS 在 n=1500 链图触发 RecursionError 且固定 INF=10¹⁸ 限制超大边权；V3 全面重构为显式栈迭代 DFS 并采用动态 total_cap 上界，新增 n=1500（容量 10²²）深链回归测试全部通过。

## 权威参照
- [Dinitz, Y. (2006) — Dinitz' Algorithm: The Original Version and Even's Version, LNCS 3895](https://link.springer.com/chapter/10.1007/11685654_10)
- [CP-Algorithms — Maximum flow - Dinic's algorithm](https://cp-algorithms.com/graph/dinic.html)
- [Cormen et al. (2022) — Introduction to Algorithms (CLRS, 4th Ed.), Ch. 24 Maximum Flow](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
