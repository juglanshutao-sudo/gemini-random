# 共轭梯度法 (CG) vs 最速下降/阻尼 Jacobi/SOR 对称正定线性系统对照实验

- **项目 ID**: `conjugate-gradient-vs-sd-jacobi-sor-spd-lab--gem109g6--p11`
- **批次 / 槽位**: `20270102-gem-109g6` / `P11`
- **类别**: `D` (探索研发与统计对照实验)
- **入口文件**: `experiment.py`
- **独立评审人数**: `3`
- **官方实验结论**: `成立`
- **当前阶段**: `V3 (已完成)`

## 项目概述

12 独立种子可复现实验（N=60 对称正定矩阵 κ∈{10,100,1000}，残差阈值 1e-6）：在 κ=1000 时 CG 均值 75.4 次迭代（100% 收敛，0.51ms），显著优于最速下降 SD（2903.7 次，收敛率 33%，t=63.51）与逐轮校验的 SOR(ω=1.25)（547.3 次，t=24.27）；阻尼 Jacobi 在 κ≥100 时发散（0% 收敛）。官方结论：【成立】。

## 实验基准图表

![Benchmark Plot](./benchmark_plot.png)

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用 3 名独立评审修复：将 SOR 收敛判据改为每轮精确检测以对齐迭代公平性；新增可达的「已否证」分支；在三联图中对发散的 DampedJacobi 施加斜线帽与 DIV 标注并标注 SD 右截断收敛率；在 results.json 中记录 SOR Python 行循环耗时与 SD 右截断方法学说明。

## 权威参照

- [Hestenes & Stiefel (1952): Methods of Conjugate Gradients for Solving Linear Systems (JRNBS)](https://nvlpubs.nist.gov/nistpubs/jres/049/jresv49n6p409_A1b.pdf)
- [Shewchuk (1994): An Introduction to the Conjugate Gradient Method Without the Agonizing Pain](https://www.cs.cmu.edu/~quake-papers/painless-conjugate-gradient.pdf)
- [Saad (2003): Iterative Methods for Sparse Linear Systems, 2nd Ed. (SIAM)](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
