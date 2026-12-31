# 对称特征值四求解器谱隙与收敛基准台 (Power vs Shifted Inverse vs Rayleigh Quotient vs Wilkinson QR)

- **批次与槽位**: `20270101-g41b` / `P03`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 1. 项目概述
在单线程 BLAS、5 种子×谱隙 gap∈[0.02,0.35] 与维度 N∈[15,80] 下，以统一相对残差 tol=1e-10 对比幂迭代、Cholesky 预分解位移反迭代、主特征值引导瑞利商迭代与 Householder 三对角化+主动降阶 Wilkinson QR 迭代的迭代次数、精度与延迟。

## 2. 核心机制与 V2 实测结果
V2 彻底修复 V1 的三项 P0 算法缺陷：为 QR 迭代补齐 Householder 三对角化与主动块降阶（40/40 全部收敛，N=40 gap=0.05 仅 80 次迭代、误差 3.55e-15）；为反迭代引入 Cholesky 单次预分解 + 奇异位移 SVD 零空间回退并改用非神谕 5% 上界位移 10.5；为瑞利商迭代加入零范数保护与主特征盆地预热（40/40 全部收敛至主特征值，gap=0.05 仅 3 次迭代、0.2284 ms [0.1554, 0.2695]、误差 5.33e-15，较反迭代 0.8621 ms 快 3.8x、较幂迭代 4.5520 ms 快 19.9x）。

## 3. 参照项目与真实需求证据
### 参照项目
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

### 真实需求证据
- 无（非实用需求类目）

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **评审与整改摘要**: R1/R2/R3 共同揪出 V1 中瑞利商收敛至内部特征值（误差 1.5–4.4）、QR 缺少降阶 40/40 未收敛、反迭代每步重复 O(n^3) 求解、零矩阵 NaN 及 n=2 忽略 gap 等核心缺陷。V2 逐项重构后四法 160/160 全数收敛至 1e-14 精度，图表视觉复验清晰无遮挡。
- **视觉/静态验证**: `passed_real_png_visual_inspection`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
