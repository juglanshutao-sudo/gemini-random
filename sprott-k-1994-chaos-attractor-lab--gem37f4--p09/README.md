# Sprott K (1994) 混沌吸引子 RK4 动力学实验室

- **项目 ID**：`sprott-k-1994-chaos-attractor-lab--gem37f4--p09`
- **所属批次**：`20261231-gem-37f4`（槽位 `P09`，类别 `A` — 交互数学曲线与混沌动力学可视化）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
基于经典 Sprott Case K 系统 ẋ=xy−z, ẏ=x−y, ż=x+az 构建交互式 RK4 3D 投影可视化实验室，23/23 滑块区间 [0.24, 0.35] 全有界，经典参数 a=0.30 下最大李雅普诺夫指数 λ₁=0.0394>0。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审 PASS：Sprott K 方程、散度 y−1+a、23/23 有界性与 λ₁=0.0394>0 全部复验通过。

## 权威参照
- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50(2), R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/elegchaos.htm)
- [Scholarpedia — Lyapunov Exponent](http://www.scholarpedia.org/article/Lyapunov_exponent)
