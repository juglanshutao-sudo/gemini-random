# Forced Van der Pol (1927) 受迫弛豫振子混沌与李雅普诺夫实验室

- **项目 ID**：`vanderpol-forced-oscillator-chaos-lab--gem73v7--p09`
- **批次 / 槽位**：`20261231-gem-73v7` / `P09`
- **分类**：A · 交互几何、混沌动力学与可视化实验室
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介与实测结果

Parlitz-Lauterborn 受迫范德波尔振子（dx/dt=y, dy/dt=μ(1-x²)y-x+Acos(ωt)）相空间交互实验室与 Benettin 最大李雅普诺夫指数 Python 验证器（verify_vanderpol.py），实测确认 μ=8.53 (λ₁=+0.00473) 与 μ=8.56 (λ₁=+0.00582) 处于混沌区，μ=8.50 (λ₁=-0.00771) 为周期窗口。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 NEEDS_FIX：verify_vanderpol.py 计算准确，但前端第 2 个预设按钮将周期窗口 μ=8.50（λ₁=-0.00771）标注为“混沌区”。
- **V3**：将第 2 个混沌区预设更新为经 Benettin 算法实测 λ₁=+0.00582 > 0 的 μ=8.56, A=1.2，使前端标签与数值验证严格一致。

## 权威参照（≥ 3 项）

- [Van der Pol, B. (1927) — Forced Oscillations in a Circuit with Non-Linear Resistance, Phil. Mag.](https://www.tandfonline.com/doi/abs/10.1080/14786440108564176)
- [Parlitz, U. & Lauterborn, W. (1987) — Period-doubling cascades and devil's staircases of the driven van der Pol oscillator, Phys. Rev. A 36](https://journals.aps.org/pra/abstract/10.1103/PhysRevA.36.1428)
- [Wikipedia — Van der Pol oscillator](https://en.wikipedia.org/wiki/Van_der_Pol_oscillator)
