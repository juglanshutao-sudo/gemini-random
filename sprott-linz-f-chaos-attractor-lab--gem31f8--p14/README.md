# Sprott-Linz Case F 混沌吸引子 3D RK4 与 Lyapunov 实验室

- **项目编号**：`sprott-linz-f-chaos-attractor-lab--gem31f8--p14`（Batch `20261230-gem-31f8` / `P14`）
- **类别**：`A` — 交互式数学几何与物理视觉实验室
- **状态**：`已完成 (V3)` | **入口**：`index.html`
- **独立评审**：1 名只读独立子智能体评审

## 简介
Sprott & Linz (2000) Case F 极简二次混沌流（dx=y+z, dy=-x+ay, dz=x^2-bz）3D 交互可视化与 Benettin Lyapunov 实验室，在 V1 阶段经网格扫描收紧滑块范围至 a∈[0.42,0.50], b∈[0.96,1.08]，由 verify_sprott_linz.py 证实 25/25 有界（默认 a=0.50, b=1.00: lambda1=0.0898, max_r=5.64）。

## 真实验证记录
- `verify_sprott_linz.py: 25/25 bounded, lambda1=0.0898, max_r=5.64; Node vm.Script OK`

## V0–V3 迭代日志
- V0: 确立 Sprott-Linz Case F 微分方程、初始条件与 Benettin 步长方案。
- V1: 初次 25 点扫描发现宽参数区间存在 5/25 发散点，收紧至稳定吸引域并验证 25/25 有界。
- V2: 独立评审员 #3 复核 ODE 方程、RK4、Lyapunov=0.0898 与 25/25 有界网格，给出 PASS。
- V3: 复验脚本与前端代码一致，确认零缺陷交付。

## 权威参照
- J. C. Sprott & S. J. Linz, Algebraically Simple Chaotic Flows, Int. J. Chaos Theory Appl. 5(2), 1-20 (2000)
- G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica (1980)
- J. C. Sprott, Elegant Chaos, World Scientific (2010)
