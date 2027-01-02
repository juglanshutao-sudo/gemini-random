# Chen-Ueta (1999) 双涡卷混沌吸引子与最大李雅普诺夫指数实验室

- **项目编号**：`chen-ueta-1999-chaos-lab--gem106d3--p09`（Batch 106 / `20270102-gem-106d3` / `P09`）
- **类别**：`A` — 交互式数学几何与动力学实验室
- **入口文件**：`index.html`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 项目概述

交互式三维可视化 Chen-Ueta (1999) 混沌系统（a=35, b=3, c∈[26,28]），配套 RK4 数值积分与 Benettin 最大李雅普诺夫指数独立验证脚本：c=26/27/28 时 λ₁ 分别为 +2.73422 / +2.47519 / +2.29717。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 A（PASS）确认 Chen-Ueta 方程系数、RK4 步长与 Benettin 正交化计算 λ₁ 数值稳定且无发散。
4. **V3（修复与复验）**：复跑 verify_chen_ueta.py 复核 c=28.0 时 λ₁=+2.29717、maxR=53.307，与前端展示一致。

## 权威参照（≥3）

- [Chen, G. & Ueta, T. (1999) — Yet Another Chaotic Attractor (Int. J. Bifurcation and Chaos)](https://doi.org/10.1142/S0218127499001024)
- [Ueta, T. & Chen, G. (2000) — Bifurcation Analysis of Chen's Equation](https://doi.org/10.1142/S0218127400001183)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
