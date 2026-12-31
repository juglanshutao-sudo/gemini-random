# 二维散点空间插值四方法基准台 (Ordinary Kriging vs Thin-Plate Spline vs IDW vs Delaunay Linear)

- **批次 / 槽位**: `20261231-g38b` / `P03`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 简介
在单线程 BLAS、5 种子、散点规模 M∈[40, 320] 与 625 点规则网格重建下，系统评测 Ordinary Kriging、薄板样条 RBF-TPS、反距离加权 IDW (p=2) 与 Delaunay 线性插值的 RMSE、最大绝对误差 L∞ 与拟合+预测耗时。

## 核心机制与 V2 整改实测
V2 将 Kriging nugget 与 TPS 正则化对齐噪声方差 2.25e-4，补充重复点/共线点/非有限值与 eps=0 的奇异回退保护，并用非对称 [Q25, Q75] 误差棒与清晰 Panel D 标注；实测 M=320 下 Thin-Plate Spline (TPS) 取得最低 RMSE 0.01252 [0.01201, 0.01265] 与最低 L∞ 误差 0.03857（耗时 5.486 ms），Ordinary Kriging RMSE 0.01521（6.997 ms），Delaunay Linear 最快（1.537 ms，RMSE 0.01757），IDW (p=2) RMSE 0.08562（2.418 ms）。

![Benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

**差距分析**: SciPy interpolate 缺少内建 Ordinary Kriging 及与 TPS/IDW/Delaunay 在相同含噪散点地形上的端到端精度-延迟对比；本基准台提供统一接口、退化防护与帕累托实测。

## 独立对抗评审摘要
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉检查**: `passed_real_png_visual_inspection`
- **结论**: R1 指出硬编码正则化低于观测噪声方差；R2 指出重复/共线点导致 Kriging/TPS/Delaunay 奇异崩溃及 IDW eps=0 产生 NaN；R3 指出 Panel D 标签穿越散点簇。V2 全部修复并新增奇异退化回归测试与 V2 图表视觉复验。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
