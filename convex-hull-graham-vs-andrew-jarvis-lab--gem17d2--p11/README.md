# 探索研发：二维凸包 Andrew vs Graham vs Jarvis vs Quickhull 方向测试基准实验室

- **项目 ID**：`convex-hull-graham-vs-andrew-jarvis-lab--gem17d2--p11`
- **批次**：`20261230-gem-17d2`（槽位 `P11`）
- **类别**：`E` — 探索性算法与基准研究
- **入口文件**：`convex_hull_lab.py`
- **独立评审数**：3 名
- **官方实验结论**：`部分成立`

## 项目简介

12 种子可复现实验对比 Andrew 单调链、Graham 扫描、Jarvis 卷包裹与 Quickhull 在均匀圆盘（N=1200）及全圆周最坏分布（N=400, h=N）上的叉积方向测试开销。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：3 名独立评审完成复核：实测 H1 Jarvis/Andrew=8.72×（≥4.0× 通过）但 Quickhull/Andrew=132.32%（>80% 未达标）；H2 圆周 Jarvis/Andrew=133.84×（<150× 未达标）但 Andrew=2.981N（≤3.0N 通过）。评审 #2/#3 建议「部分成立」，评审 #1 从严格复合假设口径建议「已否证」；同时指出 Graham 未计 atan2 排序开销及 Quickhull 返回无序集合。
- **V3（修复复验）**：保持预注册阈值与实验结果零篡改，官方结论定为「部分成立」（4 项子判据 2 项成立、2 项否证，并在报告中完整记录评审 #1 的严格口径观点）；修复 Quickhull 顶点逆时针规范排序并复验自测。

## 真实权威参照

- [A. M. Andrew (1979) — Another Efficient Algorithm for Convex Hulls in Two Dimensions (IPL)](https://www.sciencedirect.com/science/article/abs/pii/0020019079900723)
- [R. L. Graham (1972) — An Efficient Algorithm for Determining the Convex Hull of a Finite Planar Set (IPL)](https://www.sciencedirect.com/science/article/abs/pii/0020019072900452)
- [R. A. Jarvis (1973) — On the Identification of the Convex Hull of a Finite Set of Points in the Plane (IPL)](https://www.sciencedirect.com/science/article/abs/pii/0020019073900203)
