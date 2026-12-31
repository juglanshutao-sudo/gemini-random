# SPD Toeplitz 线性系统 Tx=b 四求解器基准台 (Levinson-Durbin vs Strang-Circulant PCG vs Cholesky vs LU)

- **批次与槽位**：`20261231-g34x` / `P03`
- **分类**：`F`（探索研发）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/run_benchmark.py`

## 项目概述
在维度 N=128..2,048 与自相关系数 ρ∈{0.6, 0.85, 0.96}（5 种子）下，定量对比 O(N²) Levinson-Durbin、O(N log N) Strang 循环预条件共轭梯度 (PCG)、稠密 Cholesky 与稠密 LU 的速度、加速比与相对残差。

## 核心机制与 V2 整改亮点
V2 修复 Strang 特征值相对地板（1e-12·λ_max）、新增非对称 Toeplitz 显式校验、引入跨 ρ 预热与 GC 隔离计时，采用中位数±IQR 统计与共享顶部图例。

> **实测结论**：N=2,048、ρ=0.85 时 Strang-Circulant PCG 仅需 0.621 ms（比稠密 LU 205.982 ms 快 332×，比稠密 Cholesky 144.923 ms 快 233×，比 Levinson-Durbin 9.272 ms 快 14.9×），残差 5.64e-16；ρ=0.96 仍保持 0.633 ms。

## 基准对比图
![Benchmark](assets/benchmark.png)

## 参考项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：SciPy 提供 solve_toeplitz 但未内置 FFT-based Strang 循环预条件 PCG 对比基准；本项目把 O(N³)、O(N²) 与 O(N log N) 谱预条件方法置于统一可复现实验台下并量化交叉点。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
