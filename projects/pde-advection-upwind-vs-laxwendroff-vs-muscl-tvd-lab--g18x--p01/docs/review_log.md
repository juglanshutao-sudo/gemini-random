# Review & Remediation Log — P01 (pde-advection-upwind-vs-laxwendroff-vs-muscl-tvd-lab--g18x--p01)

- **Batch**: `20261230-g18x`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将终点时间改为非整位移 T=0.37 消除数值格式偶合对齐偏差。
- 补齐 Spectral FFT 与三类限制器（Minmod/VanLeer/Superbee）的 ΔTV、过冲与单线程中位数耗时对比。
- 优化三联图图例排布与坐标标注，经 view_file 实图复验无遮挡、无裁切。

## Post-Remediation Verification

光滑高斯收敛阶实测：Lax-Wendroff 达到精确二阶（p=2.002, R²=0.9999），MUSCL-VanLeer p=1.753（R²=0.9999），Minmod p=1.600，Superbee p=1.526，Upwind p=0.954。间断方波（N=256）实测：MUSCL-Superbee（L2=0.0449, ΔTV=0.0, overshoot=0.0, 2.870 ms）以零振荡保持最锐利间断；Lax-Wendroff 出现显著色散振荡（ΔTV=0.9877, overshoot=0.1735）；Spectral FFT 虽仅耗时 0.018 ms（L2=0.0286），但吉布斯振荡高达 ΔTV=4.0544（Lax-Wendroff 的 4.1×，overshoot=0.1280）。
