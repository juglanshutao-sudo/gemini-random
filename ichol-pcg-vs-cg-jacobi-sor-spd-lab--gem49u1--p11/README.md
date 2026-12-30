# 不完全 Cholesky IC(0) 预处理 CG vs 无预处理 CG、Jacobi-PCG 与 SOR 稀疏 SPD 探索实验

- **项目编号**：`ichol-pcg-vs-cg-jacobi-sor-spd-lab--gem49u1--p11`（批次 `20261231-gem-49u1` · 槽位 `P11`）
- **类别**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3） · 独立评审数：3

## 简介
在 20×20（N=400）稀疏二维椭圆 PDE 对称正定系统（3 工况 × 12 种子 4901..4912，留出种子 4900 调优 SOR ω）上对比 IC(0)-PCG、Jacobi-PCG、CG 与 SOR。官方结论：有条件成立（R1/R2 工作量较 Jacobi 降 38.1%/79.8%、较 SOR 降 53.1%/79.0%，但 R3 强对角占优下仅降 7.55%）。

## 探索实验官方结论
- **官方结论标签**：**有条件成立**（12 种子 `4901..4912`，配对 $t$ 检验 `df=11, t_crit=2.201`）
- **结果数据与图表**：`results.json`、`benchmark_plot.png`（已视觉复验无遮挡）

## V3 评审修复与验证记录
采纳 3 名独立评审意见：移除 SOR 计时区内重复 CSR 构造、计入 SOR 每 2 步残差 matvec（1.5*it）、记录 IC(0) 对角平移触发次数（3 工况均为 0/12）、补齐 IC(0)-PCG vs SOR 配对 t 检验并对 R3 设 15% 效应量门槛，结论严谨定级为有条件成立。

## 权威参照
- [Meijerink & van der Vorst (1977) — An Iterative Solution Method for Linear Systems of Which the Coefficient Matrix is a Symmetric M-Matrix](https://doi.org/10.1090/S0025-5718-1977-0438681-4)
- [Saad — Iterative Methods for Sparse Linear Systems (2nd ed.)](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
- [Golub & Van Loan — Matrix Computations (4th ed.)](https://jhupbooks.press.jhu.edu/title/matrix-computations)
