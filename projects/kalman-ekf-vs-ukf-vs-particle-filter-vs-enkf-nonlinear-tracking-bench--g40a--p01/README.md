# 非线性距离-方位角追踪四滤波基准台 (EKF vs UKF vs Particle Filter vs EnKF)

- **批次 / 槽位**: `20270101-g40a` / `P01`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **入口**: `src/benchmark.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
在单线程 BLAS、5 种子×方位角噪声 r_b∈[0.02,0.22] rad 与步长 T∈[30,150] 下，系统评测扩展卡尔曼滤波（EKF）、无迹卡尔曼滤波（UKF）、粒子滤波（PF, N=250）与集合卡尔曼滤波（EnKF, M=80）的位置/速度 RMSE、有效粒子数比例 ESS 与运行延迟。

## 核心机制与 V2 关键指标
V2 统一了四滤波初始协方差 P0=diag([0.64,0.64,0.09,0.09])，将 UKF 切换为正权重参数化（alpha=1.0, kappa=1.0）+ PSD 特征值保底 + 线性求解替代显式矩阵求逆，补充噪声/粒子数参数校验与多批次中位数随机序计时；实测 T=100、r_b=0.12 rad 下 EKF 位置 RMSE 0.3252 m [0.2658, 0.442]（3.549 ms 最快），UKF 0.327 m [0.2607, 0.4446]（7.158 ms），EnKF 0.3528 m [0.2427, 0.374]（速度 RMSE 0.1253 m/s 最优，7.593 ms），PF 0.4391 m [0.4163, 0.4505]（3.803 ms，平均 ESS 比例 0.7116）。

## 基准测试图表
![Benchmark](assets/benchmark.png)

## 真实参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **整改结论**: R1 指出 EKF/UKF 与 PF/EnKF 初始速度方差不一致及单批计时抖动；R2 发现 UKF 负中心权重 Wc[0]=-7.2011 导致新息协方差非正定风险及 r_range=0/n_ens=1 缺少校验；R3 指出 Panel D 标签拥挤与对数刻度稀疏。V2 全部整改并通过 3 项单元测试与 V2 图表真实视觉复验。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
