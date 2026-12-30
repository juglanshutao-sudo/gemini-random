# P09 — Coullet (1979) 三维立方 Jerk 混沌吸引子 RK4 与 Lyapunov 实验室

- **项目 ID**：`coullet-1979-chaos-attractor-lab--gem33b2--p09`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`A`（动力系统、混沌吸引子与数值仿真）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

对 Coullet (1979) 经典三维立方加加速度（Jerk）混沌系统 dx/dt=y, dy/dt=z, dz/dt=a·x−1.1·y+c·z−x³ 进行 RK4 实时积分与 Benettin 最大 Lyapunov 指数 λ₁ 计算（默认 a=0.80, c=-0.45 时 λ₁=0.1761, max r=1.82），并经 verify_coullet.py 5×5 参数网格 25/25 有界验证。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #3 复验 25/25 参数网格有界性与默认 λ₁=0.1761，指出 compute() 循环前存在冗余初始扰动向量赋值，并建议在 Math.log 前增加 Number.isFinite(d) 守卫（MINOR）。
- **V3**：V3 清理冗余 p 初始化并加入 Number.isFinite(d) 数值守卫，复验 Node vm.Script 与 verify_coullet.py 通过。

## 权威参照

- [Arneodo, A., Coullet, P., & Tresser, C. (1981) — Possible New Strange Attractors with Spiral Structure, Comm. Math. Phys.](https://doi.org/10.1007/BF01209312)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica](https://doi.org/10.1007/BF02128236)
