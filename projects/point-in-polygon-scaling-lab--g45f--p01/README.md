# 点在多边形内判定算法跨几何拓扑基准台 (Ray Casting vs Winding Number vs BBox+Ray vs Convex Binary)

- **批次 / 槽位**：`20270101-g45f` / `P01`
- **分类**：`F`（探索研发：`True`，真实需求：`False`）
- **入口**：`src/benchmark.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

在纯 Python 单线程 CPU 时间计时下，系统评测射线法、丹·桑迪环绕数法、包围盒预过滤+射线法与凸多边形 O(log V) 二分扇区法在 V=64..4096 顶点凸多边形、星形凹多边形与 75% 远场外部查询三种工况下的中位数耗时与 IQR 分布。

## 核心机制与 V2 整改结论

V2 修复 `pip_convex_binary` 与 `_point_on_segment` 固定绝对容差 `1e-12` 在极小（1e-8）与极大（1e9）坐标尺度下失效及未校验逆时针/退化多边形的缺陷（R1 P1/P2），消除计时循环内列表分配开销并记录 `bbox_build_us` 与 `bbox_reject_rate`（R2 P0/P1）；实测 V=4096 凸近场下 Convex Binary 仅 2.429 µs（IQR 0.003），较 Ray Casting（816.309 µs）快 336.1×；远场 75% 外部查询下 BBox+Ray 降至 207.465 µs（快 3.89×），Convex Binary 达 1.776 µs（快 454.2×）。

## V2 基准实验图表

![Benchmark](assets/benchmark.png)

## 真实参照项目与差距分析

- https://github.com/shapely/shapely
- https://github.com/CGAL/cgal
- https://github.com/libgeos/geos

**差距分析**：Shapely/GEOS 与 CGAL 提供生产级空间索引（STRtree/R-tree）与精确鲁棒几何谓词（Shewchuk 自适应浮点），本项目聚焦纯 Python 零依赖教学与算法尺度对比，显式量化了 BBox 摊销收益与 O(log V) 凸扇区二分在非凸星形拓扑上的失效边界。

## 独立对抗评审与验收

- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **评审与整改摘要**：R1 指出绝对容差 1e-12 随尺度失效及未校验 CCW/退化多边形；R2 指出预计算 BBox 未报告构建开销与拒绝率且循环内有列表分配；R3 指出图例未使用 LaTeX 与总标题缺 CPU Median & IQR 标注。V2 全部整改并完成 PNG 真实视觉复验。
- **视觉验证状态**：`passed_real_png_visual_inspection`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
