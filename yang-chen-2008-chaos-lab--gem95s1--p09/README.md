# Yang-Chen (2008) 广义 Lorenz 混沌系统相空间与 Lyapunov 指数实验室

- **项目 ID**：`yang-chen-2008-chaos-lab--gem95s1--p09`
- **批次号**：`20270101-gem-95s1`（槽位 `P09`）
- **类别**：`A` — 代数曲线、经典几何与混沌动力学交互实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）

## 项目简介

Yang & Chen (2008) 广义 Lorenz 混沌系统（dx=a(y-x), dy=cx-xz, dz=xy-bz）交互式 RK4 相空间可视化与配套 Benettin Lyapunov 指数验证器（verify_yang_chen.py），实测 3 组混沌预设均满足 λ₁>0.73、耗散散度 div=-12.6667 且吸引子有界（c=20: λ₁=+0.80587, c=18: λ₁=+0.73617, c=24: λ₁=+0.87965）。

## 独立评审与 V3 复验记录

响应独立评审 Reviewer-B：V3 将网页默认预设与验证脚本对齐为已实测混沌的 c=20（λ₁=+0.80587），清晰标注 c=16 为过渡态，并在 verify_yang_chen.py 中添加零距离保护，复验全量通过。

## 权威参照（≥ 3 项）

- [Q. Yang & G. Chen, A Chaotic System with One Saddle and Two Stable Node-Foci (Int. J. Bifurcation and Chaos, 2008)](https://www.worldscientific.com/doi/10.1142/S0218127408021063)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
- [S. H. Strogatz, Nonlinear Dynamics and Chaos](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
