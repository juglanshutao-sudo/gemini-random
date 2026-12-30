# Arnoldi Krylov 矩阵指数作用 exp(tA)v vs 缩放泰勒与 RK4 探索实验

- **项目编号**：`arnoldi-krylov-expm-action-lab--gem43n4--p15`（Batch `20261231-gem-43n4` / `P15`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在 ≤16 次矩阵向量乘（matvec）公平预算下，对比双正交化 Arnoldi Krylov 与 3 个真正互异的基线（2×8 缩放泰勒、16 阶直接泰勒、4 步 RK4）在对流主导与反对称振荡算子上的相对误差（12 种子，0/12 截断）。

## 探索实验官方结论

- **官方结论标签**：`成立`（`SUPPORTED`）
- **统计依据**：Under <=16-matvec parity (n=80; noting Arnoldi orthogonalization/expm(tH) overhead pays off primarily for large sparse n >> m), Arnoldi Krylov wins 3/3 distinct baselines on advection-dominated operators and 3/3 on skew-symmetric oscillatory operators.
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审致命发现将代数等价于 4 步 RK4 的 4×4 缩放泰勒替换为真正独立的 2×8 缩放泰勒（并在自测中断言二者差异 >1e-4），放宽 happy-breakdown 的 matvecs<=budget 断言，并诚实记录小规模 n=80 下 expm(tH) 开销边界；双区间均 3/3 显著胜出且 0 截断，结论为「成立」。

## 权威参考（≥3）

- [Y. Saad, Analysis of Some Krylov Subspace Approximations to the Matrix Exponential Operator (SIAM J. Numer. Anal., 1992)](https://epubs.siam.org/doi/10.1137/0729014)
- [A. H. Al-Mohy & N. J. Higham, Computing the Action of the Matrix Exponential (SIAM J. Sci. Comput., 2011)](https://epubs.siam.org/doi/10.1137/100788860)
- [SciPy Documentation: scipy.linalg.expm](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.expm.html)
