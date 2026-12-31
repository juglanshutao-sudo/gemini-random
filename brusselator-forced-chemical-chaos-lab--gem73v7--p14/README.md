# Forced Brusselator (1968) 受迫化学振荡器混沌与相空间实验室

- **项目 ID**：`brusselator-forced-chemical-chaos-lab--gem73v7--p14`
- **批次 / 槽位**：`20261231-gem-73v7` / `P14`
- **分类**：A · 交互几何、混沌动力学与可视化实验室
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介与实测结果

Tomita-Kai (1978) 受迫布鲁塞尔振子（dx/dt=a-(b+1)x+x²y+Acos(ωt), dy/dt=bx-x²y）相空间交互实验室与 Benettin 最大李雅普诺夫指数 Python 验证器（verify_brusselator.py），实测确认 ω=0.81 (λ₁=+0.01381) 与 ω=0.83 (λ₁=+0.01858) 处于混沌区，ω=0.79 (λ₁=-0.00074) 为准周期/弱稳定区。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 NEEDS_FIX：verify_brusselator.py 验证准确，但前端第 2 个预设按钮将 λ₁=-0.00074 的 ω=0.79 标注为“混沌区”。
- **V3**：将第 2 个混沌区预设更新为经 Benettin 算法实测 λ₁=+0.01858 > 0 的 ω=0.83，使前端预设标签与数学验证严格一致。

## 权威参照（≥ 3 项）

- [Prigogine, I. & Lefever, R. (1968) — Symmetry Breaking Instabilities in Dissipative Systems II, J. Chem. Phys. 48](https://pubs.aip.org/aip/jcp/article/48/4/1695/183689)
- [Tomita, K. & Kai, T. (1978) — Chaotic Behavior of Deterministic Orbits: The Problem of Turbulent Phase, Prog. Theor. Phys. Suppl. 64](https://academic.oup.com/ptps/article/doi/10.1143/PTPS.64.280/1837356)
- [Wikipedia — Brusselator](https://en.wikipedia.org/wiki/Brusselator)
