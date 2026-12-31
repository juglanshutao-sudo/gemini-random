# Sprott Case D 极简三维混沌吸引子与 Lyapunov 指数实验室

- **项目编号**：`sprott-case-d-minimal-chaos-lab--gem57c9--p14`（批次 `20261231-gem-57c9` · 槽位 `P14`）
- **分类**：A · 交互式数学曲线与低维混沌动力系统工作室
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成

## 简介

交互式 Sprott Case D 三维极简混沌系统（ẋ = −y, ẏ = x + z, ż = xz + a·y²）可视化与 Python 数值校验实验室，采用 RK4 与 Benettin 重正交化实时/离线测算最大 Lyapunov 指数 λ₁（a=2.8/3.0/3.2 时分别实测 +0.06101 / +0.10681 / +0.13089，有界半径 5.564~6.650）。

## 核心说明与复现

- 系统方程：`dx/dt = −y`, `dy/dt = x + z`, `dz/dt = x·z + a·y²`。
- 离线数值校验：`python3 verify_sprott_d.py`（实测 `a=2.8/3.0/3.2` 对应 `λ₁ = +0.06101 / +0.10681 / +0.13089`）。

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：独立评审员 A 给出 PASS，确认 ODE 方程、RK4 轨迹有界性与 Benettin 最大 Lyapunov 指数正值验证一致，完成归档。

## 参考资料

- [Sprott, J. C. (1994) — Some simple chaotic flows, Physical Review E 50(2), R647](https://doi.org/10.1103/PhysRevE.50.R647)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for smooth dynamical systems, Meccanica 15](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/elegchaos.htm)
