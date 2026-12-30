# P09 — Moore–Spiegel (1966) 天体热对流混沌振子 RK4 与 Lyapunov 实验室

- **项目 ID**：`moore-spiegel-1966-chaos-lab--gem34c1--p09`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`A`（动力系统、混沌吸引子与数值仿真）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

数值积分 Moore–Spiegel (1966) 经典天体热对流三维混沌系统 dx/dt=y, dy/dt=z, dz/dt=−z−(T−R+Rx²)y−Tx，采用 dt=0.01 RK4（1500 瞬态 + 4000 Benettin 步，默认 T=6.0, R=20.0 时 λ₁=0.3632, max r=56.34），经 5×5 网格 25/25 与全滑块 81/81 有界验证。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #3 验证 ODE 精确与全滑块 81/81 有界，指出 verifier（4000 总步）与 HTML（5500 总步）步数不一致导致 λ₁ 差异，且高 z 振幅在部分视角有轻微垂直裁剪（MINOR）。
- **V3**：V3 统一 verifier 与 HTML 为 5500 总步（λ₁=0.3632 严格一致）并优化垂直投影缩放避免裁剪，复验 25/25 VERIFIED 与 Node vm.Script 通过。

## 权威参照

- [Moore, D. W. & Spiegel, E. A. (1966) — A Thermally Excited Non-Linear Oscillator, ApJ](https://doi.org/10.1086/148562)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica](https://doi.org/10.1007/BF02128236)
