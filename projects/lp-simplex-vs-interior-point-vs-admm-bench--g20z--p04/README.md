# 线性规划求解器精度与病态鲁棒性基准台 (Two-Phase Simplex vs Mehrotra IPM vs ADMM vs SciPy HiGHS)

- **槽位 / 批次**: `P04` / `20261230-g20z`
- **分类**: `F` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在良态标准型 LP（10×25 至 40×100, 10 种子）与真实 SVD 谱病态 LP（κ=10⁴, 25×60, 10 种子）上，定量对比两阶段单纯形（真 Bland 反循环规则）、Mehrotra 预测-校正原对偶内点法、行平衡 ADMM 与 SciPy HiGHS 的单线程求解耗时、相对目标误差、可行性残差与收敛率。

## 核心机制

采用真实 SVD 奇异值谱构造 κ=10⁴ 病态约束矩阵（防止行缩放抵消病态性），两阶段单纯形实现 Phase I 不可行判定、人工变量退基、真 Bland 最小基变量下标破平局与向量化主元消元，所有求解器均如实回报收敛标志。

## V2–V3 实测结果与验收结论

10 种子单线程实测：40×100 良态 LP 上 Primal-Dual IPM 仅需 1.057 ms（相对目标误差 8.34×10⁻¹⁰, 可行性残差 2.60×10⁻¹¹, 100% 收敛），快于 SciPy HiGHS（6.169 ms）、向量化 Two-Phase Simplex（11.400 ms, 误差 2.07×10⁻¹⁴, 100% 收敛）与 ADMM（26.138 ms, 误差 2.14×10⁻⁴，800 步内未达 1e-5 严格收敛）；在真实 SVD 谱病态 LP（κ=10⁴, 25×60）下，Two-Phase Simplex（误差 6.04×10⁻¹⁴, feas 3.86×10⁻¹⁵, 3.31 ms）与 Primal-Dual IPM（误差 2.53×10⁻⁹, feas 2.89×10⁻¹¹, 0.894 ms）依然稳健，ADMM 目标误差为 3.60×10⁻⁵（feas 3.14×10⁻⁴, 18.63 ms）。

## V2 独立对抗评审整改摘要

- 修复三大自研求解器达到 max_iter 仍返回 success=True 的失实问题，并完善两阶段单纯形 Phase I 不可行检测、人工变量退基、真 Bland 离基规则与向量化行消元。
- 将病态基准从行缩放升级为真实 SVD 谱病态 κ=10⁴，种子增至 10 并记录 IQR 带与可行性残差。
- 合并 Panels A/B 图例至底部共享图例并收紧 Panel C 纵轴范围，经 view_file 实图复验彻底消除 V1 图例遮挡。

## 参考项目与文献

- https://www.rand.org/pubs/reports/R366.html
- https://epubs.siam.org/doi/10.1137/0802028
- https://web.stanford.edu/~boyd/papers/pdf/admm_distr_stats.pdf
- https://docs.scipy.org/doc/scipy-1.18.0/reference/optimize.linprog-highs.html
- https://ergo-code.github.io/HiGHS/dev/
