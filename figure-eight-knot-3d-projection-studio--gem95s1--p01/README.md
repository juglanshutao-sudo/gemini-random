# Figure-Eight Knot (4₁) 8 字结三维参数曲线与曲率挠率工作室

- **项目 ID**：`figure-eight-knot-3d-projection-studio--gem95s1--p01`
- **批次号**：`20270101-gem-95s1`（槽位 `P01`）
- **类别**：`A` — 代数曲线、经典几何与混沌动力学交互实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）

## 项目简介

交互式三维 8 字结 (4₁) 参数曲线工作室：x(t)=(R+cos 2t)cos 3t, y(t)=(R+cos 2t)sin 3t, z(t)=A·sin 4t，内置一/二/三阶解析导数、Frenet-Serret 曲率 κ(t) 与挠率 τ(t) 实时探针、Simpson 与周期梯形弧长精度对照及动态自适应防裁剪投影缩放。

## 独立评审与 V3 复验记录

独立评审 Reviewer-A 核验通过（PASS_WITH_SUGGESTIONS）；V3 将固定缩放 scale=68 替换为基于 Math.hypot(R+1, A) 的自适应缩放，彻底消除高半径 R=3.0 / 高振幅 A=1.8 时的画布裁剪问题。

## 权威参照（≥ 3 项）

- [Wolfram MathWorld: Figure-Eight Knot (4₁)](https://mathworld.wolfram.com/FigureEightKnot.html)
- [The Knot Atlas: 4_1 (Figure-Eight Knot)](https://katlas.org/wiki/4_1)
- [Paul Bourke: Three-Dimensional Parametric Knots](https://paulbourke.net/geometry/knots/)
