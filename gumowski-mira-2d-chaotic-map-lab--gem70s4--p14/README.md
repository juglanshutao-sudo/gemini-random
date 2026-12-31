# P14 · Gumowski–Mira 2D 混沌映射羽翼吸引子与雅可比李雅普诺夫指数实验室

- **项目 ID**：`gumowski-mira-2d-chaotic-map-lab--gem70s4--p14`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目概述

纯前端零依赖 Gumowski–Mira (1980) 经典二维非线性离散混沌映射交互实验室，支持参数 (a, b, μ) 实时调节、多预设星云/羽翼分形吸引子渲染与基于精确雅可比矩阵迭代的最大李雅普诺夫指数 λ₁ 实时计算。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：Node 实测 μ=-0.496/-0.7/-0.8 时 λ₁=+0.02814/+0.17640/+0.11136，maxR=21.05/19.11/21.43，映射与雅可比导数精确无误。
- **V3**：复验多组预设轨道与李雅普诺夫指数计算，通过全库合规检查。

## 权威参考参照

- [Gumowski, I. & Mira, C. (1980) — Recurrences and Discrete Dynamic Systems, Lecture Notes in Mathematics 809, Springer](https://doi.org/10.1007/BFb0089135)
- [Sprott, J. C. (1993) — Strange Attractors: Creating Patterns in Chaos, M&T Books](https://sprott.physics.wisc.edu/sa.htm)
- [Paul Bourke — Gumowski-Mira Attractor Notes & Equations](https://paulbourke.net/fractals/gumowski/)
