# Eichhorn-Linz (1998) 三阶 Jerk 混沌动力学与 Lyapunov 实验室

- **项目 ID**：`eichhorn-linz-1998-jerk-chaos-lab--gem94r9--p09`
- **批次**：`20270101-gem-94r9`（槽位 `P09` / 分类 `A - 代数曲线、经典几何与混沌动力学交互实验室`）
- **入口文件**：`index.html`
- **独立评审数**：1 名

## 项目简介

交互式 RK4 积分与相空间渲染 Eichhorn-Linz (1998) 极简分段线性三阶 Jerk 混沌系统 dx/dt=y, dy/dt=z, dz/dt=-az-y+|x|-1，配套 verify_eichhorn_linz.py Benettin 重正交化实测最大 Lyapunov 指数（a=0.55: +0.01262, a=0.60: +0.02488, a=0.58: +0.04374）。

## V3 评审修复与复验记录

响应 Reviewer-A 评审修复：将页面内 LYAP_REF 常量同步为离线 Benettin 实测值（+0.01262 / +0.02488 / +0.04374）并在指标栏实时展示。

## 权威参照

- [R. Eichhorn, S. J. Linz, P. Hänggi, Transformations of nonlinear dynamical systems to jerky motion and its application to minimal chaotic flows (Phys. Rev. E, 1998)](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.58.7151)
- [J. C. Sprott, Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific, 2010)](https://sprott.physics.wisc.edu/eligchaos.htm)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
