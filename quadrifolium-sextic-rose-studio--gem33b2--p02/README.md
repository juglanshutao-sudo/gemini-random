# P02 — 四叶玫瑰六次曲线（Quadrifolium Sextic Rose）曲率与精确面积工作室

- **项目 ID**：`quadrifolium-sextic-rose-studio--gem33b2--p02`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`A`（数学曲线、代数几何与交互可视化）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

交互式构建四叶玫瑰六次曲线 (x²+y²)³ = 4a²x²y²（r = a sin 2θ），可视化四象限花瓣曲率分布、切向量场与解析面积 πa²/2，实时以 N=400 Simpson 数值积分核对（误差 3.55e-15）。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 核验六次隐式/极坐标等价性、精确面积 πa²/2 与 Simpson 积分误差（3.55e-15）及语法，评定通过。
- **V3**：复验 Node vm.Script 语法与四瓣曲率极值标注，确认无未修复缺陷。

## 权威参照

- [MacTutor History of Mathematics — Quadrifolium](https://mathshistory.st-andrews.ac.uk/Curves/Quadrifolium/)
- [Wolfram MathWorld — Quadrifolium](https://mathworld.wolfram.com/Quadrifolium.html)
- [Wikipedia — Quadrifolium](https://en.wikipedia.org/wiki/Quadrifolium)
