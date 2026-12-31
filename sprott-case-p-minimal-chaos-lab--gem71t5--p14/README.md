# P14 · Sprott Case P (1994) 极简混沌流相空间与 Lyapunov 实验室

- **项目 ID**：`sprott-case-p-minimal-chaos-lab--gem71t5--p14`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：A · 数学几何可视化、动力系统与混沌实验室
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

J. C. Sprott (1994) 极简三维自治混沌流 Case P（dx=a·y+z, dy=-x+y², dz=x+y）的 RK4 实时相空间可视化与 Benettin 最大李雅普诺夫指数实验室；实测 a=2.66/2.70/2.74 时 λ₁ = +0.08269 / +0.12938 / +0.08016，maxR ≤ 2.955。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：验证 λ₁ 与有界性准确，建议在前端与 Python 验证脚本的 Benettin 重归一化中增加 d <= 1e-15 或非有限数防除零保护。
- **V3**：在 index.html 与 verify_sprott_p.py 同步加入 Benettin 步长 d <= 1e-15 / non-finite 保护并重跑验证，3 组参数全部通过。

## 权威参照

- [Sprott, J. C. (1994) — Some simple chaotic flows, Physical Review E 50(2), R647–R650](https://doi.org/10.1103/PhysRevE.50.R647)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15, 9–20](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/elegchaos.htm)
