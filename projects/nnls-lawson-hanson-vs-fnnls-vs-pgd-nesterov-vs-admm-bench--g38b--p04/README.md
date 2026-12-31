# 非负最小二乘 NNLS 四求解器基准台 (Lawson-Hanson vs FNNLS vs FISTA-NNLS vs ADMM-NNLS)

- **批次 / 槽位**: `20261231-g38b` / `P04`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 简介
在单线程 BLAS、5 种子、维数 n∈[32, 192] 与正规方程条件数 κ(A^T A)∈[10, 10^4] 下，系统对比 Lawson-Hanson (SciPy)、Bro-De Jong FNNLS、重启 FISTA-NNLS 与 Cholesky-ADMM 的耗时缩放与归一化 KKT 最优性残差。

## 核心机制与 V2 整改实测
V2 修正条件数标签为 κ(A^T A)、改用随机初始向量幂迭代避免 FISTA 错过反对称主特征向量、加入 x[neg]-s[neg]==0 与 n==0 边界保护，并用非对称 [Q25, Q75] 误差棒消除对数轴下探；实测 n=192, κ(A^T A)=10² 下 ADMM (3.276 ms, KKT 1.16e-9) 与 FISTA (3.278 ms, KKT 1.96e-9) 较 SciPy Lawson-Hanson (35.5 ms, KKT 3.22e-16) 快 10.8×；而在病态 κ(A^T A)=10⁴ (n=96) 下，Lawson-Hanson 以 5.438 ms 与 4.25e-16 残差同时击败 FISTA (9.249 ms) 与 ADMM (22.19 ms)。

![Benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**: SciPy 仅提供经典 Lawson-Hanson 活动集求解器，未覆盖良态大规模下显著更快的一阶/分裂法（FISTA/ADMM）及高条件数下的相变阈值；本基准台给出精确的相变边界与 KKT 精度实测。

## 独立对抗评审摘要
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉检查**: `passed_real_png_visual_inspection`
- **结论**: R1 指出 κ(A^T A) 被误标为 κ(A)；R2 指出 FISTA 固定全 1 幂迭代在反对称主特征向量下低估 Lipschitz 常数导致发散，且缺少除零/空维保护；R3 指出 Panel C 对数轴对称误差棒下探溢出与 Panel D 标签越界。V2 全部修复并通过 V2 视觉复验。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
