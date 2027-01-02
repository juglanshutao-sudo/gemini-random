# 模逆与蒙哥马利批量求逆及 CRT 扩展性基准台 (Ext-GCD vs Binary Ext-GCD vs Fermat vs Montgomery Batch)

- **Batch / Slot**: `20270101-g46a` / `P01`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Entry Point**: `src/benchmark.py`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

在纯 Python 单线程 `time.process_time()`（关闭 GC）计时下，系统评测 64–2048 位素数模数下扩展欧几里得、二进制扩展 GCD、费马小定理幂模、内置 `pow(a,-1,p)`、蒙哥马利批量求逆（k=64）以及 2–16 个 64 位素数模数增量 CRT 重构的 CPU 中位数耗时与 IQR。

## Core Mechanism & Verified V2 Results

V2 补全 `crt_combine` 全模数合法性校验与 `modinv_fermat_prime` Miller-Rabin 素性检查（R1 P0/P1），补齐第 3 面板增量 CRT 重构基准并统一批量求逆输出列表构造以消除测量不对称（R2 P0/P1），提高 `min_loops=3` 并禁用计时区间 GC（R2/R3）。2048 位实测：Montgomery Batch (k=64) 均摊 28.262 µs/inv（IQR 0.046），较 C 内置 `pow(a,-1,p)`（221.916 µs/inv）快 7.85×，较纯 Python Extended GCD（334.946 µs/inv）快 11.85×；16 个 64 位素数（1024-bit 乘积）增量 CRT 仅 46.125 µs。

## Benchmark Visualization

![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- https://github.com/gmplib/gmp
- https://github.com/flintlib/flint
- https://github.com/sympy/sympy

**Gap Analysis**: 相较 GMP/FLINT 的 C/汇编底层多精度整数实现，本纯 Python 实验台聚焦算法级复杂度常数对比与可复现教学/选型基准，已覆盖单逆、蒙哥马利批量均摊与增量 CRT，但未实现 Garner 混合基 CRT 或汇编级 Montgomery REDC。

## Adversarial Review & Verification

- **Review Coverage**: 3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **Review Summary**: R1 发现 crt_combine 未校验 moduli[0] 且 modinv_fermat_prime 未检查素性；R2 指出标题含 CRT 但未评测 crt_combine 且批量循环存在测量不对称；R3 指出高耗时点 loops=1 与非 raw 字符串。V2 全部修复并通过 4/4 单测与三面板 PNG 视觉复验。
- **Visual Verification**: `passed_real_png_visual_inspection`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
