# 多项式全复根求解器基准台 (Aberth-Ehrlich vs Durand-Kerner vs Companion QR vs Newton-Horner)

- **批次与槽位**：`20261231-g34x` / `P04`
- **分类**：`F`（探索研发）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/run_benchmark.py`

## 项目概述
在多项式次数 d=8..36 与三类根分布（Unit Circle、Chebyshev-Like、Clustered Pairs，5 种子×5 重复）下，定量对比三次收敛 Aberth-Ehrlich、二次收敛 Durand-Kerner、伴随矩阵 QR 特征值与原多项式抛光 Newton-Horner 降阶法的速度与 Hausdorff 根误差。

## 核心机制与 V2 整改亮点
V2 移除 Cauchy 半径 2.5 硬上限，为 Newton-Horner 引入多初值重启动与降阶后原多项式 Newton 抛光，并用非对称中位数 IQR 误差棒彻底消除对数坐标负下界尖刺。

> **实测结论**：d=28 聚集根下 V2 Newton-Horner 经原多项式抛光后 Hausdorff 误差降至 5.36e-11（残差 7.89e-16），与其余三法持平；Aberth-Ehrlich（2.038 ms）比 Durand-Kerner（3.222 ms）快 1.58×；Companion QR 达 0.351 ms。

## 基准对比图
![Benchmark](assets/benchmark.png)

## 参考项目与差距分析
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy
- https://github.com/python-control/Slycot

**差距分析**：NumPy np.roots 仅封装伴随矩阵 QR，缺少与现代同时迭代法（Aberth-Ehrlich / Durand-Kerner）在聚集重根病态族下的误差-速度对照。本项目量化了纯 Python 同时迭代与编译 LAPACK QR 的实测边界。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
