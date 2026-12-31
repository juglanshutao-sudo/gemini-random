# 最小生成树四算法标度基准台 (Kruskal vs Prim-Heap vs Boruvka vs Prim-Dense)

- **批次 / 槽位**: `20270101-g40a` / `P03`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **入口**: `src/benchmark.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
在单线程、5 种子×稀疏图（E≈3V, V∈[100,800]）与稠密度扫描（V=220, density∈[0.03,0.85]）下，系统对比 Kruskal（按秩合并并查集）、Prim 二叉堆、Boruvka 与稠密 O(V^2) Prim 的运行延迟与 MST 权值一致性。

## 核心机制与 V2 关键指标
V2 修复 Prim-Dense 的 1e18 哨兵溢出错算（改用 math.inf）与空图 IndexError，统一四算法对非连通图抛出 ValueError，为 Boruvka 补齐按秩合并与跨分量活跃边压缩，修正高密度图无放回精确采样；实测稀疏 V=800 下 Kruskal 最快 0.6036 ms（Prim-Heap 0.798 ms，Boruvka 1.68 ms，Prim-Dense 11.33 ms），稠密 V=220/d=0.85 下 Prim-Dense 反超至最快 2.678 ms（Kruskal 2.989 ms，Prim-Heap 5.427 ms，Boruvka 14.72 ms）。

## 基准测试图表
![Benchmark](assets/benchmark.png)

## 真实参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/grantjenks/python-sortedcontainers

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **整改结论**: R1 指出 Boruvka 缺少按秩合并与边压缩及高密度边数偏移；R2 查出 Prim-Dense 1e18 哨兵导致大权值静默归零、n=0 崩溃及非连通图行为分裂；R3 指出 Panel D Kruskal/Prim-Heap 标签碰撞。V2 全部修复并通过 4 项单元测试与视觉复验。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
