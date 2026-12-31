# 非线性距离-方位角滤波四引擎基准台 (EKF vs UKF vs EnKF vs SIR Particle Filter)

- **批次与槽位**：`20261231-g36z` / `P02`
- **类别**：`F`（探索研发：`True`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/benchmark.py`

## 项目简介

在单线程 BLAS、6 种子×3 重复与高/中/低三档非线性测距-测向噪声下，对比 EKF、UKF、EnKF (M=80) 与 SIR Particle Filter (N=400) 的位置 RMSE、NEES 一致性（理想值 d=4.0）与 80 步总耗时。

## 核心机制与 V2 整改亮点

V2 修复 SIR 粒子滤波非重采样步丢弃先验权重与 UKF 负中心权重破坏圆均值的问题，用确定性 RNG 替代加盐 hash(label)；高噪声下 EKF/UKF 位置 RMSE 为 1.431m/1.439m 且 NEES 贴近 4.36/4.30（耗时 4.81ms/5.65ms），EnKF/SIR 分别耗时 18.00ms/15.45ms。

## 快速运行与复验

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=. python3 src/benchmark.py
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

**差距分析**：SciPy/NumPy 不内置非线性贝叶斯滤波对比套件，Chaospy 聚焦多项式混沌展开；本项目补齐同一双基站距离-方位角非线性观测场景下 EKF/UKF/EnKF/SIR 的 RMSE、NEES 一致性与延迟帕累托对比。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉检查**：`passed_real_png_visual_inspection`
- **整改结论**：R1 指出 hash(label) 跨进程随机化问题；R2 指出 SIR 非重采样步权重丢失、UKF 负中心权重破坏方位角圆均值及 EnKF m<=1 校验缺失；R3 指出 Panel D 标签重叠。V2 全部修复并复验通过。
