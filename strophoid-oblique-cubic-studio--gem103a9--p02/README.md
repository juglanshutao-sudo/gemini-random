# Oblique Strophoid 斜环索线三次曲线交互工作室

- **项目编号**：`strophoid-oblique-cubic-studio--gem103a9--p02`
- **所属批次**：`20270102-gem-103a9`（槽位 `P02`）
- **分类**：A（视觉艺术与物理数学仿真）
- **入口文件**：`index.html`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1

## 项目简介

基于极坐标方程 r(θ) = a·sin(α − 2θ) / sin(α − θ) 及其隐式三次方程 (x·sin α − y·cos α)(x² + y²) = a·sin α·(x² − y²) − 2a·cos α·xy 的斜环索线交互工作室，同屏绘制斜渐近线 x·sin α − y·cos α = −a·sin α、Simpson 闭环面积数值积分及正环索线（α=90°）解析面积 a²(2 − π/2) 对校。

## V3 评审修复与复验

依据独立评审（Reviewer-A，MINOR）在画布上补绘精确斜渐近线（橙色虚线 x·sin α − y·cos α = −a·sin α），并在 α=90° 时实时比对 Simpson 闭环数值面积与解析闭式 a²(2 − π/2) 误差，通过 node --check 复验。

## 权威参照（≥3）

- [MathCurve — Oblique Strophoid (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/strophoid/strophoid.shtml)
- [MacTutor History of Mathematics — Strophoid](https://mathshistory.st-andrews.ac.uk/Curves/Strophoid/)
- [Wolfram MathWorld — Strophoid](https://mathworld.wolfram.com/Strophoid.html)
