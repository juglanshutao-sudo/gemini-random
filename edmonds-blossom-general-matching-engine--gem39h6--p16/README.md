# Edmonds Blossom 一般图最大基数匹配引擎

- **批次 / 槽位**：`20261231-gem-39h6` / `P16`
- **类别**：E（经典图论与组合优化算法引擎）
- **入口文件**：`edmonds_blossom.py`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

纯 Python O(V³) 一般图最大基数匹配引擎，完整实现 LCA 最近公共祖先检索、奇环缩花（Blossom Contraction）与交错森林增广，经奇环 C5/C7/C9、Petersen 图（|M|=5）、50 组随机一般图精确状压 DP 谕示机与 n=100 压力测试全量通过。

## V3 评审修复与复验

V2 独立评审追加 200/200 随机图精确谕示机与边界图全通过，指出缺少顶点越界校验（MINOR）；V3 已在构图阶段加入严格 0<=u,v<n 校验并复验通过。

## 权威参照

- [Edmonds, J. (1965) — Paths, Trees, and Flowers, Canadian Journal of Mathematics 17](https://www.cambridge.org/core/journals/canadian-journal-of-mathematics/article/paths-trees-and-flowers/08B492B72322C4130AE800C0610E0E21)
- [CP-Algorithms — Blossom Algorithm for Maximum Matching in General Graphs](https://cp-algorithms.com/graph/matching_blossom.html)
- [Wikipedia — Blossom algorithm](https://en.wikipedia.org/wiki/Blossom_algorithm)
