# 全源最短路径 (APSP) 扩展基准台 (Floyd-Warshall vs Johnson vs Repeated Dijkstra vs SciPy)

- **槽位 / 批次**: `P03` / `20261230-g18x`
- **分类**: `G` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在稀疏正权图、稠密正权图与含负权一般稀疏图（N=20..120, 5 种子）上，实测对比 Floyd-Warshall、Johnson 重加权、Repeated Dijkstra 与 C 编译级 SciPy csgraph 的单线程墙钟耗时、实测交叉点与 95% t-CI 幂律扩展指数。

## 核心机制

严格区分正权图与含负权图（负权工况合法排除 Repeated Dijkstra 并显式标注）；以 SciPy csgraph 给出工程基线，并与手写算法做全矩阵距离一致对拍。

## V2–V3 实测结果与验收结论

单线程 5 种子（N=120）实测：sparse_pos 下 SciPy csgraph (J)（1.85 ms, α=1.671±0.329）< Repeated Dijkstra（4.47 ms, α=2.000±0.064）< Johnson（5.28 ms, α=1.967±0.035）≪ Floyd-Warshall（26.79 ms, α=2.742±0.258）；dense_pos 下差距显著收窄但 Floyd-Warshall（58.95 ms, α=2.946±0.012, R²=1.0）仍慢于 Repeated Dijkstra（29.50 ms）与 Johnson（32.22 ms）；sparse_neg_general 下 Johnson（7.28 ms, α=1.969）领先 Floyd-Warshall（34.47 ms, α=2.786）约 4.7×。

## V2 独立对抗评审整改摘要

- 补齐 SciPy csgraph C 级对照与 95% t-CI 幂律拟合，验证理论 O(V³) 与 O(V² log V + VE) 斜率差异。
- 在含负权图工况显式禁用 Repeated Dijkstra 并在图表左下角清晰注明原因。
- 三联图完成 view_file 实图复验，曲线、置信带与标注清晰可读。

## 参考项目与文献

- https://www.semanticscholar.org/paper/Efficient-Algorithms-for-Shortest-Paths-in-Sparse-Johnson/f11912649f48fd39cbf41fad0158b28b4ec6ac36
- https://www.semanticscholar.org/paper/Algorithm-97%3A-Shortest-path-Floyd/bab268857baf555ea6d2c1f638857e28b4fd5aa5
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.dense.floyd_warshall.html
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.johnson.html
- https://cp-algorithms.com/graph/all-pair-shortest-path-floyd-warshall.html
