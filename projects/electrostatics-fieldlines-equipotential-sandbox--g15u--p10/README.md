# 二维静电场线、等势线与高斯通量交互沙盒 (Electrostatics Field-Lines & Gauss Sandbox)

- **批次 / 槽位**: `20261230-g15u` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive / Physics / Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

单文件浏览器交互式二维静电物理沙盒与 Python 数值核心，支持自由增拖正负点电荷、四阶龙格-库塔（RK4）电场线追踪、等势点阵渲染与可移动高斯圆环通量实时积分验证（Φ = 2π Q_enc）。

## 核心机制

Python 与前端 Canvas 均采用归一化 RK4 场线积分，并在等号电荷鞍点/驻点处结合方向反转与有效步长衰减自动终止，高斯通量积分对精确边界电荷采用半权理论值对齐。

## V2–V3 实测结果与验收结论

通过 3 项物理单测（高斯定律内部/外部/边界电荷通量验证误差 <0.05、双正电荷鞍点无振荡提前终止、偶极子场线收敛）及 node --check 前端 JS 语法检查。

## V2 独立对抗评审整改摘要

- 将前端 index.html 场线追踪从一阶 Euler 升级为四阶 RK4，显著降低强曲率偶极子区漂移。
- 在 Python trace_field_line_rk4 加入方向反转点积判据与有效步长坍缩检测，消除等号电荷驻点振荡。
- 高斯定律理论值对边界电荷采用 0.5*q 权重并补齐鞍点/边界电荷单测。

## 参考项目与文献

- https://openstax.org/books/university-physics-volume-2/pages/6-2-explaining-gausss-law
- https://openstax.org/books/university-physics-volume-2/pages/7-5-equipotential-surfaces-and-conductors
- https://www.compadre.org/precollege/items/detail.cfm?ID=13781&Relations=1
- https://physicsdaily.github.io/simulations/gauss-law-electric-flux/
