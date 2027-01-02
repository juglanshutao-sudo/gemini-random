# 凸盒约束二次规划求解器病态性基准台 (Primal-Dual IPM vs OSQP-ADMM vs Restart-FISTA vs L-BFGS-B)

- **批次 / 槽位**: `20261230-g21a` / `P04`
- **分类**: `F` ｜ **探索研发**: `True` ｜ **真实需求**: `False`
- **入口**: `src/run_benchmark.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `passed_real_png_visual_inspection`

## 简介

在 Hessian 条件数 κ∈[10, 10⁴]（n=50, 10 种子）与维度 n∈[20, 100]（κ=100, 8 种子）上，采用统一非循环归一化投影梯度 KKT 残差对比原对偶内点法、过松弛 OSQP 风格 ADMM、自适应重启 FISTA 与 SciPy L-BFGS-B。

## 核心机制

移除 ADMM/FISTA 中耗时 O(n³) 的先知 eigvalsh 谱分解调参，改用幂迭代 Lipschitz 估计与中位对角启发式 ρ，并统一以直接 KKT 残差与收敛率诚实评估。

## V2 基准与测试结果

病态极端 κ=10⁴（n=50, 10 种子）下，Primal-Dual IPM 以 100% 收敛率、1.19 ms 中位耗时与 3.14×10⁻⁹ 归一化 KKT 残差全面领先；自适应重启 FISTA 亦达 100% 收敛（10.65 ms, KKT 9.51×10⁻⁸），快于 SciPy L-BFGS-B（13.62 ms, 90% 收敛, KKT 5.71×10⁻⁷）；无先知谱调参的 OSQP 风格 ADMM 仅 10% 收敛（72.29 ms, KKT 3.19×10⁻⁵）。n=100 扩展（κ=100）中 Restart-FISTA 最快（1.43 ms），优于 IPM（2.27 ms）、L-BFGS-B（2.64 ms）与 ADMM（8.52 ms）。

## V2 独立对抗评审整改摘要

- 重命名 solve_scipy_slsqp 为 solve_scipy_lbfgsb 消除名实不符。
- 移除先知 eigvalsh，FISTA 引入 O'Donoghue-Candès 自适应重启，ADMM 引入 α=1.6 过松弛。
- Panel B 改为非循环归一化 KKT 残差，Panel A/C 固定可读对数刻度并经 view_file 复验。

## 参考项目与文献

- https://convexoptimization.com/TOOLS/nocedal.pdf
- https://arxiv.org/abs/1711.08013
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.minimize.html
- https://docs.scipy.org/doc/scipy-1.18.0/reference/optimize.minimize-slsqp.html
- https://docs.scipy.org/doc/scipy-1.18.0/reference/optimize.minimize-trustconstr.html
- https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf
