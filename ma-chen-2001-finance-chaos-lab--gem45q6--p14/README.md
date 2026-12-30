# Ma-Chen（2001）宏观金融三维混沌动力学实验室

- **项目编号**：`ma-chen-2001-finance-chaos-lab--gem45q6--p14`（Batch `20261231-gem-45q6` / `P14`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

基于 Ma & Chen (2001) 利率-投资-物价指数三变量宏观金融混沌微分方程的 RK4 实时可视化实验室，支持储蓄率 a、投资成本 b 与需求弹性 c 滑块调节及最大 Lyapunov 指数验证（λ₁≈0.0723）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 直接通过（PASS）；verify_machen.py 复验 5/5 参数组及全部 27 组滑块边界组合均严格有界，经典参数 (0.9, 0.2, 1.2) 下 λ₁=0.0723 > 0。

## 权威参考（≥3）

- [J. H. Ma & Y. S. Chen, Study for the Bifurcation Topological Structure and the Global Complicated Character of a Kind of Nonlinear Finance System (Appl. Math. Mech., 2001)](https://link.springer.com/article/10.1023/A:1016313804297)
- [G. Chen & T. Ueta, Chaos in Circuits and Systems (World Scientific, 2002)](https://www.worldscientific.com/worldscibooks/10.1142/4904)
- [Scholarpedia: Chaotic Attractors & Lyapunov Exponents](http://www.scholarpedia.org/article/Attractor)
