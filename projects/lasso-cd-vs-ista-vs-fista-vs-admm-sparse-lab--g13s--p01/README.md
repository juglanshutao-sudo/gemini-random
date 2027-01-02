# Lasso 稀疏优化求解器对比实验室 (CD vs ISTA vs FISTA-Restart vs ADMM)

- **批次 / 槽位**: `20261230-g13s` / `P01`
- **类别 / 标签**: `F` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

在统一单线程 BLAS 条件下，对 Lasso 稀疏回归的 5 种经典一阶/分裂优化求解器（循环坐标下降 CD、ISTA、FISTA、O'Donoghue-Candès 自适应重启 FISTA-Restart、Woodbury 缓存 Cholesky ADMM）开展跨特征相关性与高维 p>n 场景的严格收敛速度与开销基准实验。

## 核心机制

基于 KKT 次梯度残差认证的无偏最优值 f*，统一计入 Gram/Lipschitz/Cholesky 预计算时间（setup-inclusive）测量达到目标对偶/函数间隙 1e-5 的端到端墙钟耗时，并在强相关（r=0.92）与高维（p=400, n=120）场景追踪未收敛（DNC）截断状态。

## V2–V3 实测结果与验收结论

单线程 BLAS（OMP_NUM_THREADS=1, 6 seeds, 目标间隙 1e-5，含预计算 setup 时间）实测：在高维 p=400, n=120 场景下，FISTA-Restart 中位耗时 2.352ms（setup 0.459ms）、ADMM 2.670ms（setup 0.486ms）、FISTA 3.516ms、ISTA 8.604ms（6/6 收敛）、纯 Python 循环 CD 12.907ms；在强特征相关 r=0.92（n=200, p=120）场景下，ISTA 达到迭代上限未收敛（0/6，图表以空心 DNC 标记区分），ADMM（2.848ms）与 FISTA-Restart（4.011ms）显著领先普通 FISTA（5.696ms）与 CD（12.026ms）。

## V2 独立对抗评审整改摘要

- 修复计时公平性：将所有求解器的 Gram 矩阵、Lipschitz 常数与 Cholesky 分解预计算耗时完整计入端到端墙钟时间，消除 ADMM/FISTA 预热隐藏优势。
- 引入 KKT 次梯度残差认证的无偏最优目标值 f*，并新增未收敛（DNC）追踪字段与空心标记，避免将撞上限的 ISTA 误判为快速收敛。
- 视觉复验修复 Panel 3 标题右边缘裁切问题，重新运行基准并经 view_file 二次视觉核验通过。

## 参考项目与文献

- https://academic.oup.com/jrsssb/article/58/1/267/7027929
- https://epubs.siam.org/doi/10.1137/080716542
- https://arxiv.org/abs/1204.3982
- https://web.stanford.edu/~boyd/papers/pdf/admm_distr_stats.pdf
- https://www.jstatsoft.org/v33/i01/
- https://github.com/mathurinm/celer
- https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Lasso.html
