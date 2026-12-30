# Pikovsky-Rabinovich（1981）非线性电子振荡器混沌实验室

- **项目编号**：`pikovsky-rabinovich-1981-chaos-lab--gem44p5--p14`（Batch `20261231-gem-44p5` / `P14`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

基于 Pikovsky & Rabinovich (1981) 隧道二极管非线性电路三维混沌方程的 RK4 交互可视化实验室，支持参数 α/β/γ 调节、相空间 3D 旋转投影与双轨线发散率监测（λ₁≈0.0977）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 通过（PASS）；verify_pr.py 验证 5/5 参数组轨线有界且最大 Lyapunov 指数 λ₁=0.0977 > 0，Node vm 校验通过。

## 权威参考（≥3）

- [A. S. Pikovsky & M. I. Rabinovich, Stochastic Oscillations in Dissipative Systems (Physica D, 1981)](https://www.sciencedirect.com/science/article/pii/016727898190004X)
- [J. C. Sprott, Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific, 2010)](https://sprott.physics.wisc.edu/elegchaos.htm)
- [Scholarpedia: Strange Attractors & Chaotic Circuits](http://www.scholarpedia.org/article/Attractor)
