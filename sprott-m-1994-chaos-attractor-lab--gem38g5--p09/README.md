# Sprott M (1994) 恒定散度混沌吸引子 RK4 实验室

- **项目 ID**：`sprott-m-1994-chaos-attractor-lab--gem38g5--p09`
- **所属批次**：`20261231-gem-38g5`（槽位 `P09`，类别 `A` — 交互数学曲线与混沌动力学可视化）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
交互式探索 Sprott Case M 恒定负散度（∇·F≡−1）混沌流 ẋ=−z, ẏ=−x²−y, ż=a+1.7x+y，21/21 滑块区间 [1.50, 1.80] 全有界，经典参数 a=1.70 下 λ₁=0.0588>0。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审指出固定缩放 sc=56 导致右缘轻微裁切（93.7% 在视口内）且 step=0.015 跳过 1.700；V3 升级为动态包围盒自适应居中缩放并将步长改为 0.01（精确命中 1.70）。

## 权威参照
- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50(2), R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/elegchaos.htm)
- [Scholarpedia — Lyapunov Exponent](http://www.scholarpedia.org/article/Lyapunov_exponent)
