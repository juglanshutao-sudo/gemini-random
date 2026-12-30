# Sprott Case E 极简五项混沌吸引子 3D 实验室 (`P09`)

- **批次**：`20261230-gem-23d0` · **类别**：`F` (非线性动力学与混沌模拟) · **入口**：`index.html`
- **独立评审数**：1 · **状态**：已完成 (`V3`)

## 简介

Sprott (1994) Case E 极简二次混沌流（dx=yz, dy=x²-y, dz=1-ax）3D 交互相空间实验室，采用 RK4 积分与微扰双轨发散可视化，提供经 31 点全区间扫描验证的有界参数滑块 a∈[3.5, 5.0]。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #3 在 a∈[3.50, 5.00] 全部 31 个滑块点上执行 50,000 步 RK4 验证，0 发散，经典 a=4.0 下 max_radius=5.5971、chaos_max_div=7.3985，不动点与散度 -1 全部精确（PASS）。
- **V3 修复与复验**：保留 verify_sprott_e.py 数值验证器与 3D 交互界面，完成元数据与目录归档。

## 权威参照

- [J. C. Sprott (1994) — Some simple chaotic flows (Phys. Rev. E 50, R647)](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [J. C. Sprott — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaostsa/)
- [Scholarpedia — Sprott Systems](http://www.scholarpedia.org/article/Chaos)
