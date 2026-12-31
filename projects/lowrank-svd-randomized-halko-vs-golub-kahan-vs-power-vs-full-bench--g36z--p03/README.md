# 低秩截断 SVD 四引擎基准台 (Halko rSVD vs Halko Power vs Golub-Kahan Lanczos vs Full SVD)

- **批次与槽位**：`20261231-g36z` / `P03`
- **类别**：`F`（探索研发：`True`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/benchmark.py`

## 项目简介

在单线程 BLAS、5 种子×5 重复与固定子空间维度 l=k+p=20 下，对比 Halko rSVD (q=0)、Halko Power (q=2)、Golub-Kahan Lanczos 与 Full np.linalg.svd 在指数衰减与代数衰减 (1/i) 奇异谱、N=128..512 下的超额截断误差与加速比。

## 核心机制与 V2 整改亮点

V2 统一 Lanczos 与 Halko 子空间维度 l=20、修复 Golub-Kahan 不变子空间提前收敛时正交性退化问题并增加 k>min(m,n) 校验；N=512 代数谱下 Golub-Kahan 与 Halko Power (q=2) 分别实现 23.7×/20.4× 加速且超额误差降至 7.30e-5/1.15e-4（Halko q=0 为 5.86e-2）。

## 快速运行与复验

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=. python3 src/benchmark.py
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：NumPy `linalg.svd` 仅做全量分解，SciPy `svds` 封装 ARPACK/PROPACK 但未与 Halko 随机化幂迭代在同子空间预算下对比指数谱与慢衰减代数谱的精度-速度拐点。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉检查**：`passed_real_png_visual_inspection`
- **整改结论**：R1 指出 V1 Lanczos l=24 与 Halko l=20 预算不对称；R2 指出 Golub-Kahan 不变子空间截断丢失正交性及 k 越界未校验；R3 指出 \times 断行与对数柱状图失真。V2 全部修复并复验通过。
