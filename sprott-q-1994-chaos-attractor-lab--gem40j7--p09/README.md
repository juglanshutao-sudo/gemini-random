# Sprott Case Q (1994) 混沌吸引子数值实验室

- **项目编号**：`sprott-q-1994-chaos-attractor-lab--gem40j7--p09`
- **批次 / 槽位**：`20261231-gem-40j7` / `P09`
- **类别**：`A`（交互数学曲线与混沌动力学可视化）
- **入口文件**：`index.html`
- **独立评审人次**：1

## 项目简介

交互式 RK4 数值积分与三维投影探索 Sprott 1994 Case Q 混沌系统（ẋ=−z, ẏ=x−y, ż=ax+y²+0.5z, ∇·F=−0.5），独立脚本实测 [3.06, 3.26] 全部 21 个滑块点有界且 λ₁(3.10)=0.0990>0。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 PASS：verify_sprott_q.py 实跑确认 21/21 参数点有界、解析散度 −0.50 与最大李雅普诺夫指数 λ₁(3.10)=0.0990>0 完全一致。

## 权威参照

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2), R647–R650](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/elegchaos.htm)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://link.springer.com/article/10.1007/BF02128236)
