# 有序数组四搜索算法分布敏感性基准台 (Binary vs Interpolation vs Exponential vs Jump)

- **批次与槽位**：`20270101-g44e` / `P03`（分类 `F`）
- **入口文件**：`src/benchmark.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **视觉检查状态**：`passed_real_png_visual_inspection`

## 项目概述

在 n=1k..256k 均匀步进 log-x 规模下，以 75% 命中 / 25% 未命中混合查询评测二分搜索、插值搜索、指数（倍增）搜索与跳跃搜索在均匀分布、二次偏斜分布（i^2）与前 1% 热点查询下的单线程 CPU 耗时。

## 核心机制与 V2 整改亮点

V2 修复 `interpolation_search` 浮点插值下标导致 `TypeError` 崩溃（P0）、补充预热与 75/25 命中未命中混合查询（R2 P1）、调整 x 轴为等比 `1k/4k/16k/64k/256k`（R3 P2）；实测 `n=256k` 均匀分布下插值搜索仅 0.351 µs（较二分 1.015 µs 快 2.89×），但在二次偏斜分布下插值退化至 4.858 µs（比二分 1.077 µs 慢 4.51×），前 1% 热点查询下指数搜索（0.883 µs）反超二分（0.911 µs）。

## 基准可视化（V2 CPU-Time 实图复验）

![Benchmark](assets/benchmark.png)

## 实测结论与关键能力

| 分布 / 查询模式 (n = 256,000, 75/25 Hit/Miss) | Binary Search | Interpolation Search | Exponential (Galloping) | Jump Search ($\sqrt{n}$) |
|---|---:|---:|---:|---:|
| Uniform Keys | 1.015 µs (IQR 0.006) | **0.351 µs** (IQR 0.003) | 1.436 µs (IQR 0.007) | 11.948 µs (IQR 0.040) |
| Quadratic-Skewed ($i^2$) | **1.077 µs** (IQR 0.005) | 4.858 µs (IQR 0.030) | 1.542 µs (IQR 0.009) | 13.857 µs (IQR 0.052) |
| Front-Loaded (Top 1%) | 0.911 µs (IQR 0.007) | **0.276 µs** (IQR 0.001) | 0.883 µs (IQR 0.007) | 4.628 µs (IQR 0.018) |

- **分布敏感性结论**：均匀键下插值搜索达到 $O(\log\log n)$ 优势，比二分快 **2.89×**；但在二次偏斜键（$i^2$）下线性插值失真，耗时暴涨至二分的 **4.51×**；前 1% 热点查询下指数搜索成功反超二分。

## 真实参照项目与差距分析

- **[CPython `Lib/bisect.py`](https://github.com/python/cpython)**：标准库仅提供通用二分搜索；本项目将其与插值、指数、跳跃搜索置于同一纯 Python 基准下，量化分布失配时的退化代价。
- **[NumPy `searchsorted`](https://github.com/numpy/numpy)**：面向连续 C 数组的向量化二分；本项目关注单次标量查询在不同键分布与热点位置下的算法选择边界。
- **[Abseil / B-Tree & Galloping Search](https://github.com/abseil/abseil-cpp)**：工程中常用 galloping search 处理局部有序合并；本项目用前 1% 热点查询实证指数搜索反超二分的真实阈值。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
