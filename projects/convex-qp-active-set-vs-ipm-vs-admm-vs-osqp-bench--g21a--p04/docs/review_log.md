# Review & Remediation Log — P04 (convex-qp-active-set-vs-ipm-vs-admm-vs-osqp-bench--g21a--p04)

- **Batch**: `20261230-g21a`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 重命名 solve_scipy_slsqp 为 solve_scipy_lbfgsb 消除名实不符。
- 移除先知 eigvalsh，FISTA 引入 O'Donoghue-Candès 自适应重启，ADMM 引入 α=1.6 过松弛。
- Panel B 改为非循环归一化 KKT 残差，Panel A/C 固定可读对数刻度并经 view_file 复验。

## Post-Remediation Verification

病态极端 κ=10⁴（n=50, 10 种子）下，Primal-Dual IPM 以 100% 收敛率、1.19 ms 中位耗时与 3.14×10⁻⁹ 归一化 KKT 残差全面领先；自适应重启 FISTA 亦达 100% 收敛（10.65 ms, KKT 9.51×10⁻⁸），快于 SciPy L-BFGS-B（13.62 ms, 90% 收敛, KKT 5.71×10⁻⁷）；无先知谱调参的 OSQP 风格 ADMM 仅 10% 收敛（72.29 ms, KKT 3.19×10⁻⁵）。n=100 扩展（κ=100）中 Restart-FISTA 最快（1.43 ms），优于 IPM（2.27 ms）、L-BFGS-B（2.64 ms）与 ADMM（8.52 ms）。
