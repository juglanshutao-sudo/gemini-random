# 最优松弛 SOR vs Gauss-Seidel / Jacobi / 共轭梯度 2D Poisson 求解 12 种子探索实验

- **项目 ID**：`sor-gauss-seidel-vs-jacobi-cg-poisson-lab--gem63j6--p15`
- **所属批次**：`20261231-gem-63j6`（槽位 `P15`）
- **类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **官方实验结论**：`成立`

## 项目简介

在 16×16、24×24、32×32 三种二维离散 Poisson SPD 网格（tol=1e-6, 12 种子）上对比理论最优松弛因子红黑 SOR（ω_opt=2/(1+sin(π/(m+1)))）、Gauss-Seidel、Jacobi 与 Conjugate Gradient (CG)。SOR 较 GS 降迭代 7.82× / 11.31× / 14.79×（均 ≥4×, p<0.05），较 Jacobi 降 15.26× / 22.06× / 28.85×（均 ≥8×, p<0.05）；CG 在 32×32 网格上以 83.1 vs 104.0 迭代显著领先 SOR（t=-140.7136, p<0.05）。官方结论：成立。

## 实验可视化

![基准实验图表](./benchmark_plot.png)

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：3 名独立评审员（A/B/C）全部评 APPROVE：逐比特复现 12 种子迭代数、墙钟耗时与配对 t 检验；细节建议微调 Panel 3 中 7.8× 标注位置避开 8× 虚线，并在 results.json 显式披露各求解器残差检查步频（Jacobi 每 5 步、RB-SOR/GS 每 2 步、CG 每 1 步）。
- **V3**：已微调 Panel 3 标注偏移并在 results.json 新增 cadence_note，重跑实验并视觉复检 benchmark_plot.png 确认零重叠。官方结论保持“成立”。

## 参考资料

- [Young, D. M. (1954) — Iterative Methods for Solving Partial Difference Equations of Elliptic Type, Trans. AMS 76:92–111](https://www.ams.org/journals/tran/1954-076-01/S0002-9947-1954-0059635-7/)
- [Saad, Y. (2003) — Iterative Methods for Sparse Linear Systems (2nd ed.), SIAM](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
- [Shewchuk, J. R. (1994) — An Introduction to the Conjugate Gradient Method Without the Agonizing Pain, CMU](https://www.cs.cmu.edu/~quake-papers/painless-conjugate-gradient.pdf)
