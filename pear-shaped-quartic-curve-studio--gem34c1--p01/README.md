# P01 — 梨形四次曲线（Pear-Shaped Quartic）解析面积与曲率工作室

- **项目 ID**：`pear-shaped-quartic-curve-studio--gem34c1--p01`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`A`（数学曲线、代数几何与交互可视化）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

交互式探索梨形四次曲线 b²y² = x³(a − x)（x ∈ [0, a]）的尖点、最大半高 y(3a/4) = 3√3·a²/(16b)、顶点解析曲率 κ = 2√3/b 与精确闭合面积 πa³/(8b)，实时以 N=400 Simpson 数值积分核对（误差 1.33e-15）。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 核验参数替换与精确面积 πa³/(8b) 误差 ≤ 1.33e-15，指出标题提及「曲率」但界面未计算展示曲率值（MINOR）。
- **V3**：V3 补充最大半高顶点处的精确解析曲率 κ = 2√3/b 实时显示，复验 Node vm.Script 语法通过。

## 权威参照

- [MacTutor History of Mathematics — Pear-Shaped Quartic](https://mathshistory.st-andrews.ac.uk/Curves/Pear-shaped/)
- [Wolfram MathWorld — Pear-Shaped Curve](https://mathworld.wolfram.com/Pear-ShapedCurve.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover](https://store.doverpublications.com/products/9780486602882)
