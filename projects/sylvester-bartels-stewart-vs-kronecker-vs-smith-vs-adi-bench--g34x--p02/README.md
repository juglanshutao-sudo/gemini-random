# 连续 Sylvester 矩阵方程 AX+XB=C 四求解器基准台 (Bartels-Stewart vs Kronecker vs Smith vs ADI)

- **批次与槽位**：`20261231-g34x` / `P02`
- **分类**：`F`（探索研发）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/run_benchmark.py`

## 项目概述
在矩阵维度 N=8..48 与谱条件尺度 1×/10×/100×（5 种子）下，定量对比单 Schur 分解 Bartels-Stewart、Kronecker 直接法、Smith 平方倍增与缓存 LU Wachspress 偏移 ADI 的运行耗时、后向残差与前向误差。

## 核心机制与 V2 整改亮点
V2 消除 Bartels-Stewart 对 B 的冗余二次 Schur 分解，将 ADI 升级为自适应谱界 + 复共轭 Wachspress 偏移 + 预缓存 LU 分解，并移除 0.5 谱下界硬截断。

> **实测结论**：N=36、10× 条件尺度下 Bartels-Stewart 仅 0.542 ms（比 Kronecker 71.037 ms 快 131×，误差 4.72e-15）；Smith 倍增 0.751 ms 且残差最低（6.12e-17）；ADI 经复偏移修复后稳定收敛至 2.52e-11（2.101 ms）。

## 基准对比图
![Benchmark](assets/benchmark.png)

## 参考项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：SciPy/Slycot 提供生产级单一 Bartels-Stewart 实现，缺乏与 Kronecker、Smith 倍增及 Wachspress ADI 在宽谱条件数下的同台帕累托前沿基准。本项目完整覆盖四类经典算法并量化精度-速度权衡。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
