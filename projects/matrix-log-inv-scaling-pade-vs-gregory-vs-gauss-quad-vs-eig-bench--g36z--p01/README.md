# 主矩阵对数四算法基准台 (ISS-Padé [4/4] vs ISS-Gregory vs Gauss-Legendre vs Spectral eigh)

- **批次与槽位**：`20261231-g36z` / `P01`
- **类别**：`F`（探索研发：`True`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/benchmark.py`

## 项目简介

在单线程 BLAS、5 种子×5 重复计时与精确解析真值 Q diag(log λ) Q^T 下，系统对比 ISS-Padé [4/4]、ISS-Gregory (10)、Direct Gauss-Legendre (12) 与 Spectral eigh 在 κ∈[10, 10^5] 与 N∈[16, 64] 下的相对 Frobenius 误差、延迟与配对加速比。

## 核心机制与 V2 整改亮点

V2 改用精确解析特征谱构造真值、统一 ISS-Padé 与 ISS-Gregory 的缩放阈值 tol=0.25、补充非 SPD/奇异输入校验并验证 Spectral eigh 在 N=64/κ=10^3 达 15.0× 加速且 κ=10^5 下误差 1.36e-13，而 Direct Gauss-Legendre (12) 在无反缩放时 κ=10^5 误差飙升至 3.26e-1。

## 快速运行与复验

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=. python3 src/benchmark.py
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：SciPy 的 `scipy.linalg.logm` 聚焦通用复矩阵 Schur-Parlett 实现，NumPy 仅提供标量/特征值原语，Slycot 偏重控制论 Riccati/Lyapunov 求解；三者均未在同一条件数与维度网格上将 ISS-Padé、ISS-Gregory、无反缩放 Gauss-Legendre 与对称谱分解并排量化。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉检查**：`passed_real_png_visual_inspection`
- **整改结论**：R1 指出 V1 以有噪 scipy_logm 为真值、单次计时与不对称 tol；R2 指出 _inv_scale 静默丢弃非 SPD 虚部；R3 指出图标题 \times 渲染断行与 Panel D 标注裁切。V2 全面修复后重跑基准并通过 4 面板 PNG 视觉复验。
