# Apollonian Gasket & Complex Descartes Circle Packing Studio

- **项目编号**：`apollonian-gasket-circle-studio--gem15b4--p01`（批次 `20261230-gem-15b4` / 槽位 `P01`）
- **分类**：A · 生成艺术与视觉实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介
Interactive HTML5 Canvas Apollonian gasket generator using the Complex Descartes Circle Theorem across 4 verified integral curvature presets (Symmetric (-1,2,2,3), Pappus (-6,11,14,15), Asymmetric (-2,3,6,7), Integral (-3,5,8,8)) with dual-root tangency selection, live tangency residual and Descartes invariant |(Σk)² − 2Σk²| readouts.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Fixed initial Descartes tangency root selection via tangencyResidual, derived dual seed circle c4 via otherCircle, replaced non-integral ring preset with true integral quadruple (-3, 5, 8, 8), removed raw LaTeX, and added live Seed Tangency Err & Descartes invariant readouts (4/4 presets verified < 1e-6).

## 权威参考
- [Lagarias, J. C., Mallows, C. L. & Wilks, A. R. (2002) Beyond the Descartes Circle Theorem — Amer. Math. Monthly](https://arxiv.org/abs/math/0101066)
- [Graham, R. L. et al. (2003) Apollonian Circle Packings: Number Theory — J. Number Theory](https://doi.org/10.1016/S0022-314X(03)00015-5)
- [Wikipedia — Apollonian Gasket & Descartes' Theorem](https://en.wikipedia.org/wiki/Apollonian_gasket)
