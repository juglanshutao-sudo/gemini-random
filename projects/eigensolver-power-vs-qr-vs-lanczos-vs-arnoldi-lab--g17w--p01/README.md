# 对称与非对称矩阵特征值求解器数值稳定性实验室 (Power vs Wilkinson QR vs Lanczos vs Arnoldi)

- **批次 / 槽位**: `20261230-g17w` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

对比幂迭代紧缩（Power Deflation）、Householder 三对角化 + Givens 隐式 Wilkinson-Shift QR、无重正交 Lanczos、全重正交 Lanczos、全重正交 Arnoldi 以及 SciPy eigsh/eigh 在良分离谱、紧簇顶特征值、几何病态谱（κ=1e6）与非对称复谱上的相对误差、正交性崩溃（||Q^T Q - I||_F）与单线程耗时扩展。

## 核心机制

将 QR 升级为 O(n²) 隐式 Givens Wilkinson 位移与防溢出 hypot 旋转，补齐非对称矩阵全重正交 Arnoldi 求解器，引入相对容差 breakdown 判定与跨 8 种子中位数/IQR 统计，清晰复现无重正交 Lanczos 在 m=20 即发生 1e-13→0.505 的正交性雪崩。

## V2–V3 实测结果与验收结论

单线程 8 种子（n=100, k=5, m=40）实测：Well-Separated 下 Lanczos (Reorth) 误差 4.8e-16（0.79 ms），而 Lanczos (Plain) 因鬼特征值误差高达 1.154（正交性 ||Q^T Q - I||_F 在 m=10→20→60 从 6.1e-13 崩溃至 0.505→5.66，而全重正交始终保持 1.0e-15→2.6e-15）；Clustered Top 下 Wilkinson QR (3.4e-15) 与 SciPy eigsh (3.7e-15) 保持机器精度，固定 m=40 Krylov 误差 0.0134；非对称矩阵全重正交 Arnoldi 实测相对误差 3.55e-15。

## V2 独立对抗评审整改摘要

- 补齐缺失的全重正交 Arnoldi 非对称求解器，并将稠密 QR 升级为 O(n²) Householder 三对角 + Givens 隐式 Wilkinson 位移（采用 hypot 防 1e160 溢出与内部子对角紧缩）。
- 修复 Power 迭代符号对齐与 Lanczos 无量纲 breakdown 判定，加入 SciPy eigsh (ARPACK) 同预算对照。
- 重构三联图布局：Panel A 改用共享底部图例与 IQR 误差棒消除遮挡，Panel C 改用双对数坐标与幂律斜率标注，经 view_file 实图复验无遮挡。

## 参考项目与文献

- https://nvlpubs.nist.gov/nistpubs/jres/045/jresv45n4p255_a1b.pdf
- https://academic.oup.com/comjnl/article-abstract/4/3/265/380632
- https://www.press.jhu.edu/books/title/10678/matrix-computations
- https://epubs.siam.org/doi/book/10.1137/1.9781611977165
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.eigh.html
