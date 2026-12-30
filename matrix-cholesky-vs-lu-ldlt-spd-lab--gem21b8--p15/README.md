# 探索研发：稠密对称正定 (SPD) 线性系统 Cholesky vs 主元 LU vs Bunch-Kaufman LDLᵀ 基准实验室

- **项目 ID**：`matrix-cholesky-vs-lu-ldlt-spd-lab--gem21b8--p15`
- **所属批次**：`20261230-gem-21b8`（槽位 `P15`）
- **分类**：E — 探索性算法与基准研究
- **定位与评审**：探索研发（3 名独立评审，官方结论：`成立`）
- **入口文件**：`spd_solver_lab.py`

## 项目简介

12 种子单线程 BLAS 可复现实验在良态（κ=10²）、中态（κ=10⁶）与病态（κ=10¹¹）稠密 SPD 线性系统（N=320）下对比 Cholesky（LLᵀ）、主元 LU 与真 O(N) 块对角回代 Bunch-Kaufman LDLᵀ 的求解延迟、后向残差与前向误差。

## 运行与验证

运行 `python3 spd_solver_lab.py --self-test` 或 `python3 spd_solver_lab.py` 复现 12 种子单线程 BLAS 基准与图表。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审精准定位 1 个 CRITICAL 测量污染（OpenBLAS 默认多线程调度导致 N=320 耗时 IQR 高达 69–101 ms，造成 V1 H1 假阴性）及 1 个 MAJOR 实现缺陷（solve_ldlt 对块对角矩阵 D 调用稠密 O(N³) np.linalg.solve(d, z)）；另建议补充前向误差对比。
- **V3**：在导入 NumPy/SciPy 前锁定单线程 BLAS（OPENBLAS/OMP/MKL_NUM_THREADS=1）并加入预热，将 LDLᵀ 中间求解重构为真 O(N) 1×1/2×2 块对角求解器并补齐前向误差统计，重跑 12 种子基准并视觉复核 V3 图表：Cholesky 耗时 IQR 由 69–101 ms 降至 0.06–0.13 ms，三区间加速比 1.50×/1.43×/1.63× 全部 ≥1.35×（H1 通过），κ=10¹¹ 后向残差 1.217e-16 12/12 <1e-12（前向误差 1.461e-6，H2 通过），官方结论由「部分成立」真实更新为「成立」。

## 权威参照

- [Golub & Van Loan (2013) — Matrix Computations (4th Edition, Ch. 4 SPD Systems)](https://www.press.jhu.edu/books/title/10678/matrix-computations)
- [Bunch & Kaufman (1977) — Some Stable Methods for Calculating Inertia and Solving Symmetric Linear Systems (Math. Comp.)](https://www.ams.org/journals/mcom/1977-31-137/S0025-5718-1977-0428694-0/)
- [LAPACK Users' Guide — Cholesky (DPOTRF) & Symmetric Indefinite (DSYTRF)](https://netlib.org/lapack/lug/)
