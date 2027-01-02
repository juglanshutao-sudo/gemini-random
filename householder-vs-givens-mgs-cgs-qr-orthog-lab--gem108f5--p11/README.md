# Householder vs Givens/MGS/CGS QR 分解病态正交性与耗时对照实验

- **项目编号**：`householder-vs-givens-mgs-cgs-qr-orthog-lab--gem108f5--p11`
- **所属批次**：`20270102-gem-108f5`（P11 / 探索研发与统计对照实验）
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成 · 3 名独立评审）

## 项目简介

12 独立种子可复现实验（60×28 病态矩阵 κ∈{10⁴,10⁸,10¹²}）：验证 Householder 与 Givens 在 κ=10⁸ 时保持机器精度正交性（3.50e-15 / 3.76e-15），显著优于 MGS（3.98e-9, t=-175.38）与 CGS（1.48, 完全失正交）；因纯 Python 双重循环放大 Givens 耗时（12.95ms vs 0.87ms），严格判定官方结论为【有条件成立】。

## 官方实验结论

- **结论标签**：`有条件成立`
- **统计规范**：12 独立随机种子，双侧配对 t 检验（`df=11`, `t_crit=2.201`, `α=0.05`），完整原始数据见 `results.json`，三联图见 `benchmark_plot.png`。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：3 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用 3 名独立评审 MAJOR 修复：为 CGS/MGS 加入零范数保护与零方差 t 检验保护；补充 HH-vs-Givens 正交检验与 recon_err_std；诚实记录纯 Python 循环开销边界并将官方结论校准为【有条件成立】；重绘三联图以虚线空心方框区分 Givens 与 Householder 并补全误差棒。

## 权威参照

- [Golub & Van Loan (2013): Matrix Computations, 4th Edition (Chapter 5: Orthogonalization)](https://www.press.jhu.edu/books/title/10678/matrix-computations)
- [Trefethen & Bau (1997): Numerical Linear Algebra (Lectures 8–10)](https://epubs.siam.org/doi/book/10.1137/1.9780898719574)
- [Björck (1967): Solving linear least squares problems by Gram-Schmidt orthogonalization (BIT)](https://doi.org/10.1007/BF01934122)
