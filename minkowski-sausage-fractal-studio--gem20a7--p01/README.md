# Minkowski Sausage 二次 Koch 分形曲线与岛屿交互工作室

- **项目编号**：`minkowski-sausage-fractal-studio--gem20a7--p01`（Batch `20261230-gem-20a7` / `P01`）
- **类别**：`A` — 分形几何与交互可视化
- **入口文件**：`index.html`
- **当前状态**：`已完成`（`V3`）

## 简介

交互式 Minkowski Sausage（Type 2 Quadratic Koch）L-System 分形工作室，支持开放曲线与封闭二次 Koch 岛屿双模式、递进绘制进度控制、Hausdorff 维数 ln(8)/ln(4)=1.5 实时统计及 PNG 导出。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #1 经 Python 几何遍历核验 n=0..4 线段数（8^n 与 4×8^n）、无自交、终点 (4^n,0) 及 Hausdorff 维数 1.5000 均精确无误，Node 语法校验通过，建议导出文件名区分模式（MINOR）。
- **V3**：保留经验证的零自交 L-System 渲染引擎与最大深度 4 安全上限（16,384 段），完成元数据与目录归档。

## 参考资料

- [Wolfram MathWorld — Minkowski Sausage](https://mathworld.wolfram.com/MinkowskiSausage.html)
- [Benoit B. Mandelbrot (1982) — The Fractal Geometry of Nature](https://en.wikipedia.org/wiki/The_Fractal_Geometry_of_Nature)
- [Prusinkiewicz & Lindenmayer — The Algorithmic Beauty of Plants](http://algorithmicbotany.org/papers/#abop)
