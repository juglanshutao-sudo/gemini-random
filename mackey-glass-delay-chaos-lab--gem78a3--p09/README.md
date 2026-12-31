# Mackey-Glass 时滞微分方程 (DDE) 混沌吸引子与 Lyapunov 实验室

- **项目编号**：`mackey-glass-delay-chaos-lab--gem78a3--p09`
- **所属批次**：`20270101-gem-78a3`（P09）
- **类别**：D · 非线性动力学与科学仿真
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

针对经典无限维时滞混沌系统 Mackey-Glass DDE（dx/dt = βx(t-τ)/(1+x(t-τ)^n) - γx(t)）的浏览器延迟相空间重建工作室与 Python RK4 最大 Lyapunov 指数验证脚本（verify_mackey_glass.py），实测 τ=17/23/30 均呈现显著正 Lyapunov 指数（+0.00911 / +0.01003 / +0.00685）。

## V3 评审修复与复验记录

独立评审复跑 `verify_mackey_glass.py` 验证 τ=17/23/30 正 Lyapunov 指数（+0.00911 / +0.01003 / +0.00685）及相空间交互正常，完成 V3 归档。

## 权威参照

- [Mackey, M. C. & Glass, L. (1977) Oscillation and chaos in physiological control systems — Science](https://www.science.org/doi/10.1126/science.267326)
- [Scholarpedia — Mackey-Glass Equation](http://www.scholarpedia.org/article/Mackey-Glass_equation)
- [Farmer, J. D. (1982) Chaotic attractors of an infinite-dimensional dynamical system — Physica D](https://www.sciencedirect.com/science/article/pii/0167278982900422)
