# WINDMI（1999）地球磁层亚暴混沌动力学实验室

- **项目编号**：`windmi-1999-magnetosphere-chaos-lab--gem43n4--p09`（Batch `20261231-gem-43n4` / `P09`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

基于 Horton-Doxas (1999) 地球磁层亚暴三维非线性电路模型（ẋ=y, ẏ=z, ż=-a·z-y+b-e^x）的交互式 3D 相空间仿真，附 RK4 与最大李雅普诺夫指数验证脚本（9/9 预设轨线有界，λ₁≈0.0878）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 通过（PASS）；verify_windmi.py 确认 9/9 轨线有界、最大 Lyapunov 指数 λ₁=0.0878。

## 权威参考（≥3）

- [W. Horton & I. Doxas, A low-dimensional dynamical model for the solar wind driven geotail-ionosphere system (JGR, 1998/1999)](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/97JA02417)
- [J. C. Sprott, Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific, 2010)](https://sprott.physics.wisc.edu/eligant.htm)
- [Wikipedia: Magnetospheric Substorm](https://en.wikipedia.org/wiki/Substorm)
