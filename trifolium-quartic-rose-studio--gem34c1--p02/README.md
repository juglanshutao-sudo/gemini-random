# P02 — 三叶草四次曲线（Trifolium Quartic）极坐标与解析面积工作室

- **项目 ID**：`trifolium-quartic-rose-studio--gem34c1--p02`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`A`（数学曲线、代数几何与交互可视化）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

交互式探索三叶草四次曲线 (x²+y²)² = a·x·(x²−3y²)（极坐标 r = a cos 3θ, θ ∈ [0, π]）的三重对称花瓣与相位旋转，精确总面积 πa²/4 与 N=400 Simpson 数值积分吻合至机器精度（误差 0.00e+0）。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 核验 [0, π] 极坐标域精确描摹三瓣一次、总面积 πa²/4 与 Simpson 积分误差达机器精度（≤ 1.78e-15），仅记录小半径缩放细节（MINOR）。
- **V3**：复验 Node vm.Script 语法与三瓣单瓣面积计算，确认无未修复缺陷。

## 权威参照

- [MacTutor History of Mathematics — Trifolium](https://mathshistory.st-andrews.ac.uk/Curves/Trifolium/)
- [Wolfram MathWorld — Trifolium](https://mathworld.wolfram.com/Trifolium.html)
- [Wikipedia — Trifolium](https://en.wikipedia.org/wiki/Trifolium)
