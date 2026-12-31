# Cranioid 颅形极坐标曲线交互工作室

- **项目编号**: `cranioid-polar-curve-studio--gem79b4--p02`
- **所属批次**: `20270101-gem-79b4` (`P02`, 类别 `A`)
- **探索研发**: 否 | **真实需求证据**: 否 | **独立评审数**: 1

## 项目简介
极坐标颅形曲线 r(θ)=a·sin(θ)+b·√(1−p·cos²θ)+c·√(1−q·cos²θ) 交互工作室，支持 5 参数实时调节、Simpson vs 周期梯形面积双校验及负径向内环交叉监测。

## 验证与运行方式
- 入口文件: `index.html`
- 验证命令: `Node.js VM 校验 Simpson 与周期梯形面积相对误差 < 1e-10 及 min(r) 负径向检测`

## V2 独立评审与 V3 修复复验
Reviewer-A 审阅结论 PASS_WITH_FIX → V3 已新增 min(r) 负径向内环交叉预警指标并复验通过。

## 权威参照
- [MathWorld — Cranioid](https://mathworld.wolfram.com/Cranioid.html)
- [2dcurves — Cranioid Polar Curve](https://2dcurves.com/higher/higherc.html)
- [Mathcurve — Cranioid (Cranoïde)](https://mathcurve.com/courbes2d.gb/cranioid/cranioid.shtml)
