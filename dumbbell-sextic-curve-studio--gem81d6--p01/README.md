# 哑铃六次曲线 (Dumbbell Sextic) 交互几何工作室

- **项目编号**：`dumbbell-sextic-curve-studio--gem81d6--p01`
- **所属批次**：`20270101-gem-81d6`（槽位 `P01`，类别 `A`）
- **主入口**：`index.html`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

纯前端交互式哑铃六次代数曲线 a⁴y² = x⁴(a²−x²) 几何工作室，实时计算解析面积 (π/4)a² 与 400 步 Simpson 数值积分（relErr=1.41e-16）、极值点 (±a√(2/3), ±2a/(3√3))、曲率 κ(x₀,a) 与隐式残差。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 检出 draw() 中 analyticalCurvature(x0, y0, a) 多传 3 参导致曲率失真 → V3 已修正为双参调用 analyticalCurvature(x0, a)，Node VM 回归测试与解析曲率 κ(0.5, 1.0)=0.102611 (relErr=6.90e-7) 验证通过。

## 权威参考资料

- [MathWorld — Dumbbell Curve (a⁴y² = x⁴(a²−x²))](https://mathworld.wolfram.com/DumbbellCurve.html)
- [2D Curves (Robert Ferréol) — Dumbbell Curve](https://mathcurve.com/courbes2d.gb/haltere/haltere.shtml)
- [Wikipedia — Sextic Plane Curve & Algebraic Geometry](https://en.wikipedia.org/wiki/Algebraic_curve)
