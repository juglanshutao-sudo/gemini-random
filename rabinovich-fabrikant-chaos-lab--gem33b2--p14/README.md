# P14 — Rabinovich–Fabrikant (1979) 耗散波调制混沌吸引子 RK4 实验室

- **项目 ID**：`rabinovich-fabrikant-chaos-lab--gem33b2--p14`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`A`（动力系统、混沌吸引子与数值仿真）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

数值仿真 Rabinovich–Fabrikant (1979) 非线性波调制混沌系统 dx=y(z−1+x²)+γx, dy=x(3z+1−x²)+γy, dz=−2z(α+xy)，采用 dt=0.005 RK4 积分与 Benettin 最大 Lyapunov 估计（默认 α=0.14, γ=0.10 时 λ₁=0.1394, max r=1.86），经 verify_rabinovich.py 5×5 参数网格 25/25 有界验证。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #3 复验 25/25 有界网格与 λ₁=0.1394，指出 compute() 循环前存在冗余 p 赋值，建议在 Math.log 前补充 Number.isFinite(d) 守卫（MINOR）。
- **V3**：V3 清理冗余 p 初始化并加入 Number.isFinite(d) 数值守卫，复验 Node vm.Script 与 verify_rabinovich.py 通过。

## 权威参照

- [Rabinovich, M. I. & Fabrikant, A. L. (1979) — Stochastic self-modulation of waves in nonequilibrium media, Sov. Phys. JETP](https://en.wikipedia.org/wiki/Rabinovich%E2%80%93Fabrikant_equations)
- [Danca, M.-F. & Chen, G. (2004) — Birfurcation and Chaos in a Complex Model of Dissipative Medium, Int. J. Bifurc. Chaos](https://doi.org/10.1142/S0218127404011430)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica](https://doi.org/10.1007/BF02128236)
