# Hierholzer O(V+E) 欧拉回路/通路求解与验证引擎

- **项目编号**：`hierholzer-eulerian-circuit-path-engine--gem42m9--p16`（批次 `20261231-gem-42m9` / 槽位 `P16`）
- **分类**：`E` — 经典算法引擎与严格自测套件
- **入口文件**：`hierholzer_euler.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目简介

线性时间 O(V+E) 有向/无向多重图（含自环与孤立点）欧拉回路/半欧拉通路求解器，内置 100 次随机种植图验证与 m=20,000 压力测试。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：Reviewer #2 独立审计 PASS，并按建议规范化空边集 verify_walk([], [], True) 返回 True。

## 权威参考资料

- [Hierholzer, C. (1873) — Ueber die Möglichkeit, einen Linienzug ohne Wiederholung und ohne Unterbrechung zu umfahren, Math. Ann.](https://link.springer.com/article/10.1007/BF01442866)
- [CP-Algorithms — Finding the Eulerian Path in O(M)](https://cp-algorithms.com/graph/euler_path.html)
- [CLRS — Introduction to Algorithms (Graph Traversals)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
