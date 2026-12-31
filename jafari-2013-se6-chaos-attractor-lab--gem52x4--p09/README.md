# Jafari-Sprott 2013 NE6 无平衡点隐藏混沌吸引子实验室

- **项目 ID**：`jafari-2013-se6-chaos-attractor-lab--gem52x4--p09`
- **所属批次**：`20261231-gem-52x4`（槽位 `P09`）
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **入口文件**：`index.html`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

交互式三维相图可视化与 RK4+Benettin 李雅普诺夫指数验证器（verify_jafari_2013.py），研究 Jafari-Sprott (2013) 严格无实平衡点混沌系统 x'=y, y'=z, z'=-y-xz-yz-a（a∈[0.74,0.76] 实测 λ₁=+0.0200/+0.0294/+0.0077，maxR<=13.80）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：独立评审交叉验证 JS 与 Python 方程及解析雅可比一致（有限差分误差 1.01e-9），默认 a=0.75 处 λ₁=+0.02943 与无平衡点性质复验通过。

## 权威参照

- [Jafari, Sprott & Golpayegani (2013) — Elementary quadratic chaotic flows with no equilibria, Physics Letters A 377(9):699-702](https://doi.org/10.1016/j.physleta.2013.01.009)
- [Sprott (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligant.htm)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica](https://doi.org/10.1007/BF02128236)
