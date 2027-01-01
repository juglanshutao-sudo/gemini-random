# Trisectrix of Longchamps 三角三等分三次曲线与三渐近线交互工作室

- **批次编号**：`20270102-gem-102z8`（`P01` / `gem102z8`）
- **项目目录**：`trisectrix-longchamps-cubic-studio--gem102z8--p01`
- **分类**：`A` — 视觉艺术与物理数学仿真
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

基于极坐标方程 r = a / cos(3θ)（等价隐式三次曲线 x³ − 3xy² − a(x² + y²) = 0）的交互式几何工作室，实时绘制 3 支曲线、精确三渐近线 x cos φ + y sin φ = −a/3（φ ∈ {0, ±2π/3}）、三等分角几何验证器及解析-数值曲率对校（|Δκ| ≤ 1.289×10⁻⁶）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-A）补充渲染三条精确理论渐近线 x cos φ + y sin φ = −a/3（φ = 0, ±2π/3），并与三支曲线极点发散行为同屏对照。

## 运行与复验方式

```bash
在浏览器打开 index.html，调节参数 a 与角 θ 观察解析曲率与数值差分曲率残差 |Δκ| ≤ 1.289e-6 及三渐近线贴合度。
```

## 权威参照（References）

- [MathCurve — Trisectrix of Longchamps (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/trisectricedelongchamps/trisectricedelongchamps.shtml)
- [MacTutor History of Mathematics — Trisectrix of Longchamps](https://mathshistory.st-andrews.ac.uk/Curves/TrisectrixLongchamps/)
- [Lawrence, J. D. (1972): A Catalog of Special Plane Curves (Dover)](https://store.doverpublications.com/products/9780486602882)
