# Lorenz-84 大气环流混沌吸引子与散度数值实验室

- **项目 ID**：`lorenz84-atmospheric-chaos-lab--gem26a3--p09`
- **所属批次**：`20261230-gem-26a3`（槽位 `P09`）
- **类别**：`F` — 非线性混沌动力系统数值实验
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`index.html`

## 简介

交互式 3D 探索 Edward Lorenz (1984) 简化大气环流混沌模型（dx=-y²-z²-ax+aF, dy=xy-bxz-y+G, dz=bxy+xz-z），实时显示局部散度 ∇·f=2x-a-2 与滑块参数调控，verify_lorenz84.py 完成 2D 网格 48 点全界性验证。

## V2 独立评审与 V3 修复复验

独立评审 #3 PASS（全 176 组 2D 滑块参数均严格有界 R_max=3.143，ODE 与散度公式精确），建议扩展验证脚本覆盖 G 维度；V3 已将 verify_lorenz84.py 扩展至 48 点 2D 网格并通过验证。

## 权威参考资料

- [Lorenz, E. N. (1984). Irregularity: a fundamental property of the atmosphere. Tellus A](https://doi.org/10.1111/j.1600-0870.1984.tb00230.x)
- [Shilnikov, Nicolis & Nicolis (1995). Bifurcation and predictability analysis of a low-order atmospheric circulation model](https://doi.org/10.1142/S0218127495001253)
- [Lorenz system family — Scholarpedia](http://www.scholarpedia.org/article/Lorenz_attractor)
