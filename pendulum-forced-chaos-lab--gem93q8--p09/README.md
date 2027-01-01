# 受迫阻尼非线性单摆 (Forced Damped Pendulum) 相空间与 Lyapunov 混沌实验室

- **项目编号**：`pendulum-forced-chaos-lab--gem93q8--p09`（批次 `20270101-gem-93q8` / 槽位 `P09`）
- **类别**：`E` — 非线性动力学、混沌吸引子与加密数据结构
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

RK4 数值积分受迫阻尼单摆（γ=0.5, Ω=2/3）并实时绘制相图与 Benettin 最大 Lyapunov 指数；Python 数值核验确认 F=1.15 (λ₁=+0.10046, max|ω|=2.3195)、F=1.20 (λ₁=+0.18063, max|ω|=2.3634)、F=1.50 (λ₁=+0.11275, max|ω|=2.6233)。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：根据 Reviewer B 建议，在 Python 与 HTML 的 Benettin 重归一化步骤中均增加 d > 1e-30 除零防护。

## 真实权威参照

- [G. L. Baker & J. P. Gollub, Chaotic Dynamics: An Introduction (Cambridge Univ. Press)](https://www.cambridge.org/core/books/chaotic-dynamics/)
- [S. H. Strogatz, Nonlinear Dynamics and Chaos (CRC Press)](https://www.routledge.com/Nonlinear-Dynamics-and-Chaos/Strogatz/p/book/9780813349107)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
