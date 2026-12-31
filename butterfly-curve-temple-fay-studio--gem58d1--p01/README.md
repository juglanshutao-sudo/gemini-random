# Temple H. Fay 蝴蝶超越极坐标曲线交互工作室

- **项目 ID**：`butterfly-curve-temple-fay-studio--gem58d1--p01`
- **所属批次**：`20261231-gem-58d1`（槽位 `P01`）
- **分类**：A · 交互式数学曲线与低维混沌动力系统工作室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

纯前端交互式超越极坐标曲线工作室，实时绘制 Temple H. Fay (1989) 蝴蝶曲线 r(θ) = e^(sin θ) − 2cos(4θ) + sin^5((2θ−π)/24)，支持尺度缩放、轨迹动画与游标探针，内置 24π 周期闭合度检验（|r(24π)−r(0)| = 2.89e-15）、数值面积（170.201333）与弧长（428.800420）实时核验。

## 实测与验收结果

- 周期闭合残差 `|r(24π) - r(0)| = 2.89e-15`；数值积分总面积 `170.201333`、总弧长 `428.800420`。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS：独立核验 24π 周期闭合误差 2.89e-15、面积 170.201333 与弧长 428.800420，公式实现与交互探针准确。
- **V3**：完成代码复检与文档归档，零阻塞缺陷，确认极坐标方程、周期闭合度与数值积分指标全通过。

## 权威参照（≥ 3 项）

- [Temple H. Fay (1989) — The Butterfly Curve, American Mathematical Monthly 96(5): 442–443](https://www.jstor.org/stable/2325155)
- [Wolfram MathWorld — Butterfly Curve](https://mathworld.wolfram.com/ButterflyCurve.html)
- [MathCurve — Courbe Papillon (Temple Fay)](https://mathcurve.com/courbes2d.gb/papillon/papillon.shtml)
