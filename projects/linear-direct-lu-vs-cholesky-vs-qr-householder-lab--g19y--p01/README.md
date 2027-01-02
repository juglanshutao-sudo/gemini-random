# 稠密线性方程组直接求解器稳定性与正交性实验室 (LU-PP vs Cholesky vs Householder/MGS/CGS QR)

- **槽位 / 批次**: `P01` / `20261230-g19y`
- **分类**: `F` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在可控条件数矩阵 κ₂(A)∈[10¹, 10¹¹]（n=48, 6 种子）与维度扩展 n∈[24, 96] 单线程基准下，系统对比部分选主元 LU（LU-PP）、向量化 Cholesky、隐式反射 Householder QR、修正 Gram-Schmidt（MGS QR）、经典 Gram-Schmidt（CGS QR）与 SciPy LAPACK 的前向误差、正交性损失 ‖QᵀQ−I‖_F、非 SPD 防护及墙钟扩展指数。

## 核心机制

通过精确构造奇异值谱控制 κ₂(A)，并用隐式 Householder 反射向量与向量化 Cholesky 消除显式 O(n³) 矩阵构建偏差；同步验证对称不定矩阵下 Cholesky 的安全拒绝与 LU-PP/Householder QR 的 10⁻¹⁵ 级精度。

## V2–V3 实测结果与验收结论

在 κ₂(A)=10¹¹（n=48, 6 种子）下，LU-PP（7.04e-07）、Cholesky（7.27e-07）、Householder QR（1.48e-06）与 SciPy LAPACK（6.77e-07）均紧贴 κ·ε_mach 理论界；而 MGS QR（1.00e+04）与 CGS QR（3.89e+01）因正交性崩塌（‖QᵀQ−I‖_F 分别退化至 2.55e-06 与 1.28e+01，而 Householder QR 恒定在 5.83e-15）彻底失效。单线程 n=96 耗时：SciPy LAPACK 0.072 ms < 向量化 Cholesky 0.556 ms < LU-PP 1.154 ms < 隐式 Householder QR 1.888 ms ≪ MGS QR 8.497 ms；对称不定矩阵校验中 Cholesky 正确抛出 ValueError，LU-PP 与 Householder QR 误差分别为 1.83e-15 与 2.94e-15。

## V2 独立对抗评审整改摘要

- 将 Householder QR 改为隐式反射向量应用并向量化 Cholesky，消除显式 Q 构造带来的不公平计时开销。
- 补齐对称不定/非 SPD 矩阵拒绝检测与 MGS/CGS 正交性退化基准。
- 优化三联图图例与坐标轴，经 view_file 实图复验清晰可读。

## 参考项目与文献

- https://epubs.siam.org/doi/book/10.1137/1.9781421407944
- https://epubs.siam.org/doi/book/10.1137/1.9780898718027
- https://epubs.siam.org/doi/book/10.1137/1.9781611977165
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.solve.html
- https://docs.scipy.org/doc/scipy-1.16.2/tutorial/linalg.html
