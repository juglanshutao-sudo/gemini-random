# Malasoma 三次非线性 Jerk 混沌吸引子 (d³x/dt³ = −aẍ + xẋ² − x) 交互实验室

- **项目编号**：`jerk-cubic-nonlinear-chaos-lab--gem93q8--p14`（批次 `20270101-gem-93q8` / 槽位 `P14`）
- **类别**：`E` — 非线性动力学、混沌吸引子与加密数据结构
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

RK4 积分 Malasoma 极简三次奇对称 Jerk 系统并实时渲染三维投影与 Benettin 最大 Lyapunov 指数；Python 数值核验确认 a=2.03 (λ₁=+0.08137, maxR=4.3494)、a=2.04 (λ₁=+0.05920, maxR=4.2322)、a=2.05 (λ₁=+0.04838, maxR=4.1398)。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：根据 Reviewer B 建议，在 Python 与 HTML 中增加 d > 1e-30 除零防护，并在 HTML 积分循环中增加 Number.isFinite(x/y/z) 发散保护。

## 真实权威参照

- [J.-M. Malasoma, What is the Simplest Dissipative Chaotic Jerk Equation which is Parity Invariant? (Phys. Lett. A, 2000)](https://www.sciencedirect.com/science/article/abs/pii/S0375960100000189)
- [J. C. Sprott, Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific, 2010)](https://www.worldscientific.com/worldscibooks/10.1142/7183)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
