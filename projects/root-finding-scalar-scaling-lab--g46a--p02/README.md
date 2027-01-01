# 标量求根算法收敛与重根退化基准台 (Bisection vs Secant vs Newton-Raphson vs Brent-Dekker)

- **Batch / Slot**: `20270101-g46a` / `P02`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Entry Point**: `src/benchmark.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

在严格域容差 `xtol`（`ftol=0.0`）与关闭 GC 的 CPU 计时下，横评二分法、割线法、牛顿-拉夫逊法与 Brent-Dekker 混合法在光滑三次方程、指数超越方程及三重根 $(x-1.25)^3=0$ 上从 $10^{-3}$ 到 $10^{-13}$ 的耗时、迭代次数、`nfev` 与真实根误差。

## Core Mechanism & Verified V2 Results

V2 根治 V1 以 `|f(x)| <= tol` 提前退出导致三重根真实根误差达 3e-5 的 P0 缺陷（R1/R2/R3），改为独立 `xtol`/`ftol` 并用无下溢符号判定 `_same_sign`、有限值检查与割线零斜率异常保护，同时记录 `nfev`/`ndev`/`abs_err` 并为 Y 轴添加显式数字刻度 `[0.5, 1, 2, 5, 10, 20]`。严格 `xtol=1e-13` 实测：光滑三次方程牛顿法仅 1.182 µs（6 iter, err=0），三重根下二分法稳定 7.142 µs（45 iter, err=2.84e-14），而牛顿退化至线性 14.054 µs（74 iter），割线 18.588 µs（104 iter），Brent-Dekker 37.051 µs（90 iter）。

## Benchmark Visualization

![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- https://github.com/scipy/scipy
- https://github.com/boostorg/math
- https://github.com/mpmath/mpmath

**Gap Analysis**: 相较 SciPy `scipy.optimize.root_scalar` 与 Boost.Math 的 C/Fortran 实现（含 Halley/TOMS748），本项目以纯 Python 透明展示收敛阶退化与 `xtol` vs `ftol` 停止准则差异，尚未内置多根重数估计器。

## Adversarial Review & Verification

- **Review Coverage**: 3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **Review Summary**: R1/R2/R3 一致指出残差早停在三重根上造成 ~8 个数量级精度失真；R1 还发现 NaN/下溢/零斜率缺陷；R3 指出对数 Y 轴仅显示单一 10^0 刻度。V2 全部修复并通过 4/4 单测与 PNG 视觉复验。
- **Visual Verification**: `passed_real_png_visual_inspection`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
