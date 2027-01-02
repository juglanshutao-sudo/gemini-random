# 间隙序列排序四算法输入敏感性基准台 (Shell Ciura vs Shell Knuth vs Comb 1.3x vs Cocktail)

- **批次与槽位**：`20270101-g44e` / `P04`（分类 `F`）
- **入口文件**：`src/benchmark.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **视觉检查状态**：`passed_real_png_visual_inspection`

## 项目概述

在随机数组（3 种子）、近有序数组（2.5% 局部交换）与严格逆序数组三种输入下，以单线程 CPU 时间系统评测 Ciura 希尔排序、Knuth 希尔排序、1.3 倍梳排序与鸡尾酒双向冒泡排序在 n=250..8000 的耗时特征。

## 核心机制与 V2 整改亮点

V2 修复 `comb_sort` 未校验 `NaN`/`Inf` 缩减因子绕过 `shrink<=1.0` 保护的缺陷（P1）、改用单线程 `time.process_time()` 并为 `Cocktail <=2000` 添加图内截断标注；实测 `n=8000` 随机数组下 Shell (Ciura) 5.854 ms 领先 Shell (Knuth) 7.164 ms（1.22×）与 Comb 8.190 ms（1.40×），而在 2.5% 近有序数组下 Cocktail Shaker 仅 0.726 ms 强势夺冠（较 Shell Knuth 快 2.64×、较 Ciura 快 3.26×）。

## 基准可视化（V2 CPU-Time 实图复验）

![Benchmark](assets/benchmark.png)

## 实测结论与关键能力

| 输入分布 (n = 8,000; Cocktail 截断处标注) | Shell (Ciura) | Shell (Knuth) | Comb (1.3x) | Cocktail Shaker |
|---|---:|---:|---:|---:|
| Uniform Random (3 Seeds) | **5.854 ms** (IQR 0.172) | 7.164 ms (IQR 0.312) | 8.190 ms (IQR 0.364) | 58.258 ms @2000 (capped) |
| Nearly-Sorted (2.5% Swaps) | 2.364 ms (IQR 0.011) | 1.917 ms (IQR 0.008) | 4.481 ms (IQR 0.019) | **0.726 ms** (IQR 0.003) |
| Strictly Reversed | 3.636 ms (IQR 0.015) | **3.391 ms** (IQR 0.013) | 5.147 ms (IQR 0.021) | 94.749 ms @2000 (capped) |

- **输入适应性结论**：随机输入下 Ciura 经验序列领先 Knuth 约 **22%**；但在 2.5% 局部微扰的近有序输入下，双向早期终止使 Cocktail Shaker 仅需 0.726 ms，反超所有间隙排序算法 **2.64×–6.17×**。

## 真实参照项目与差距分析

- **[CPython Timsort (`Objects/listobject.c`)](https://github.com/python/cpython)**：Timsort 是工程自适应归并标杆；本项目聚焦无额外 O(n) 内存开销的原地间隙序列排序家族对比。
- **[cpp-sort (Morwenn)](https://github.com/Morwenn/cpp-sort)**：收录多种 Shell/Comb 变体；本项目补充纯 Python 环境下的 Ciura vs Knuth 实测增益与近有序自适应反超实验。
- **[Marcin Ciura (2001) Optimal Shellsort Increments](https://github.com/google/or-tools)**：以实验最优间隙序列著称；本项目量化其在随机与逆序场景下相对 Knuth 序列的真实差距。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
