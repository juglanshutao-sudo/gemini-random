# Malasoma（2000）奇偶对称最小三阶混沌急动动力学实验室

- **项目编号**：`malasoma-2000-jerk-chaos-lab--gem45q6--p09`（Batch `20261231-gem-45q6` / `P09`）
- **分类**：A — 交互式数学/几何/混沌可视化工作室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

基于 J.-M. Malasoma (2000) 奇偶对称最小混沌急动方程 ẋ=y, ẏ=z, ż=−αz+xy²−x 的 RK4 交互相空间实验室，支持安全混沌窗口 α∈[2.035, 2.08] 调节、3D 投影旋转与 Lyapunov 指数验证（λ₁≈0.0591）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 通过（PASS）；verify_malasoma.py 复验安全窗口 [2.035, 2.08] 内 5/5 参数组轨线有界（maxabs<=3.974）且 α=2.05 时 λ₁=0.0591 > 0。

## 权威参考（≥3）

- [J.-M. Malasoma, What is the simplest dissipative chaotic jerk equation which is parity invariant? (Physics Letters A, 2000)](https://www.sciencedirect.com/science/article/pii/S0375960100000189)
- [J. C. Sprott, Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific, 2010)](https://sprott.physics.wisc.edu/elegchaos.htm)
- [S. H. Strogatz, Nonlinear Dynamics and Chaos (CRC Press)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
