# 半素数分解四算法体制对比基准台 (Trial 6k±1 vs Fermat vs Pollard Floyd vs Brent Batch)

- **批次与槽位**：`20270101-g44e` / `P02`（分类 `F`）
- **入口文件**：`src/benchmark.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **视觉检查状态**：`passed_real_png_visual_inspection`

## 项目概述

在均衡半素数（p, q ~ sqrt(N)）与近因子半素数（|p - q| <= 64）两种体制下，以单线程 CPU 时间评测 6k±1 试除法、费马平方差、Pollard Rho（Floyd）与 Pollard Rho（Brent 批量 GCD）在 20–44 比特区间的真实扩展规律。

## 核心机制与 V2 整改亮点

V2 修复 `factor_pollard_brent` 当 `batch_size<=0` 时的死循环（P0）、修复 `factor_fermat` 迭代耗尽静默返回而非显式报错（P1）、统一消除不同算法间 `is_probable_prime()` 不对称开销（R2 P1）并在图表添加显式截断标注与 mathtext `\leq` 修复；实测 44-bit 均衡半素数下 Brent Batch 仅 0.2488 ms（较 Floyd 0.3572 ms 快 1.44×），而在 44-bit 近因子半素数下 Fermat 仅 0.00039 ms（较 Brent Batch 快 778×）。

## 基准可视化（V2 CPU-Time 实图复验）

![Benchmark](assets/benchmark.png)

## 实测结论与关键能力

| 半素数体制 | 比特范围 | Trial Division ($6k\pm 1$) | Fermat Diff-of-Squares | Pollard Rho (Floyd) | Pollard Rho (Brent Batch) |
|---|---:|---:|---:|---:|---:|
| Balanced ($p, q \sim \sqrt{N}$) | 20–44 bits | 5.2423 ms @40b (capped) | 0.0298 ms @32b (capped) | 0.3572 ms @44b (IQR 0.0013) | **0.2488 ms** @44b (IQR 0.0006) |
| Close-Factor ($|p-q| \leq 64$) | 20–44 bits | 5.0904 ms @40b (capped) | **0.00039 ms** @44b (IQR 0.00001) | 0.4676 ms @44b (IQR 0.0070) | 0.3034 ms @44b (IQR 0.0032) |

- **体制反转结论**：在常规均衡半素数下 Brent 批量 GCD 较 Floyd 稳定提速 **1.44×**，且在 44 bits 仍比 40-bit 试除法快 **21×** 以上；一旦两个素因子间距过近（$|p-q| \leq 64$，经典 RSA 弱密钥场景），Fermat 平方差几乎常数时间完成（0.39 µs），比 Pollard Brent 快 **778×**。

## 真实参照项目与差距分析

- **[SymPy `ntheory.factor_`](https://github.com/sympy/sympy)**：提供通用因式分解流水线，但默认自动切换策略；本项目将四种经典分解器拆分为独立受控基准，揭示不同半素数结构下的数量级反转。
- **[Alpertron ECM / Integer Factorization](https://github.com/alpertron/calculators)**：面向大数分解的浏览器/C 工具；本项目聚焦 20–44 bit 可复现纯 Python 对比实验与批量 GCD 增益测量。
- **[YAFU (Yet Another Factoring Utility)](https://github.com/bbuhrow/yafu)**：高性能 C/汇编多阶段分解器；本项目补足算法机理与近因子 Fermat 脆弱性的直观可视化证明。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
