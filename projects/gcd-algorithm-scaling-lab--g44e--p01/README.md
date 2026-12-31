# 大整数 GCD 算法跨比特尺度基准台 (Euclidean vs Stein vs Lehmer vs Extended)

- **批次与槽位**：`20270101-g44e` / `P01`（分类 `F`）
- **入口文件**：`src/benchmark.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **视觉检查状态**：`passed_real_png_visual_inspection`

## 项目概述

在纯 Python 单线程 CPU 时间计时下，系统评测欧几里得取模、二进制 Stein GCD、Lehmer 大整数商预测 GCD 与扩展欧几里得算法在 32–4096 比特均匀随机与最坏斐波那契整数对下的真实耗时交叉点与 IQR 波动区间。

## 核心机制与 V2 整改亮点

V2 修复 Lehmer 大整数步骤中分母判定 `== 0` 应为 `<= 0` 的边界缺陷（P1）并改用单线程 `time.process_time()` 批计时消除 VM 调度抖动；实测 4096-bit 均匀随机对下 Lehmer（475.31 µs，IQR 4.38）反超欧几里得取模（527.53 µs）与二进制 Stein（720.99 µs），而在最坏斐波那契对下 Stein（725.81 µs，IQR 3.46）与 Lehmer（727.31 µs）大幅领先欧几里得取模（1055.05 µs）与扩展欧几里得（2416.32 µs）。

## 基准可视化（V2 CPU-Time 实图复验）

![Benchmark](assets/benchmark.png)

## 实测结论与关键能力

| 分布 | 比特长度 | Euclidean Modulo | Binary GCD (Stein) | Lehmer Big-Int | Extended Euclidean |
|---|---:|---:|---:|---:|---:|
| Uniform Random | 4096 bits | 527.53 µs (IQR 3.33) | 720.99 µs (IQR 11.54) | **475.31 µs** (IQR 4.38) | 1407.36 µs (IQR 5.22) |
| Fibonacci Worst-Case | 4096 bits | 1055.05 µs (IQR 2.19) | **725.81 µs** (IQR 3.46) | 727.31 µs (IQR 38.82) | 2416.32 µs (IQR 15.31) |

- **交叉点结论**：小整数（32–2048 bits）下 CPython 原生 `%` 极快，欧几里得取模占优；在 4096 bits 处 Lehmer 凭借高位双字缩减反超欧几里得（提速 1.11×），而在最坏斐波那契整数对下 Binary GCD 与 Lehmer 较欧几里得取模提速约 1.45×。

## 真实参照项目与差距分析

- **[CPython `math.gcd` (`Objects/longobject.c`)](https://github.com/python/cpython)**：工业级 C 实现采用 Lehmer + 欧几里得混合路径；本项目在纯 Python 解释器语义下量化多精度除法开销与 Lehmer 阈值交叉点。
- **[gmpy2 / GMP `mpn_gcd`](https://github.com/aleaxit/gmpy)**：GMP 针对超大整数使用 Lehmer 与 Half-GCD；本项目补齐纯 Python 教学与基准复现，提供可复查的 Fibonacci 最坏输入构造。
- **[SymPy `ntheory` / `core.numbers`](https://github.com/sympy/sympy)**：SymPy 偏重符号数论 API；本项目聚焦 32–4096 bit 四算法受控 CPU 计时与 IQR 统计可视化。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
