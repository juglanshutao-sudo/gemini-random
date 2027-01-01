# Scarabée 圣甲虫六次极坐标代数曲线交互工作室

- **项目 ID**：`scarabee-sextic-polar-curve-studio--gem104b1--p01`
- **批次 / 槽位**：`20270102-gem-104b1` / `P01`
- **分类**：A · 交互几何与数学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

交互式 Scarabée 六次极坐标曲线工作室，实时计算解析极曲率 κ、极面积解析值 π(a²+b²)/2 与 Simpson 数值积分误差及隐式六次方程残差；V3 修复极端参数 (a=2.2, b=2.6) 动态自适应画布缩放，确保全范围无裁切渲染。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 A（MINOR_FIX）：指出固定 scale=72 在 a=2.2, b=2.6 时 max|x|=4.80 超出画布半宽产生水平裁切。
- **V3 修复与复验**：改为动态缩放 scale = Math.min(72, 0.44 * Math.min(W, H) / (a + b))，Node 验证 (2.2, 2.6) 下 scale=47.67、maxPx=228.8 < 330，零裁切。

## 权威参照（≥3）

- [MathCurve — Scarabée (Scarab Sextic Curve)](https://mathcurve.com/courbes2d.gb/scarabee/scarabee.shtml)
- [Wolfram MathWorld — Scarabaeus Curve](https://mathworld.wolfram.com/Scarabaeus.html)
- [MacTutor History of Mathematics — Famous Curves Index](https://mathshistory.st-andrews.ac.uk/Curves/)
