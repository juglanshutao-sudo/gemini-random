# Review & Remediation Log — P01 (lasso-cd-vs-ista-vs-fista-vs-admm-sparse-lab--g13s--p01)

- **Batch**: `20261230-g13s`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复计时公平性：将所有求解器的 Gram 矩阵、Lipschitz 常数与 Cholesky 分解预计算耗时完整计入端到端墙钟时间，消除 ADMM/FISTA 预热隐藏优势。
- 引入 KKT 次梯度残差认证的无偏最优目标值 f*，并新增未收敛（DNC）追踪字段与空心标记，避免将撞上限的 ISTA 误判为快速收敛。
- 视觉复验修复 Panel 3 标题右边缘裁切问题，重新运行基准并经 view_file 二次视觉核验通过。

## Post-Remediation Verification

单线程 BLAS（OMP_NUM_THREADS=1, 6 seeds, 目标间隙 1e-5，含预计算 setup 时间）实测：在高维 p=400, n=120 场景下，FISTA-Restart 中位耗时 2.352ms（setup 0.459ms）、ADMM 2.670ms（setup 0.486ms）、FISTA 3.516ms、ISTA 8.604ms（6/6 收敛）、纯 Python 循环 CD 12.907ms；在强特征相关 r=0.92（n=200, p=120）场景下，ISTA 达到迭代上限未收敛（0/6，图表以空心 DNC 标记区分），ADMM（2.848ms）与 FISTA-Restart（4.011ms）显著领先普通 FISTA（5.696ms）与 CD（12.026ms）。
