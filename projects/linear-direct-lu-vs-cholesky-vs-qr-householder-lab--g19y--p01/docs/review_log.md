# Review & Remediation Log — P01 (linear-direct-lu-vs-cholesky-vs-qr-householder-lab--g19y--p01)

- **Batch**: `20261230-g19y`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将 Householder QR 改为隐式反射向量应用并向量化 Cholesky，消除显式 Q 构造带来的不公平计时开销。
- 补齐对称不定/非 SPD 矩阵拒绝检测与 MGS/CGS 正交性退化基准。
- 优化三联图图例与坐标轴，经 view_file 实图复验清晰可读。

## Post-Remediation Verification

在 κ₂(A)=10¹¹（n=48, 6 种子）下，LU-PP（7.04e-07）、Cholesky（7.27e-07）、Householder QR（1.48e-06）与 SciPy LAPACK（6.77e-07）均紧贴 κ·ε_mach 理论界；而 MGS QR（1.00e+04）与 CGS QR（3.89e+01）因正交性崩塌（‖QᵀQ−I‖_F 分别退化至 2.55e-06 与 1.28e+01，而 Householder QR 恒定在 5.83e-15）彻底失效。单线程 n=96 耗时：SciPy LAPACK 0.072 ms < 向量化 Cholesky 0.556 ms < LU-PP 1.154 ms < 隐式 Householder QR 1.888 ms ≪ MGS QR 8.497 ms；对称不定矩阵校验中 Cholesky 正确抛出 ValueError，LU-PP 与 Householder QR 误差分别为 1.83e-15 与 2.94e-15。
