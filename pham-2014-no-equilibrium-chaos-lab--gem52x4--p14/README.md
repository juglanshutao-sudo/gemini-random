# Pham 2014 无平衡点混沌吸引子交互实验室

- **项目 ID**：`pham-2014-no-equilibrium-chaos-lab--gem52x4--p14`
- **所属批次**：`20261231-gem-52x4`（槽位 `P14`）
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **入口文件**：`index.html`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

交互式三维相图可视化与 RK4+Benettin 李雅普诺夫指数验证器（verify_pham_2014.py），研究 Pham 等（2014）微扰无平衡点混沌系统 x'=y, y'=-x+yz, z'=-x-15xy-xz-a（a∈[0.02,0.08] 实测 λ₁=+0.00375/+0.00710/+0.01017，严格无实平衡点）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：独立评审交叉验证 JS 与 Python ODE 及解析雅可比一致（有限差分误差 1.57e-8），a=0.02/0.05/0.08 三档正李雅普诺夫指数复验全部通过。

## 权威参照

- [Pham, Volos, Jafari, Wei & Vaidyanathan (2014) — Constructing a Novel No-Equilibrium Chaotic System, Int. J. Bifurc. Chaos 24(5):1450073](https://doi.org/10.1142/S0218127414500734)
- [Jafari & Sprott (2013) — Simple chaotic flows with a line equilibrium, Chaos, Solitons & Fractals 57:79-84](https://doi.org/10.1016/j.chaos.2013.08.018)
- [Dudkowski et al. (2016) — Hidden attractors in dynamical systems, Physics Reports 637:1-50](https://doi.org/10.1016/j.physrep.2016.05.002)
