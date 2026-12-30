# 连字符四次曲线（Ampersand Curve）隐式代数几何工作室

- **项目编号**：`ampersand-quartic-curve-studio--gem44p5--p01`（Batch `20261231-gem-44p5` / `P01`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

基于隐式四次方程 (y²-x²)(x-1)(2x-3) - 4(x²+y²-2x)² = 0（含可调变形参数 k）的等比 Marching Squares 等值线交互工作室，内置鞍点渐近判定与奇点坐标标注。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #1 建议实现等比视口映射消除 k=1.0 裁切、在 lerpEdge 中加入除零防护，并为 Marching Squares 歧义鞍点单元格补充中点渐近判定器（Node vm 校验通过）。

## 权威参考（≥3）

- [Wolfram MathWorld: Ampersand Curve](https://mathworld.wolfram.com/AmpersandCurve.html)
- [J. D. Lawrence, A Catalog of Special Plane Curves (Dover, 1972)](https://mathshistory.st-andrews.ac.uk/Curves/)
- [W. E. Lorensen & H. E. Cline, Marching Cubes (SIGGRAPH 1987)](https://dl.acm.org/doi/10.1145/37401.37422)
