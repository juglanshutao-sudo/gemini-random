# Review & Remediation Log — P01 (eigensolver-power-vs-qr-vs-lanczos-vs-arnoldi-lab--g17w--p01)

- **Batch**: `20261230-g17w`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 补齐缺失的全重正交 Arnoldi 非对称求解器，并将稠密 QR 升级为 O(n²) Householder 三对角 + Givens 隐式 Wilkinson 位移（采用 hypot 防 1e160 溢出与内部子对角紧缩）。
- 修复 Power 迭代符号对齐与 Lanczos 无量纲 breakdown 判定，加入 SciPy eigsh (ARPACK) 同预算对照。
- 重构三联图布局：Panel A 改用共享底部图例与 IQR 误差棒消除遮挡，Panel C 改用双对数坐标与幂律斜率标注，经 view_file 实图复验无遮挡。

## Post-Remediation Verification

单线程 8 种子（n=100, k=5, m=40）实测：Well-Separated 下 Lanczos (Reorth) 误差 4.8e-16（0.79 ms），而 Lanczos (Plain) 因鬼特征值误差高达 1.154（正交性 ||Q^T Q - I||_F 在 m=10→20→60 从 6.1e-13 崩溃至 0.505→5.66，而全重正交始终保持 1.0e-15→2.6e-15）；Clustered Top 下 Wilkinson QR (3.4e-15) 与 SciPy eigsh (3.7e-15) 保持机器精度，固定 m=40 Krylov 误差 0.0134；非对称矩阵全重正交 Arnoldi 实测相对误差 3.55e-15。
