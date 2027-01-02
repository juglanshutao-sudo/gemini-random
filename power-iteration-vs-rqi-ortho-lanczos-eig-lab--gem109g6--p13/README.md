# 幂迭代 vs 瑞利商迭代/正交子空间迭代/Lanczos 主特征对收敛对照实验

- **项目 ID**: `power-iteration-vs-rqi-ortho-lanczos-eig-lab--gem109g6--p13`
- **批次 / 槽位**: `20270102-gem-109g6` / `P13`
- **类别**: `D` (探索研发与统计对照实验)
- **入口文件**: `experiment.py`
- **独立评审人数**: `3`
- **官方实验结论**: `有条件成立`
- **当前阶段**: `V3 (已完成)`

## 项目概述

12 独立种子窄谱隙对照实验（N=40 对称矩阵，谱隙 Δ∈{0.30,0.05,0.005}，残差 1e-8）：在 Δ=0.005 时双遍 MGS 重正交 Lanczos 仅 29.6 次迭代即 100% 命中主特征对，显著优于触顶失效的幂迭代（1500 次上限、0% 命中，t=3529.00）与正交迭代（101.2 次，100% 命中）；5 步预热 RQI 虽仅需 9.6 次迭代但主特征对命中率跌至 8.3%。官方结论：【有条件成立】。

## 实验基准图表

![Benchmark Plot](./benchmark_plot.png)

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用 3 名独立评审修复：消除 ortho_iteration 中冗余 A@Q 矩阵乘法；将 Lanczos 升级为双遍 MGS 完全重正交；在图表与 results.json 中显式标注 Power 1500 次右截断（CAP）及 RQI 窄谱隙吸引盆偏移命中率。

## 权威参照

- [Golub & Van Loan (2013): Matrix Computations, 4th Ed. (Chapters 8–10)](https://www.press.jhu.edu/books/title/10678/matrix-computations)
- [Parlett (1998): The Symmetric Eigenvalue Problem (SIAM Classics)](https://epubs.siam.org/doi/book/10.1137/1.9781611971163)
- [Lanczos (1950): An Iteration Method for the Solution of the Eigenvalue Problem (JRNBS)](https://nvlpubs.nist.gov/nistpubs/jres/045/jresv45n4p255_A1b.pdf)
