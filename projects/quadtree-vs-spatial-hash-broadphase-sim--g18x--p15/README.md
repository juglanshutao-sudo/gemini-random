# 2D 碰撞检测宽相加速对比模拟器 (Quadtree vs Spatial Hash vs Brute Force)

- **槽位 / 批次**: `P15` / `20261230-g18x`
- **分类**: `G` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/broadphase.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

对比暴力双循环、四叉树（Quadtree）与均匀网格空间哈希（Spatial Hash）在均匀与聚集粒子分布下的候选对召回率、精确率与查询开销。

## 核心机制

统一以归一化 AABB 相交检测作为真值对拍基准，确保 Quadtree 与 Spatial Hash 输出与暴力法完全一致的碰撞对集合（100% 召回）。

## V2–V3 实测结果与验收结论

V2 单元测试全通，验证 Quadtree 与 Spatial Hash 与暴力法输出集合 100% 精确一致，并覆盖越界与重叠极端用例。

## V2 独立对抗评审整改摘要

- 修复跨单元格大物体在空间哈希中的边界漏检与重复对去重逻辑。
- 加固 Quadtree 最大深度与负 cell_size 参数校验。

## 参考项目与文献

- https://matthias-research.github.io/pages/publications/tetraederCollision.pdf
- http://www.r-5.org/files/books/computers/algo-list/realtime-3d/Christer_Ericson-Real-Time_Collision_Detection-EN.pdf
- https://en.wikipedia.org/wiki/Quadtree
- https://en.wikipedia.org/wiki/Sweep_and_prune
