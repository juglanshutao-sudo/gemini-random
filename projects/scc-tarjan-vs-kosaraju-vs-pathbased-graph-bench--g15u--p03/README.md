# 强连通分量算法跨拓扑扩展基准台 (Iterative Tarjan vs Kosaraju vs Gabow Path-Based)

- **批次 / 槽位**: `20261230-g15u` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现纯迭代栈版 Tarjan、Kosaraju 两趟 DFS 与 Gabow 路径栈（Path-Based）三类线性时间强连通分量算法，在 ER 临界随机图、团块 DAG 与深链小 SCC 缩点 DAG 三类拓扑（V=400..12800, 6 档规模 df=4）上开展纯求解耗时双对数扩展实验。

## 核心机制

严格隔离构图与纯求解计时，每档规模 5 种子 × 5 重复乱序执行，采用规范划分一致校验、缩点 DAG 验证及小图 Floyd-Warshall 可达性预言机交叉核验。

## V2–V3 实测结果与验收结论

单线程纯求解（V=400..12800, 6 档规模 df=4, 5 种子 × 5 重复）实测：全部 3 类拓扑上三算法划分 100% 一致；V=12800 时单趟栈算法 Tarjan（ER 11.33ms / DAG-Cliques 10.45ms / Deep-Chain 7.34ms）与 Gabow（11.33ms / 10.56ms / 7.41ms）稳定领先需建反向图的两趟 Kosaraju（14.64ms / 13.46ms / 9.62ms）约 1.29–1.31x；幂律拟合斜率 α 位于 1.04–1.16（R^2=0.997–0.999），反映 Python 大图缓存失效带来的微弱超线性常数项。

## V2 独立对抗评审整改摘要

- 将规模档位从 4 档（df=2）扩展至 6 档（V=400..12800, df=4），并将单一大环拓扑改造为真实深链 4 节点 SCC 缩点 DAG。
- 图生成阶段去重并行边并剔除自环，单测新增 Floyd-Warshall 可达性预言机（25 组随机图）及空图/单点/自环/纯 DAG/完全图退化测试。
- 图表统一三面板对数 Y 轴刻度，显式标注阴影带为 IQR，并将 Gabow 改为虚线与 Tarjan 清晰区分，经 view_file 实图复验。

## 参考项目与文献

- https://epubs.siam.org/doi/10.1137/0201010
- https://www.cs.princeton.edu/courses/archive/spr03/cs423/download/path_based_dfs.pdf
- https://cp-algorithms.com/graph/strongly-connected-components.html
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.components.strongly_connected_components.html
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.components.kosaraju_strongly_connected_components.html
