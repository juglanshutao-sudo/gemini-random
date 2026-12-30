# P14 — Rikitake (1958) 地磁双盘发电机倒转混沌吸引子 RK4 实验室

- **项目 ID**：`rikitake-1958-dynamo-chaos-lab--gem34c1--p14`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`A`（动力系统、混沌吸引子与数值仿真）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

数值积分 Rikitake (1958) 地磁极性倒转双盘耦合发电机混沌系统 dx/dt=−μx+zy, dy/dt=−μy+(z−a)x, dz/dt=1−xy（1500 瞬态 + 4000 Benettin 步，默认 μ=2.0, a=5.0 时 λ₁=0.2177, max r=9.64），经 5×5 网格 25/25 与全滑块 117/117 有界验证。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #3 验证 ODE 精确与全滑块 117/117 有界，指出 verifier（4000 总步）与 HTML（5500 总步）步数不一致，且默认参数下 z_max=9.30 会导致画布顶部垂直裁剪（MINOR）。
- **V3**：V3 统一 verifier 与 HTML 为 5500 总步（λ₁=0.2177 严格一致）并调整画布缩放 scale=28 / cy=+125 彻底消除裁剪，复验 25/25 VERIFIED 与 Node vm.Script 通过。

## 权威参照

- [Rikitake, T. (1958) — Oscillations of a System of Disk Dynamos, Math. Proc. Cambridge Phil. Soc.](https://doi.org/10.1017/S0305004100033223)
- [Cook, A. E. & Roberts, P. H. (1970) — The Rikitake Two-Disc Dynamo System, Math. Proc. Cambridge Phil. Soc.](https://doi.org/10.1017/S0305004100046326)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica](https://doi.org/10.1007/BF02128236)
