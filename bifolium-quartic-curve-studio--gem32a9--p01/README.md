# 双叶四次曲线（Bifolium Quartic Curve）极坐标与解析面积工作室

- **项目编号**：`bifolium-quartic-curve-studio--gem32a9--p01`
- **所属批次**：`20261230-gem-32a9`（槽位 `P01`）
- **类别**：`A` — 交互式数学几何与物理视觉实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

基于 (x^2+y^2)^2 = a*x^2*y 与极坐标 r(θ)=a*sin(θ)*cos^2(θ) 的双叶四次曲线交互工作室，实时对比精确解析面积 πa^2/32 与 Simpson 数值积分（误差 < 1e-10）并标注最大叶径 r_max=2a/(3√3)。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #1 核验隐式/极坐标方程、解析面积 πa^2/32（a=3.0 误差 8.88e-16）与最大叶径公式均精确无误，DOM 更新安全，裁定 APPROVE。
- **V3 修复复验**：保持验证通过的核心实现，复验 Node vm.Script 语法与数值精度。

## 权威参照

- [Wolfram MathWorld — Bifolium](https://mathworld.wolfram.com/Bifolium.html)
- [MacTutor History of Mathematics — Bifolium](https://mathshistory.st-andrews.ac.uk/Curves/Bifolium/)
- [2D Curves — Bifolium (Jan Wassenaar)](https://2dcurves.com/quartic/quarticbf.html)
