# 探索研发：QR 分解 CGS vs MGS vs Householder vs Givens 病态正交损失实验室

- **项目 ID**：`qr-householder-vs-gram-schmidt-lab--gem18e5--p12`
- **所属批次**：`20261230-gem-18e5`（槽位 `P12`）
- **类别**：`E` — 探索性算法与基准研究
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`3`
- **探索研发官方结论**：**`成立`**

## 项目简介

12 种子可复现数值线性代数实验，在良态（κ=10）与病态（κ=10^10）矩阵上量化对比经典 Gram-Schmidt (CGS)、修正 Gram-Schmidt (MGS)、Householder 反射与 Givens 旋转的 ||Q^TQ-I||_F 正交损失。

## 使用与验证

运行 `python3 qr_stability_lab.py --self-test` 校验重构与正交性，运行 `python3 qr_stability_lab.py` 复现 12 种子基准与对数坐标对比图。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审一致确认官方结论「成立」：H1 良态矩阵四算法最大平均正交误差 3.5415e-15（≤1e-12 通过）；H2 病态 κ=10^10 时 CGS 正交性彻底崩溃至 4.997（>1e-2），MGS 退化至 2.8042e-07（比 CGS 优 1.782e7×），而 Householder (3.4576e-15) 与 Givens (3.1764e-15) 保持机器精度（较 CGS 优 1.445e15×）。同时建议提高对数图纵轴上限避免顶部标注贴边并增加 R[j,j]==0 除零守卫。
- **V3**：将对数图 ylim 上限抬升至 60.0、补齐 R[j,j]==0 守卫与单种子 max_orth_err 统计，重跑 12 种子基准并视觉确认 benchmark_plot.png 无裁切。

## 权威参照（≥3）

- [Golub & Van Loan (2013) — Matrix Computations (4th ed., Chapter 5)](https://www.press.jhu.edu/books/title/10678/matrix-computations)
- [Trefethen & Bau (1997) — Numerical Linear Algebra (Lectures 7–10)](https://my.siam.org/Store/Product/viewproduct/?ProductId=950)
- [Å. Björck (1967) — Solving Linear Least Squares Problems by Gram-Schmidt Orthogonalization (BIT)](https://link.springer.com/article/10.1007/BF01934122)
