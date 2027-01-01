# Gotthans-Petržela (2015) 圆形平衡点隐藏混沌吸引子实验室

- **项目编号**：`P14` / `gotthans-petrzela-2015-chaos-lab--gem85h0--p14`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`A`（交互数学/逻辑/数据结构作品）
- **入口文件**：`index.html`
- **独立评审数**：1

## 简介

Gotthans-Petržela (2015) 圆形平衡点（x²+y²=1, z=0）隐藏混沌吸引子交互相空间实验室，与配套 verify_gotthans_petrzela.py 同步 3 组预设、初值与 dt=0.005（实测 Benettin λ₁∈[+0.02774,+0.07491], maxR<4.3），自适应缩放完整呈现吸引子与金色单位平衡圆。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：采纳 Reviewer-A 意见：将 HTML 预设、初始状态 s0 与 dt=0.005 与 verify_gotthans_petrzela.py 完全对齐，并改用自适应等比缩放（Node VM 实测纵跨 368px、无折叠条带与裁切）。

## 权威参照

- [Gotthans & Petržela (2015) — New Class of Chaotic Systems with Circular Equilibrium (Nonlinear Dynamics)](https://doi.org/10.1007/s11071-015-1956-x)
- [Dudkowski et al. (2016) — Hidden Attractors in Dynamical Systems (Physics Reports)](https://doi.org/10.1016/j.physrep.2016.05.002)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/)
