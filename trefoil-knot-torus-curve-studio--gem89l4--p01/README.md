# 三叶结环面曲线 (Trefoil Knot (2,3)-Torus Curve) 3D 交互几何工作室

- **项目编号**：`trefoil-knot-torus-curve-studio--gem89l4--p01`（Batch `20270101-gem-89l4` / 槽位 `P01`）
- **类别**：A — 经典曲线与交互几何工作室
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`index.html`

## 概述
纯前端交互式 (2,3)-环面三叶结参数曲线工作室，实时计算解析 Frenet–Serret 曲率 κ(t)、挠率 τ(t) 以及 Simpson 与梯形法数值弧长对照，支持 3D 投影旋转与参数调节。V3 根据独立评审增加了零速度奇点 s > 1e-12 曲率防护并通过 Node VM 尖点测试。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，在 frenet() 曲率 κ 计算中补充 s > 1e-12 零速度防护以避免退化尖点产生 Infinity/NaN，并通过 Node VM 退化参数测试验证。

## 参考资料
- [Adams, C. C. (2004) — The Knot Book: An Elementary Introduction to the Mathematical Theory of Knots (AMS)](https://bookstore.ams.org/knot)
- [do Carmo, M. P. (2016) — Differential Geometry of Curves and Surfaces (2nd Ed., Frenet-Serret Formulas)](https://store.doverpublications.com/products/9780486806990)
- [Wolfram MathWorld — Trefoil Knot Parametric Equations](https://mathworld.wolfram.com/TrefoilKnot.html)
