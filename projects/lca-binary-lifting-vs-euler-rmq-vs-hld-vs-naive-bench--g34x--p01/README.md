# 最近公共祖先 (LCA) 四引擎基准台 (Binary Lifting vs Euler-Tour RMQ vs HLD vs Naive)

- **批次与槽位**：`20261231-g34x` / `P01`
- **分类**：`F`（探索研发）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/run_benchmark.py`

## 项目概述
在 4 种树拓扑（Random、Balanced、Skewed 85% 链、Caterpillar）与 N=500..10,000（5 种子×4,000 查询）下，定量对比 Binary Lifting、Euler-Tour Sparse-Table RMQ、Heavy-Light Decomposition (HLD) 与 Naive Parent Walk 的查询延迟、GC 隔离预处理耗时与独立峰值内存。

## 核心机制与 V2 整改亮点
V2 修复 generate_tree(1, 'caterpillar') 越界缺陷，分离 tracemalloc 峰值内存测量通道与 GC 隔离计时通道，采用中位数±IQR 统计与共享顶部图例重绘 4 面板对比图。

> **实测结论**：N=10,000 Caterpillar 树上 HLD 达 0.198 µs/query（比 Naive 34.221 µs 快 172×，比 Euler-Tour RMQ 0.476 µs 快 2.4× 且内存仅为后者的 1/3.9）；Skewed 树上 Euler-Tour RMQ 达 0.299 µs/query 领先。

## 基准对比图
![Benchmark](assets/benchmark.png)

## 参考项目与差距分析
- https://github.com/networkx/networkx
- https://github.com/maxibor/sam2lca
- https://github.com/topics/lowest-common-ancestor?o=asc&s=forks

**差距分析**：NetworkX 侧重通用图算法接口而非多结构 LCA 延迟/内存对照；sam2lca 面向生物信息学分类树；开源 LCA 仓库多为单算法模板。本项目在统一单线程基准框架下量化 4 种经典 LCA 索引在极端拓扑下的时空权衡。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
