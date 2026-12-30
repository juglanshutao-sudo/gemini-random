# Pehlivan-Wei (2010) 无线性项混沌吸引子 3D RK4 与 Lyapunov 实验室

- **项目编号**：`pehlivan-wei-chaos-attractor-lab--gem31f8--p09`（Batch `20261230-gem-31f8` / `P09`）
- **类别**：`A` — 交互式数学几何与物理视觉实验室
- **状态**：`已完成 (V3)` | **入口**：`index.html`
- **独立评审**：1 名只读独立子智能体评审

## 简介
Pehlivan & Wei (2010) 三维二次非线性混沌系统（dx=y-yz, dy=y+yz-ax, dz=b-xy-y^2）3D 正交投影与 Benettin 最大 Lyapunov 指数实时实验室，附 verify_pehlivan_wei.py 验证全滑块网格 25/25 有界（默认 a=2.0, b=2.0: lambda1=0.0131, max_r=8.87）。

## 真实验证记录
- `verify_pehlivan_wei.py: 25/25 bounded, lambda1=0.0131, max_r=8.87; Node vm.Script OK`

## V0–V3 迭代日志
- V0: 校验 Pehlivan-Wei 微分方程、典型混沌参数与有界滑块区间。
- V1: 实现 RK4 + Benettin step-0 归一化前端与 verify_pehlivan_wei.py（25/25 有界）。
- V2: 独立评审员 #3 复核 ODE 方程、RK4 步长与 25/25 网格稳定性，给出 PASS。
- V3: 复验脚本与前端代码一致，确认零缺陷交付。

## 权威参照
- I. Pehlivan & Z. Wei, Analysis, Nonlinear Control, and Chaos Synchronization of a New Chaotic System, New Trends in Nonlinear Dynamics (2010)
- G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica (1980)
- J. C. Sprott, Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific (2010)
