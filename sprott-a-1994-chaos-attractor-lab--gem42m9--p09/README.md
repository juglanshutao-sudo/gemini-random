# Sprott Case A (1994) 保守混沌海与 Nosé-Hoover 实验室

- **项目编号**：`sprott-a-1994-chaos-attractor-lab--gem42m9--p09`（批次 `20261231-gem-42m9` / 槽位 `P09`）
- **分类**：`A` — 交互式数学几何与动力学实验室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目简介

交互式 RK4 积分 Sprott Case A（Nosé-Hoover 振子 ẋ=y, ẏ=-x+yz, ż=a-y²），验证参数滑块全区间有界性、实时时间平均散度 ⟨z⟩ 与基准 λ₁≈0.0458>0。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：根据 Reviewer #1 意见在 RK4 积分循环中实时计算并展示当前参数 a 对应的 ⟨∇·F⟩ = ⟨z⟩，明确区分基准 a=1.00 的实测 λ₁。

## 权威参考资料

- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50(2)](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Hoover, W. G. (1995) — Remark on 'Some simple chaotic flows', Phys. Rev. E 51](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.51.759)
- [Sprott's Elegant Chaos Reference](https://sprott.physics.wisc.edu/chaos/)
