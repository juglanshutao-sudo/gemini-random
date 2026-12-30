# 最小生成树算法跨稀疏/稠密图基准台 (Kruskal vs Prim vs Boruvka)

- **批次 / 槽位**: `20261230-g13s` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

对比并查集路径压缩 Kruskal、二叉堆稀疏 Prim、无堆数组稠密 Prim 与多轮组件并行缩并 Borůvka 四类 MST 算法，在稀疏随机图（平均度 8）与稠密完全图上实测原生表示耗时、端到端构图耗时与双对数渐近斜率。

## 核心机制

支持空图（n=0）与非连通图最小生成森林（MSF）严格一致性校验；采用随机打乱执行顺序（6 seeds）消除缓存预热偏差，并同时记录原生结构耗时与从边列表出发的端到端（e2e）耗时及 OLS log-log 经验复杂度指数 α。

## V2–V3 实测结果与验收结论

6 种子乱序实测：稀疏图（avg_deg=8, N=2000, E=8000）中 Kruskal 最快（3.278ms, α=1.157, R²=0.9997），优于 PrimHeap（原生 4.968ms / e2e 6.677ms, α=1.321）与 Borůvka（12.813ms, α=1.186）；稠密完全图（N=340, E=57,630）中原生邻接矩阵 PrimDense 最快（8.621ms, α=1.968, R²=0.9988）超越 Kruskal（12.323ms, α=2.173）、PrimHeap（20.069ms, α=2.441）与 Borůvka（56.114ms, α=2.199），但若计入从边列表构建 O(V²) 矩阵的端到端开销，PrimDense_e2e 增至 21.916ms 反而慢于 Kruskal。

## V2 独立对抗评审整改摘要

- 修复所有 4 种 MST 算法在 n==0 空图与非连通图上的边界处理，确保输出完全一致的最小生成森林（MSF）总权重。
- 补充原生表示耗时与从边列表出发的端到端（e2e）双口径对比，以及 OLS 双对数经验斜率 α 与 R² 拟合。
- 视觉复验修复 Panel 2 对数横轴次刻度 2x10^2 与主刻度 220 的重叠问题，重跑并经 view_file 二次视觉核验通过。

## 参考项目与文献

- http://www.cs.yale.edu/homes/lans/readings/routing/kruskal-1956.pdf
- https://www.semanticscholar.org/paper/Shortest-connection-networks-and-some-Prim/db805efb78d46588b5b45f1fd6487ece13e59e38
- https://www.cmat.edu.uy/~marclan/TAG/Sellanes/boruvka.pdf
- https://cp-algorithms.com/graph/mst_kruskal.html
- https://cp-algorithms.com/graph/mst_prim.html
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.tree.mst.minimum_spanning_tree.html
- https://www.boost.org/doc/libs/latest/libs/graph/doc/html/graph/algorithms/spanning_trees/kruskal_min_spanning_tree.html
