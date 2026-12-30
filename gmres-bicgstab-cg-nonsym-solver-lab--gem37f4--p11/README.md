# 非对称线性方程组 Krylov 求解器（GMRES/BiCGSTAB/NormalEq-CG/Richardson）12 种子对照实验室

- **项目 ID**：`gmres-bicgstab-cg-nonsym-solver-lab--gem37f4--p11`
- **所属批次**：`20261231-gem-37f4`（槽位 `P11`，类别 `D` — 探索研发与对照基准实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立只读评审员

## 项目简介
在 12 个随机种子生成的 40×40 强非对称斜移矩阵（均值 cond(A)=2.29）上对照 4 种迭代求解器至 1e-6 相对残差。V3 修正精确 MatVec 计数后：GMRES 仅需 19.25 次矩阵向量乘，显著优于 BiCGSTAB（26.92, t=-23.000）与 NormalEq-CG（29.67, t=-36.222），Richardson 为 110.25。官方结论：成立。

## 探索实验结论
- **官方结论标签**：`成立`
- **独立评审人次**：3 名独立只读评审员
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 3 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：3 名独立评审确认统计公式与成立结论无误，同时指出初始 x=0 时冗余计入 1 次 A@0 且 NormalEq-CG 循环内未计残差校验乘法；V3 改为 x=0 零初始化乘法并递推更新残差 res-=alpha*Ap，重跑 12 种子实验并视觉复核图表（GMRES 19.25 vs BiCGSTAB 26.92, t=-23.000；vs NormalEq-CG 29.67, t=-36.222），结论稳健成立。

## 权威参照
- [Saad, Y. & Schultz, M. H. (1986) — GMRES: A Generalized Minimal Residual Algorithm, SIAM J. Sci. Stat. Comput.](https://epubs.siam.org/doi/10.1137/0907058)
- [van der Vorst, H. A. (1992) — Bi-CGSTAB: A Fast and Smoothly Converging Variant of Bi-CG, SIAM J. Sci. Stat. Comput.](https://epubs.siam.org/doi/10.1137/0913035)
- [Saad, Y. (2003) — Iterative Methods for Sparse Linear Systems (2nd Ed.)](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
