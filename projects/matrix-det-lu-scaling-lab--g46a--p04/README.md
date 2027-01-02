# 矩阵行列式浮点分解与无分数精确整数算法基准台 (LU Pivot vs Bareiss Exact vs QR Householder vs Cholesky)

- **Batch / Slot**: `20270101-g46a` / `P04`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Entry Point**: `src/benchmark.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

在 $n=8..64$ 对称正定（严格对角占优）与一般稠密整数矩阵上，实测部分主元 LU、Bareiss 无分数精确整数消元、Householder QR 与 Cholesky 分解的 CPU 耗时与相对精确解误差。

## Core Mechanism & Verified V2 Results

V2 修复 `det_cholesky_spd` 未验证对称性导致非对称矩阵静默输出错误行列式的 P0 漏洞（R1），修复 `det_bareiss_exact` 静默截断浮点数与 `det_qr_householder` 极端尺度溢出（改用 `math.hypot`）（R1 P2），并在基准数据中逐点记录 `exact_det_bits` 与各浮点方法相对 Bareiss 的 `rel_err`（R2 P0）；同时通过真实视觉复验捕获并修复 X 轴 `\times` 转义缺损。$n=64$ SPD（436-bit 精确值）实测：Cholesky 2.189 ms（`rel_err=1.88e-16`），LU 2.544 ms（`9.40e-16`），QR 7.471 ms（`1.07e-14`），Bareiss 16.942 ms（`0.00` 零误差）。

## Benchmark Visualization

![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- https://github.com/numpy/numpy
- https://github.com/sympy/sympy
- https://github.com/flintlib/flint

**Gap Analysis**: 相较 NumPy/LAPACK 的 BLAS3 分块实现与 FLINT 的多模数 CRT 整数行列式，本纯 Python 实验台清晰量化了 BigInt 位宽膨胀对 Bareiss 常数项的影响以及 IEEE-754 精度边界，未实现 log-det 溢出保护接口。

## Adversarial Review & Verification

- **Review Coverage**: 3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **Review Summary**: R1 捕获 Cholesky 缺对称性校验（P0）、Bareiss 截断浮点与 QR 范数溢出；R2 指出需记录相对误差与精确位宽并提高 min_loops；V2 视觉复验还捕获并修复了 X 轴 LaTeX 转义问题。4/4 单测通过。
- **Visual Verification**: `passed_real_png_visual_inspection`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
