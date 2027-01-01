# Andrew 单调链 vs Graham 扫描 vs Jarvis 步进 vs Quickhull 二维凸包对比实验

- **项目编号**：`andrew-monotone-vs-graham-scan-jarvis-march-hull-lab--gem92p7--p13`
- **批次号**：`20270101-gem-92p7`（槽位 `P13`）
- **分类**：D — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：3

## 项目概述与实测结果

12 种子配对 t 检验（df=11）：Andrew 单调链在圆周极端分布 (N=800, h=800) 上耗时 0.46 ms 显著碾压 O(nh) 的 Jarvis March (107.98 ms, t=-13.39) 与 Quickhull (4.14 ms)，在均匀圆盘 (N=1500, h≈38) 上亦显著快于 Jarvis (1.37 ms vs 9.28 ms, t=-8.62)，但相对 Graham Scan 的加速未达统计显著（圆盘 t=-0.97、圆周 t=-1.05）；官方结论：有条件成立。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **独立评审数量**：3 名独立子智能体评审
- **实验数据与图表**：见同目录 `results.json` 与 `benchmark_plot.png`

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 3 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：3 名独立子智能体评审全部一次性 PASS（3/3 PASS）；四算法输出凸包顶点集全量一致性断言通过，图表视觉核验清晰。

## 真实权威参照

- [A. M. Andrew, Another Efficient Algorithm for Convex Hulls in Two Dimensions (IPL, 1979)](https://www.sciencedirect.com/science/article/pii/0020019079900723)
- [R. L. Graham, An Efficient Algorithm for Determining the Convex Hull of a Finite Planar Set (IPL, 1972)](https://www.sciencedirect.com/science/article/pii/0020019072900452)
- [M. de Berg et al., Computational Geometry: Algorithms and Applications (3rd ed., Springer)](https://link.springer.com/book/10.1007/978-3-540-77974-2)
