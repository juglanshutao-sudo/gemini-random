# 可回滚并查集与在线二分图冲突引擎 (`rollback-dsu-bipartite-engine--gem25f2--p16`)

- **批次**：`20261230-gem-25f2`（槽位 `P16`）
- **类别**：`D` — 核心数据结构与算法引擎
- **入口文件**：`rollback_dsu.py`
- **独立评审人数**：1 名

## 简介
基于按秩合并（无路径压缩）与历史栈的可回滚并查集（Rollback DSU），支持 O(log n) 合并与奇偶染色异或追踪、O(1) 快照与任意步回滚、连通分量计数及奇环冲突在线检测，通过 2,000 次随机操作与 BFS 暴力真值差分测试。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：V2 评审 #2 验证按秩合并、XOR 奇偶不变式、自环奇环计数与 LIFO 精确回滚全部无缺陷（PASS）。

## 参考资料
- [Disjoint-set data structure (Union by Rank & Rollback) — CP-Algorithms](https://cp-algorithms.com/data_structures/disjoint_set_union.html)
- [Dynamic Connectivity Problem (Offline Divide-and-Conquer with Rollback DSU) — CP-Algorithms](https://cp-algorithms.com/data_structures/deleting_in_log_n.html)
- [Tarjan (1975), Efficiency of a Good But Not Linear Set Union Algorithm, JACM](https://dl.acm.org/doi/10.1145/321879.321884)
