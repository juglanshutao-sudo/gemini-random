# V0–V3 迭代与独立对抗评审记录 — P03 (mst-kruskal-vs-prim-heap-vs-boruvka-vs-prim-dense-graph-bench--g40a--p03)

## 1. 参照项目调研与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/grantjenks/python-sortedcontainers

- **差距定位**: 在保持纯 Python / 标准 Web 零构建开销的前提下，补齐了参照生态中常见的边界输入防护、单线程可复现计时或离线配置规则覆盖。

## 2. 独立对抗评审记录
- **评审角色**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **发现与整改**: R1 指出 Boruvka 缺少按秩合并与边压缩及高密度边数偏移；R2 查出 Prim-Dense 1e18 哨兵导致大权值静默归零、n=0 崩溃及非连通图行为分裂；R3 指出 Panel D Kruskal/Prim-Heap 标签碰撞。V2 全部修复并通过 4 项单元测试与视觉复验。

## 3. V2 复验与视觉核查结论
- **单元测试**: 100% 通过 (`PYTHONPATH=.:src python3 -m unittest discover -s tests -v`)
- **视觉/静态核查**: `passed_real_png_visual_inspection`
- **最终状态**: `V3` (`completed_local_pending_remote_push`)
