# Teardrop Curve 水滴参数代数曲线交互几何工作室

- **项目编号**：`teardrop-parametric-curve-studio--gem47s8--p01`（Batch `20261231-gem-47s8` · P01）
- **类别**：A — 交互式代数曲线与混沌动力系统工作室
- **入口文件**：`index.html`
- **独立评审**：1 名独立子智能体只读评审（V2 → V3 闭环修复）

## 项目简介

渲染水滴参数曲线 x(t)=a cos(t), y(t)=a sin(t) sin^m(t/2)，支持缩放 a、尖点指数 m 与沿线切线/曲率探针，内置 Green 定理数值面积积分。

## V3 迭代与评审修复

独立评审 PASS：Green 面积积分误差 5e-5~1.5e-4，尖点奇异性边界保护完善，JS 语法与交互校验全部通过。

## 权威参照

- [Wolfram MathWorld: Teardrop Curve](https://mathworld.wolfram.com/TeardropCurve.html)
- [2D Curves: Teardrop Curve](https://2dcurves.com/quartic/quarticte.html)
- [Wikipedia: Teardrop curve](https://en.wikipedia.org/wiki/Teardrop_curve)
