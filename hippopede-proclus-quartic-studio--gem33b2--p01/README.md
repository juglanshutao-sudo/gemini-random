# P01 — 普罗克洛斯河马曲线（Hippopede of Proclus）四次代数曲线与解析面积工作室

- **项目 ID**：`hippopede-proclus-quartic-studio--gem33b2--p01`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`A`（数学曲线、代数几何与交互可视化）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

交互式探索普罗克洛斯河马四次曲线 (x²+y²)² = 4b(ax² + (a-b)y²)（极坐标 r² = 4b(a - b sin²θ)）在单圈、双叶（双纽线特例 a=2b）与退化环面截线形态下的解析几何性质，实时对比精确面积公式 2πb(2a-b) 与 Simpson 数值积分（误差 1.07e-14）。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 核验极坐标方程、精确面积公式 2πb(2a-b) 与 N=400 Simpson 数值积分（误差 1.07e-14）及 Node vm.Script 语法均无缺陷，评定通过。
- **V3**：保留完整数值精度与双叶/单圈临界参数切换，复验 Node vm.Script 语法与解析-数值积分一致性通过。

## 权威参照

- [MacTutor History of Mathematics — Hippopede](https://mathshistory.st-andrews.ac.uk/Curves/Hippopede/)
- [Wolfram MathWorld — Hippopede](https://mathworld.wolfram.com/Hippopede.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover](https://store.doverpublications.com/products/9780486602882)
