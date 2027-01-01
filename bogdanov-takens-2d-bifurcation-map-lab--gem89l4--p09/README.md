# Bogdanov-Takens 二维离散分岔映射 (Hopf 环面破裂) 动力系统实验室

- **项目编号**：`bogdanov-takens-2d-bifurcation-map-lab--gem89l4--p09`（Batch `20270101-gem-89l4` / 槽位 `P09`）
- **类别**：E — 动力系统与非线性混沌可视化
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`index.html`

## 概述
交互式二维离散 Bogdanov-Takens 映射相空间与最大 Lyapunov 指数 λ₁ 计算器，附带 Python 独立验证脚本，完整复现从稳定焦点（ε=-0.0050, λ₁=-0.00252）到 Neimark-Sacker/Hopf 不变圆（ε=+0.0025, λ₁=-0.00013）再到环面破裂弱混沌（ε=+0.0055, λ₁=+0.00035）的分岔演化。V3 增加零范数防除零守卫。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，在 simulateBT() 切向量归一化处加入 nrm === 0 || !Number.isFinite(nrm) 防护守卫，避免极端参数下 Math.log(0) 导致异常。

## 参考资料
- [Arrowsmith, D. K., Cartwright, J. H. E., Lansbury, A. N. & Place, C. M. (1993) — The Bogdanov Map: Bifurcations, Mode Locking, and Chaos in a Dissipative System, Int. J. Bifurcation and Chaos 3(4): 803-842](https://doi.org/10.1142/S021812749300074X)
- [Kuznetsov, Y. A. (2004) — Elements of Applied Bifurcation Theory (3rd Ed., Springer)](https://doi.org/10.1007/978-1-4757-3978-7)
- [Benettin, G., Galgani, L., Giorgilli, A. & Strelcyn, J.-M. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15: 9-20](https://doi.org/10.1007/BF02128236)
