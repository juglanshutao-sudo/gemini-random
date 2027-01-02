# 一维光谱保峰去噪四滤波器基准台 (Savitzky-Golay vs Zero-Phase Butterworth vs Gaussian Kernel vs Moving Average)

- **批次 / 槽位**: `20261231-g38b` / `P02`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 简介
在单线程 BLAS、5 种子、多噪声水平 σ∈[0.05, 0.35] 与采样规模 N∈[512, 4096] 下，按物理带宽等比缩放窗口，对比 Savitzky-Golay (p=3)、零相位 Butterworth、Gaussian 核与移动平均的 SNR 增益、真实峰位保峰误差与耗时。

## 核心机制与 V2 整改实测
V2 改为按物理带宽随 N 等比缩放滤波器窗口、将 Butterworth 系数设计移出计时热路径、改用真实峰位处估值消除 np.max 向上偏差，并采用非对称 [Q25, Q75] 误差棒与 Panel D 防越界标签；实测 N=4096, σ=0.20 下零相位 Butterworth 取得最高 SNR 增益 16.89 dB 与最低峰高误差 0.251%（0.1156 ms），Savitzky-Golay (p=3) 峰高误差 1.033%（15.67 dB，0.2395 ms），显著优于 Moving Average（4.346%，0.0455 ms）与 Gaussian Kernel（2.637%，0.1216 ms）。

![Benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**: SciPy signal 分别实现各类滤波器但缺少在等物理带宽约束下对光谱尖峰衰减与 SNR 权衡的系统实测；本基准台补充了可复现多噪声/多尺度保峰帕累托评测。

## 独立对抗评审摘要
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉检查**: `passed_real_png_visual_inspection`
- **结论**: R1 指出 V1 固定采样窗口随 N 变化导致物理截止频率漂移、Butterworth 在计时内重复设计系数、np.max 峰高评估有正向偏置；R2 指出参数校验缺失；R3 指出 Panel B 误差棒下探负值且 Panel D 标签重叠。V2 全面修复并通过 2 次视觉复验确认零重叠零越界。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
