# Vallis（1986）厄尔尼诺-南方涛动（ENSO）混沌动力学实验室

- **项目编号**：`vallis-1986-elnino-chaos-lab--gem44p5--p09`（Batch `20261231-gem-44p5` / `P09`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

基于 Geoffrey K. Vallis (1986) 经典海气耦合三变量常微分方程的 RK4 实时 3D 混沌吸引子实验室，支持参数 B/C/p 调节、双初值蝴蝶效应对比与最大 Lyapunov 指数估算（λ₁≈0.6569）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 通过（PASS）；verify_vallis.py 复验 5/5 参数组轨线有界且经典参数下最大 Lyapunov 指数 λ₁=0.6569 > 0，Node vm 语法校验通过。

## 权威参考（≥3）

- [G. K. Vallis, El Niño: A Chaotic Dynamical System? (Science, 1986)](https://www.science.org/doi/10.1126/science.232.4747.243)
- [J. C. Sprott, Chaos and Time-Series Analysis (Oxford University Press, 2003)](https://sprott.physics.wisc.edu/chaos-complexity/)
- [S. H. Strogatz, Nonlinear Dynamics and Chaos (CRC Press)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
