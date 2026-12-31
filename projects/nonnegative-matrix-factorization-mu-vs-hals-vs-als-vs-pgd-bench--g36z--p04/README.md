# 非负矩阵分解四求解器基准台 (MU vs HALS vs Projected ALS vs PGD)

- **批次与槽位**：`20261231-g36z` / `P04`
- **类别**：`F`（探索研发：`True`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/benchmark.py`

## 项目简介

在单线程 BLAS、5 种子×5 重复与纯求解计时（移除循环内误差评估开销）下，对比 Multiplicative Updates (MU)、HALS、Projected ALS 与 Projected Gradient Descent (PGD) 在 120×90 矩阵 r∈{4, 8, 16} 下的收敛曲线、最终重构误差与纯耗时。

## 核心机制与 V2 整改亮点

V2 将 rel_err 误差历史记录与纯求解计时彻底解耦（消除 V1 25–63% 测量污染）并修复全零矩阵下 PGD 步长除零溢出；r=16 下 Projected ALS 以 7.71ms 达到最低重构误差 0.0079，HALS 为 0.0150 (13.21ms)，MU 最快 (3.22ms) 但误差停滞于 0.0834。

## 快速运行与复验

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=. python3 src/benchmark.py
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/JustGlowing/minisom/

**差距分析**：NumPy/SciPy 未提供 NMF 求解器族，MiniSom 聚焦自组织映射；本项目在同一合成非负低秩加噪数据上量化 MU、HALS、Projected ALS 与 PGD 的纯迭代耗时与重构精度帕累托前沿。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉检查**：`passed_real_png_visual_inspection`
- **整改结论**：R1 指出 V1 在计时循环内调用 rel_err() 占 25–63% 耗时；R2 指出全零输入 X 导致 PGD 溢出至 2.2e13；R3 指出 Panel D 标注裁切及二次视觉复验中发现 Projected ALS/HALS 标签重叠。V2 全部修复并二次视觉复验通过。
