# Sprott Case F 极简混沌吸引子相空间实验室

- **项目 ID**：`sprott-f-minimal-chaos-attractor-lab--gem24e1--p09`
- **批次**：`20261230-gem-24e1`（槽位 `P09`）
- **类别**：F · 动力学与混沌数值物理实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3） · 独立评审数：1

## 项目概述

交互式 RK4 数值积分可视化 Sprott Case F 极简三维混沌流（dx=y+z, dy=-x+ay, dz=x²-z），滑块严格限定在经验证有界区间 a∈[0.30,0.50]，同步计算相空间散度 a-1、轨道半径及 Benettin 双轨最大李雅普诺夫指数 λ₁，并附 Python 验证脚本 verify_sprott_f.py。

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 1 名独立只读评审审计。
- **V3**：在 verify_sprott_f.py 中增加 d==0 除零保护，并优化前端动画循环，仅在 3D 自动旋转开启时触发重绘以降低空闲 CPU 占用。

## 权威参考资料

- [J. C. Sprott (1994) — Some Simple Chaotic Flows (Phys. Rev. E 50, R647)](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [J. C. Sprott — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/elegant.htm)
- [G. Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://link.springer.com/article/10.1007/BF02128236)
