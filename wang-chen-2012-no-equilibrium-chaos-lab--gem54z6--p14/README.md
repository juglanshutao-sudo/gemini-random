# Wang-Chen (2012) 无平衡点隐藏吸引子混沌实验室

- **项目编号**：`wang-chen-2012-no-equilibrium-chaos-lab--gem54z6--p14`
- **所属批次**：`20261231-gem-54z6`（槽位 `P14`）
- **分类**：A · 经典几何曲线与非线性混沌动力系统交互实验室
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`index.html`

## 项目简介

Wang-Chen (2012) 无平衡点混沌流（x'=y, y'=z, z'=-y+3y²-x²-xz+a, a<0 时无实平衡点）3D 隐藏吸引子交互实验室，配套耦合变分 RK4 Lyapunov 验证器 verify_wang_chen.py（Jacobian 差分误差 ≤1.24e-10）。

## 验证与复测结果

- verify_wang_chen.py 实测：a=-0.005/-0.01/-0.02 均 equilibria=0，λ1 = +0.05823 / +0.09617 / +0.12237，maxR = 6.372 / 6.104 / 6.181。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：独立评审员 A 独立复验向量场一致性、无实平衡点判据（x²=a<0）与解析 Jacobian（最大误差 1.24e-10）全部 PASS。

## 权威参照

- [Wang, X., & Chen, G. (2012) — A Chaotic System with Only One Stable Equilibrium / No-Equilibrium Hidden Attractors, Commun. Nonlinear Sci. Numer. Simul. 17(3)](https://doi.org/10.1016/j.cnsns.2011.07.017)
- [Jafari, S., Sprott, J. C., & Golpayegani, S. (2013) — Elementary Quadratic Chaotic Flows with No Equilibria, Physics Letters A 377(9)](https://doi.org/10.1016/j.physleta.2013.01.009)
- [Leonov, G. A., & Kuznetsov, N. V. (2013) — Hidden Attractors in Dynamical Systems, IJBC 23(1)](https://doi.org/10.1142/S0218127413300024)
