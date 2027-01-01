# Binned SAH BVH（前向遍历）vs 中位数 BVH 与均匀网格 2D 光线求交探索实验

- **项目编号**：`bvh-sah-vs-median-uniform-grid-ray2d-lab--gem88k3--p12`
- **所属批次**：`20270101-gem-88k3` (`P12`)
- **类别**：D — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审：3 名）

## 项目摘要

12 种子 2D AABB 光线求交对照实验（n=320, 250 光线/种子, df=11, t_crit=2.201，100% 命中精度）：引入前向有序 BVH 遍历后，Binned SAH 在聚簇场景（SAH 9.91 vs Median 15.17 次/光线，-34.70%, t=18.283）与均匀场景（16.14 vs 17.18，-6.06%, t=14.110）均显著优于中位数 BVH；但在有界 [0,1]² 2D 场景中 16×16 均匀网格 DDA 仅需 7.65 / 6.83 次测试（t=-7.976 / -75.766）。官方结论：有条件成立。

## 探索实验与官方结论

- **官方结论标签**：`有条件成立`
- **独立评审数**：3 名
- **结果文件**：`results.json`、`benchmark_plot.png`

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：根据 3 名独立评审意见完成 V3 实质升级：为 trace_bvh 实现前向有序子节点遍历与距离剪枝（聚簇 SAH 测试数由 14.13 降至 9.91、均匀由 25.71 降至 16.14），收紧结论判定逻辑并在 results.json 显式标注 2D 有界场景边界，重跑 12 种子并视觉复验图表。

## 权威参考（≥3）

- [Wald, I. (2007) — On Fast Construction of SAH-Based Bounding Volume Hierarchies, IEEE Symposium on Interactive Ray Tracing](https://doi.org/10.1109/RT.2007.4342588)
- [Pharr, M., Jakob, W., & Humphreys, G. (2023) — Physically Based Rendering (4th Ed., Chapter 7: Primitives and Intersection Acceleration)](https://www.pbr-book.org/4ed/Primitives_and_Intersection_Acceleration/Bounding_Volume_Hierarchies)
- [Amanatides, J. & Woo, A. (1987) — A Fast Voxel Traversal Algorithm for Ray Tracing, Eurographics '87](https://www.cse.yorku.ca/~amana/research/grid.pdf)
