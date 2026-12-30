# DAG 拓扑排序与解耦 PERT 关键路径扩展基准台 (Kahn vs Iterative 3-Color DFS vs PERT vs graphlib)

- **批次 / 槽位**: `20261230-g17w` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

在稀疏随机 DAG、分层神经网络计算图 DAG 与深度菱形链 DAG 上（V=500..16000, 6 种子），对比 Kahn 入度队列、迭代三色 DFS、与拓扑序解耦的 PERT/CPM 正反向松弛度计算以及 Python 标准库 graphlib.TopologicalSorter 的单线程扩展性与 95% t-置信区间幂律指数。

## 核心机制

将 PERT 正反向关键路径传递与前置拓扑排序彻底解耦计时（消除双倍计入偏差），新增图边界负顶点下标校验与相对容差松弛判定，并与标准库 graphlib 做同输入对拍。

## V2–V3 实测结果与验收结论

单线程 6 种子实测（最大规模 V=16000）：三类 DAG 下 Kahn（3.95–8.25 ms, α=1.00–1.07）全程领先 Iterative 3-Color DFS（4.89–9.61 ms, α=1.02–1.04）约 15–20%，并比标准库 graphlib（26.46–38.05 ms, α=1.01–1.04）快 4.6–6.7×；解耦后的 PERT Passes Only（5.15–10.05 ms, α=1.05–1.15）与 Kahn 处于同一量级，全部算法 R² ≥ 0.995 严格符合 O(V+E) 线性扩展。

## V2 独立对抗评审整改摘要

- 将 PERT 计时从含 Kahn 排序拆分为纯正反向松弛度计算（PERT Passes Only），消除 V1 双倍计时偏差。
- 修复负顶点下标静默绕回（Python 负索引）缺陷，改用相对容差判定关键路径零松弛节点。
- 三联图统一共享对数 Y 轴、加入 O(V+E) 参考虚线并将 ±SE 升级为自由度 df=4 的 95% t-置信区间，经 view_file 实图复验。

## 参考项目与文献

- https://www.semanticscholar.org/paper/Topological-sorting-of-large-networks-Kahn/7724172425879e96bd4deee1c175ba840ebac5a6
- https://mosaicprojects.com.au/PDF/PM-History_Critical_Path_Planning_&_Scheduling_Kelley_and_Walker_1959.pdf
- https://cp-algorithms.com/graph/topological-sort.html
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.dag.topological_sort.html
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.dag.dag_longest_path.html
