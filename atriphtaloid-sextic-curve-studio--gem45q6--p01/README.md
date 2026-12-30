# Atriphtaloid 六次代数曲线交互几何工作室

- **项目编号**：`atriphtaloid-sextic-curve-studio--gem45q6--p01`（Batch `20261231-gem-45q6` / `P01`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

基于精确六次代数方程 x⁴(x²+y²) − (ax²−b)² = 0 的交互式几何工作室，支持参数 a、b 调节、二分法精确求解并标注实轴截距、x=0 渐近线标识与隐式残差自检。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #1 意见引入受控视口上限消除 x=0 渐近线长尾导致的中央环压缩、实现二分法精确 x 轴截距标记，并补充 x=0 渐近线虚线标注（Node vm 校验通过）。

## 权威参考（≥3）

- [Wolfram MathWorld: Atriphtaloid](https://mathworld.wolfram.com/Atriphtaloid.html)
- [J. D. Lawrence, A Catalog of Special Plane Curves (Dover, 1972)](https://mathshistory.st-andrews.ac.uk/Curves/)
- [Mathcurve: Atriphtaloïde (Six-Degree Plane Curve)](https://mathcurve.com/courbes2d.gb/atriphtaloide/atriphtaloide.shtml)
