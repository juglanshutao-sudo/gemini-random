# Sprott Case A (1994) 无平衡点时间可逆混沌流实验室

- **项目编号**：`sprott-case-a-conservative-chaos-lab--gem86i1--p09`（批次 `20270101-gem-86i1` / 槽位 `P09`）
- **分类**：A · 交互几何与数学可视化实验室
- **状态**：已完成（V3）｜独立评审数：1
- **入口文件**：`index.html`

## 简介
实现 Sprott (1994) Case A / Nosé-Hoover 恒温器三维无平衡点混沌流（dx/dt=y, dy/dt=-x+yz, dz/dt=a-y²）的 RK4 相空间投影与 Benettin 最大李雅普诺夫指数离线验证（a=1.0 时 λ₁=+0.02698，时间平均散度 ⟨∇·F⟩=⟨z⟩=-0.00053）。

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 1 名独立只读评审。
- **V3**：根据独立评审修复关键物理表述错误：将错误表述「散度 ∇·F = 0」修正为「时间可逆、平均散度 ⟨∇·F⟩ = ⟨z⟩ ≈ 0（瞬时 ∇·F = z，零平衡点）」；在 verify_sprott_a.py 中增加 dist > 0 保护与 |⟨z⟩| < 0.05 数值断言并通过复验。

## 权威参照（≥ 3 项）
- [Sprott, J. C. (1994) — Some simple chaotic flows, Physical Review E 50(2): R647](https://doi.org/10.1103/PhysRevE.50.R647)
- [Hoover, W. G. (1985) — Canonical dynamics: Equilibrium phase-space distributions, Phys. Rev. A 31: 1695](https://doi.org/10.1103/PhysRevA.31.1695)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for smooth dynamical systems, Meccanica 15: 9–20](https://doi.org/10.1007/BF02128236)
