# Sinusoidal Spiral 正弦螺线极坐标曲率与单叶面积交互工作室

- **项目编号**：`sinusoidal-spiral-polar-curve-studio--gem67p1--p01`（20261231-gem-67p1 / P01）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

纯前端零依赖交互式正弦螺线（r^n = a^n cos(nθ)）极坐标可视化工作室，内置 n=1 圆、n=2 双纽线、n=1/2 心形线、n=-1 直线、n=-1/2 抛物线等经典族切换，提供解析曲率 κ 与中心差分数值曲率实时比对（误差 3.73e-8~2.55e-6）及 Simpson 单叶面积积分（与解析解误差 <=3.22e-14）。

## 实测验证指标

- 解析曲率 vs 中心差分数值曲率偏差：`3.73e-8` 至 `2.55e-6`
- Simpson 单叶面积积分误差：`4.44e-16`（`n=1`）、`3.22e-14`（`n=2`）、`4.22e-15`（`n=0.5`）

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_MINOR：复核解析曲率与 Simpson 面积（n=1/2/0.5 误差 <=3.22e-14）精确一致，建议在 exactCurvature 中补齐 |n|<1e-9 的退化圆守卫。
- **V3**：在 exactCurvature 中增加 |n|<1e-9 返回 1/a 守卫，通过 Node VM 复验（exactCurvature(0.3, 0, 2.0) === 0.5）。

## 权威参考资料

- [MathWorld — Sinusoidal Spiral (Weisstein, E. W.)](https://mathworld.wolfram.com/SinusoidalSpiral.html)
- [MacTutor History of Mathematics — Sinusoidal Spiral](https://mathshistory.st-andrews.ac.uk/Curves/Sinusoidal/)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://store.doverpublications.com/products/9780486602882)
