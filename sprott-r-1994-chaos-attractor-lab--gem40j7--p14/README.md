# Sprott Case R (1994) 混沌吸引子数值实验室

- **项目编号**：`sprott-r-1994-chaos-attractor-lab--gem40j7--p14`
- **批次 / 槽位**：`20261231-gem-40j7` / `P14`
- **类别**：`A`（交互数学曲线与混沌动力学可视化）
- **入口文件**：`index.html`
- **独立评审人次**：1

## 项目简介

交互式 RK4 数值积分与三维投影探索 Sprott 1994 Case R 混沌系统（ẋ=a−y, ẏ=0.4+z, ż=xy−z, ∇·F=−1.0），独立脚本实测 [0.75, 0.91] 全部 17 个滑块点有界且 λ₁(0.90)=0.0675>0。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 PASS：verify_sprott_r.py 实跑确认 17/17 参数点有界、解析散度 −1.00 与最大李雅普诺夫指数 λ₁(0.90)=0.0675>0 完全一致。

## 权威参照

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2), R647–R650](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/elegchaos.htm)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
