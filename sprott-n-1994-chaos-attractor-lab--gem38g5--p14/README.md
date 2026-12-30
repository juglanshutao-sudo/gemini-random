# Sprott N (1994) 混沌吸引子 RK4 实验室

- **项目 ID**：`sprott-n-1994-chaos-attractor-lab--gem38g5--p14`
- **所属批次**：`20261231-gem-38g5`（槽位 `P14`，类别 `A` — 交互数学曲线与混沌动力学可视化）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
交互式探索 Sprott Case N 混沌流 ẋ=−ay, ẏ=x+z², ż=1+y−az（恒定散度 ∇·F≡−a），21/21 滑块区间 [1.88, 2.14] 全有界，经典参数 a=2.00 下 λ₁=0.0632>0。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审发现固定缩放 sc=52 导致默认视角仅 46.5% 轨线落在画布内（MAJOR）且 step=0.013 跳过 2.000；V3 升级为动态包围盒自适应居中缩放（100% 完整落入视口）并将步长调整为 0.01，通过 Node vm.Script 复验。

## 权威参照
- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50(2), R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/elegchaos.htm)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd Ed.)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
