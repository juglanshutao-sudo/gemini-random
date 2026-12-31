# Pursuit Curve (正 n 边形追逐曲线 / Mice Problem) 轨迹实验室

- **项目 ID**：`pursuit-curve-mice-trajectory-studio--gem73v7--p02`
- **批次 / 槽位**：`20261231-gem-73v7` / `P02`
- **分类**：A · 交互几何、混沌动力学与可视化实验室
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介与实测结果

正 n 边形对称追逐曲线（Mice Problem）RK4 数值积分可视化实验室，实时绘制对数螺线追逐轨迹，并与理论解析追逐路程 R/sin(π/n) 对照（相对误差 1.16e-4 至 3.45e-4）。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS（通过）：核验 RK4 轨迹长度与解析解 R/sin(π/n) 在多边形顶点数 n 下相对误差 1.16e-4..3.45e-4，收束判定稳定。
- **V3**：保留 V1 稳定核心，补充完整项目元数据、README 与全库目录归档。

## 权威参照（≥ 3 项）

- [Wolfram MathWorld — Mice Problem (Pursuit Curve)](https://mathworld.wolfram.com/MiceProblem.html)
- [Nahin, P. J. (2007) — Chases and Escapes: The Mathematics of Pursuit and Evasion](https://press.princeton.edu/books/paperback/9780691155012/chases-and-escapes)
- [Wikipedia — Pursuit curve](https://en.wikipedia.org/wiki/Pursuit_curve)
