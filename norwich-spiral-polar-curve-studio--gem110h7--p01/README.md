# Norwich (Sturm) 螺线等曲率半径交互实验室

- **项目 ID**: `norwich-spiral-polar-curve-studio--gem110h7--p01`
- **批次**: `20270102-gem-110h7`（槽位 `P01`，类别 `A · 数学几何与动力学可视化`）
- **入口文件**: `index.html`
- **探索研发项目**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

基于精确参数方程 r(u) = a/cos²(u)、θ(u) = tan(u) − 2u 交互式可视化 Norwich (Sturm) 螺线，实时绘制任意点处的密切圆、曲率中心 C 与极径矢量 r，并通过中心有限差分在线核验解析恒等式 ρ(u)/r(u) ≡ 1.000000（数值相对误差 < 1e-4）。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审意见，将 V1 误用的极坐标方程 r(θ)=a/cos²(θ/3) 彻底替换为精确的 Norwich/Sturm 螺线参数方程 r(u)=a/cos²(u), θ(u)=tan(u)−2u，并通过 Node VM 在 u∈[-1.1, 1.18] 多点复验 ρ(u)/r(u) ≡ 1.000000（相对误差 < 1e-4）。

## 权威参照（≥3）

- [Wikipedia: Norwich spiral (Sturm spiral)](https://en.wikipedia.org/wiki/Norwich_spiral)
- [MathCurve (Robert Ferréol): Spirale de Norwich / Sturm](https://mathcurve.com/courbes2d.gb/sturm/sturm.shtml)
- [Wolfram MathWorld: Radius of Curvature](https://mathworld.wolfram.com/RadiusofCurvature.html)
