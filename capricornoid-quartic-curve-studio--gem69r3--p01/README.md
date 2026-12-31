# P01 · Capricornoid 摩羯座四次曲线极坐标面积与曲率交互工作室

- **项目 ID**：`capricornoid-quartic-curve-studio--gem69r3--p01`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1

## 简介

纯前端零依赖 Capricornoid 四次代数曲线（r = a sinθ / (b ± cosθ)，隐式 (b(x²+y²)-ay)² = x²(x²+y²)）交互工作室，支持参数 (a,b,θ) 实时调节、Simpson 数值面积积分、隐式方程残差扫描与解析极坐标曲率计算。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 FAIL：发现 polarCurvature() 中二阶导数 r''(θ) 系数误写为 2*sign*s*c（应为 sign*s*c），导致 (a=2.0, b=1.5, θ=40°, sign=-1) 处曲率偏差（2.39594 vs 精确值 1.87933）。
- **V3**：修正 polarCurvature() 中 rpp 系数为 (-s*D + sign*s*c)*D + 2*sign*s*(c*D + sign*s*s)，Node VM 交叉核验解析曲率 1.879325 与中心差分曲率 1.879325 误差降至 9.82e-9。

## 参考资料

- [MathWorld — Capricornoid (Weisstein, E. W.)](https://mathworld.wolfram.com/Capricornoid.html)
- [Mathcurve — Capricornoid / Capricornoïde (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/capricornoide/capricornoide.shtml)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://store.doverpublications.com/products/9780486602882)
