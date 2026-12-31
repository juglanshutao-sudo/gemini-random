# P01 · Talbot's Curve 塔尔博特负垂足曲线交互工作室

- **项目 ID**：`talbot-curve-evolute-studio--gem71t5--p01`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：A · 数学几何可视化、动力系统与混沌实验室
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

椭圆负垂足曲线（Talbot's Curve）交互几何实验室，支持半轴 (a,b) 实时调节、e > 1/√2 四尖点与自交临界演化、解析曲率 κ 与 Green 数值有向面积对照（相对误差 ≤ 1.69e-14，一/二阶解析导数误差 ≤ 3.76e-9）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：指出固定缩放 sc=78 在极端参数 (2.6, 0.6) 下 y 轴最大幅度 3.76 超出画布、b 被夹紧至 a-0.05 时未回写滑块 DOM 值，且面板宜注明自交环路导致有向面积可为负。
- **V3**：改为基于曲线包围盒的自适应缩放 sc，夹紧 b 时同步更新 sb.value 并在指标面板标注有向面积含负定向自交环；Node VM 回归验证通过。

## 权威参照

- [MathWorld — Talbot's Curve (Negative Pedal of an Ellipse)](https://mathworld.wolfram.com/TalbotsCurve.html)
- [MacTutor History of Mathematics — Talbot's Curve](https://mathshistory.st-andrews.ac.uk/Curves/Talbots/)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://store.doverpublications.com/products/9780486602882)
