# Hadley (1982) 大气环流混沌吸引子与最大李雅普诺夫指数实验室

- **项目编号**：`hadley-1982-atmospheric-chaos-lab--gem106d3--p14`（Batch 106 / `20270102-gem-106d3` / `P14`）
- **类别**：`A` — 交互式数学几何与动力学实验室
- **入口文件**：`index.html`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 项目概述

交互式三维可视化 Lorenz/Hadley (1984/1982) 简化大气环流混沌模型（a=0.25, b=4, G=1, F∈[7.5,8.5]），配套独立 Python RK4 + Benettin 验证脚本：F=7.5/8.0/8.5 时 λ₁=+0.21325 / +0.13994 / +0.09120。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 A（PASS）确认 Hadley 大气环流微分方程、相空间轨道与正李雅普诺夫指数计算准确。
4. **V3（修复与复验）**：复跑 verify_hadley.py 确认 F=8.5 时 λ₁=+0.09120、maxR=2.922，前端交互零回归。

## 权威参照（≥3）

- [Lorenz, E. N. (1984) — Irregularity: A Fundamental Property of the Atmosphere (Tellus A)](https://doi.org/10.3402/tellusa.v36i2.11473)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows (Hadley Circulation)](https://sprott.physics.wisc.edu/chaostsa/)
- [Shilnikov, A. et al. (1995) — Bifurcation Analysis of the Lorenz-84 Atmospheric Model](https://doi.org/10.1016/0167-2789(95)00022-V)
